#!/usr/bin/env python3
"""Write or check the frozen OM export. Python 3 standard library only. No network.

Contract: references/underwriter-export-contract.md. The sister skill cre-underwriter writes the
same export; this script lets om-builder write it from the user's own documents when there is no
underwriter export, and checks any export before a build.

    python3 om_export.py build FIGURES.json --out-dir data/frozen [--replace]
    python3 om_export.py check data/frozen [--baseline HANDOFF_HASHES] [--json]

FIGURES.json (see assets/example-deal/figures.json):
  scenario          the one scenario every figure belongs to, named by the user
  figures           [{id, value, unit, period, basis, source, printed?, notes?}]
                    value is copied from a document, never estimated; leave it null when no
                    document holds it (the row is written blank with a MISSING note).
                    source is "<file> <sheet!cell | p.N>". A row with no source is UNSOURCED.
                    printed is the figure exactly as the document prints it ("7.10%"); it sets
                    the rounding tolerance for the cross-checks, and is kept in the export as a
                    PRINTED note so later checks and the builders use the same tolerance.
                    formula + approved: a derived row, for example "trailing.noi / price.proposed",
                    only after the user approved that basis; the value is computed here and
                    recorded as DERIVED.
  not_applicable    [{item, reason, source}] for a contract item that does not apply (no debt,
                    no renovation); the user must confirm it.
  known_conflicts   [{ids: [id prefix, ...], note}] two documents disagree; carried as CONFLICT.
  model_files       [path, ...] the user's own model or statements, copied in and hashed. Each
                    needs its own file name, and none may be named results.csv or export.sha256.

Writes results.csv (sorted by id, values never rounded), any model files, and export.sha256
(check it with `shasum -a 256 -c export.sha256` or `om_export.py check`).

Exit codes, build: 0 complete. 1 nothing written (invalid input). 2 written, with MISSING,
UNSOURCED, "cell not cited" or CONFLICT rows. 3 nothing written (a different export is already in
--out-dir; pass --replace once the user confirms the new export).
Exit codes, check: 0 hashes OK and no flagged rows. 1 hash failure or baseline mismatch.
2 hashes OK, flagged rows present.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omlib  # noqa: E402

ID = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+)+$")

# Contract item -> id prefixes; at least one row under a prefix must hold a value.
CONTRACT = [
    ("Scenario name", ["scenario.name"]),
    ("Fee table", ["fee."]),
    ("Preferred return", ["pref."]),
    ("Promote tiers", ["promote."]),
    ("Debt terms", ["debt.amount", "debt.rate", "debt.io_years", "debt.maturity_years"]),
    ("Rent schedule", ["rent."]),
    ("Renovation scope", ["reno."]),
    ("Trailing figures", ["trailing.period", "trailing.noi"]),
    ("Sale assumptions", ["sale.exit_cap", "sale.hold_years", "sale.cost_pct"]),
]
PLACEHOLDER = {"Fee table": "fee.table", "Preferred return": "pref.rate", "Promote tiers": "promote.tier_1.hurdle",
               "Rent schedule": "rent.schedule", "Renovation scope": "reno.scope"}

# Identities checked whenever both sides are in the export. They never add a figure for print.
IDENTITIES = [
    ("price.per_unit", lambda g: g("price.proposed") / g("deal.units"), "price.proposed / deal.units"),
    ("price.per_sf", lambda g: g("price.proposed") / g("deal.rentable_sf"), "price.proposed / deal.rentable_sf"),
    ("trailing.cap_rate_on_price", lambda g: g("trailing.noi") / g("price.proposed"), "trailing.noi / price.proposed"),
    ("trailing.operating_costs", lambda g: g("trailing.total_income") - g("trailing.noi"),
     "trailing.total_income - trailing.noi"),
    ("sources.equity", lambda g: g("uses.total") - g("sources.loan"), "uses.total - sources.loan"),
    ("debt.dscr.year_1", lambda g: g("noi.year_1") / g("debt.debt_service.year_1"), "noi.year_1 / debt.debt_service.year_1"),
    ("sale.gross_value", lambda g: g("sale.exit_noi") / g("sale.exit_cap"), "sale.exit_noi / sale.exit_cap"),
]


PRINTED_NOTE = re.compile(r"PRINTED: ([^;]+)")
RESERVED = {"results.csv", "export.sha256"}


def printed_text(row):
    """`printed` from the figures file, or the PRINTED note it leaves in the export after a reload."""
    if row.get("printed"):
        return str(row["printed"])
    m = PRINTED_NOTE.search(row.get("notes") or "")
    return m.group(1).strip() if m else ""


def tolerance(row):
    """Half of the last printed digit, from `printed` when given, else from the value itself."""
    text = printed_text(row)
    m = re.search(r"-?[\d,]*\.?\d+", text)
    if m:
        digits = m.group(0).replace(",", "")
        dec = len(digits.split(".")[1]) if "." in digits else 0
        tol = 0.5 * 10 ** -dec
        return tol / 100 if "%" in text else tol
    v = row["value"]
    s = repr(v)
    if "e" in s.lower():
        return abs(v) * 1e-9
    dec = len(s.split(".")[1]) if "." in s else 0
    return max(0.5 * 10 ** -dec, abs(v) * 1e-9)


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def getter(rows):
    def g(fid):
        r = rows.get(fid)
        if r is None or not num(r["value"]):
            raise KeyError(fid)
        return r["value"]
    return g


def formula_ids(formula):
    return [t for t in re.findall(r"[a-z0-9_]+(?:\.[a-z0-9_]+)+", formula)
            if not re.fullmatch(r"\d+(?:\.\d+)?", t) and ID.match(t)]


def order_derived(derived, errors):
    """Derived rows in dependency order, so a formula always sees computed inputs.

    A cycle is an error and none of its rows is evaluated."""
    by_id = {f["id"]: f for f in derived}
    done, out, visiting = set(), [], []

    def visit(fid):
        if fid in done:
            return True
        if fid in visiting:
            cyc = visiting[visiting.index(fid):] + [fid]
            errors.append(f"{fid}: derived formulas form a cycle ({' -> '.join(cyc)})")
            return False
        visiting.append(fid)
        ok = all(visit(d) for d in formula_ids(by_id[fid]["formula"]) if d in by_id)
        visiting.pop()
        if ok:
            done.add(fid)
            out.append(by_id[fid])
        return ok

    for f in derived:
        visit(f["id"])
    return out


def evaluate(formula, rows):
    """Evaluate an approved derived-row formula over figure ids: ids, numbers, + - * / and ()."""
    tokens = re.findall(r"[a-z0-9_]+(?:\.[a-z0-9_]+)+|\d+(?:\.\d+)?|[()+\-*/]|\S", formula)
    expr = []
    for t in tokens:
        if re.fullmatch(r"\d+(?:\.\d+)?", t):
            expr.append(t)
        elif ID.match(t):
            r = rows.get(t)
            if r is None or not num(r["value"]):
                raise ValueError(f"formula {formula!r}: {t} is not a numeric figure in the export")
            expr.append(repr(r["value"]))
        elif re.fullmatch(r"\d+(?:\.\d+)?|[()+\-*/]", t):
            expr.append(t)
        else:
            raise ValueError(f"formula {formula!r}: token {t!r} not allowed")
    return eval("".join(expr), {"__builtins__": {}}, {})  # tokens are numbers and operators only


def propagate_inputs(rows):
    """A derived row inherits the blocking evidence state of any figure its formula uses.

    Approving a formula's basis does not verify its inputs, so an UNVERIFIED, CONFLICTED or
    missing input keeps the derived figure from printing. Repeats until stable so chains of
    derived rows carry the state through."""
    changed = True
    while changed:
        changed = False
        for r in rows.values():
            src = r.get("source") or ""
            if not src.startswith("derived: "):
                continue
            for t in re.findall(r"[a-z0-9_]+(?:\.[a-z0-9_]+)+", src[len("derived: "):]):
                if re.fullmatch(r"\d+(?:\.\d+)?", t) or not ID.match(t) or t == r["id"]:
                    continue
                state = omlib.row_state(rows.get(t))
                tag = f"INPUT-STATE: {state} from {t}"
                if state and tag not in (r.get("notes") or ""):
                    r["notes"] = f"{tag}; {r['notes']}" if r.get("notes") else tag
                    changed = True


def cross_check(rows):
    """Fill `recomputed` and add CONFLICT notes; list derivable ratios absent from the export."""
    g = getter(rows)
    derivable = []
    for fid, fn, formula in IDENTITIES:
        try:
            rec = fn(g)
        except (KeyError, ZeroDivisionError):
            continue
        r = rows.get(fid)
        if r is None:
            derivable.append({"id": fid, "formula": formula, "would_be": rec,
                              "note": "Not in the export, so not printed. Add it only with the user's approval of the basis."})
            continue
        if r.get("recomputed") in (None, ""):
            r["recomputed"] = rec
        if num(r["value"]) and abs(r["value"] - rec) > tolerance(r) and "CONFLICT:" not in (r.get("notes") or ""):
            note = f"CONFLICT: stated {r['value']!r} differs from recomputed {rec!r} ({formula})"
            r["notes"] = f"{note}; {r['notes']}" if r.get("notes") else note
    return derivable


def csv_bytes(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=omlib.FIELDS, lineterminator="\n")
    w.writeheader()
    for fid in sorted(rows):
        r = rows[fid]
        w.writerow({k: ("" if r.get(k) is None else repr(r[k]) if isinstance(r.get(k), float) else r[k])
                    for k in omlib.FIELDS})
    return buf.getvalue().encode("utf-8")


def build(args):
    try:
        spec = json.load(open(args.figures, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"ERROR: cannot read {args.figures}: {e}")
        return 1
    errors = []
    scenario = (spec.get("scenario") or "").strip()
    if not scenario:
        errors.append("scenario is required: ask the user which case and hold period the OM prints")
    rows = {}
    if scenario:
        rows["scenario.name"] = {"id": "scenario.name", "value": scenario, "unit": "text", "period": "All figures",
                                 "basis": "pro forma", "source": "Named by the user", "recomputed": None, "notes": ""}
    derived = []
    for f in spec.get("figures", []):
        fid = f.get("id", "")
        if not ID.match(fid):
            errors.append(f"bad id {fid!r}: use lowercase dotted ids such as trailing.noi")
            continue
        if fid in rows:
            errors.append(f"duplicate id {fid}")
            continue
        if f.get("basis") not in omlib.BASES:
            errors.append(f"{fid}: basis must be one of {', '.join(omlib.BASES)}")
        for k in ("unit", "period"):
            if not str(f.get(k) or "").strip():
                errors.append(f"{fid}: {k} is required")
        if isinstance(f.get("value"), str) and any(d in f["value"] for d in omlib.DASHES):
            errors.append(f"{fid}: value text holds an em or en dash; rewrite it")
        if f.get("formula"):
            if not str(f.get("approved") or "").strip():
                errors.append(f"{fid}: a derived row needs `approved` (who approved the basis, and when)")
                continue
            derived.append(f)
        notes = [str(f.get("notes") or "").strip()] if f.get("notes") else []
        if str(f.get("printed") or "").strip():
            printed = str(f["printed"]).strip()
            if ";" in printed or "\n" in printed:
                errors.append(f"{fid}: printed must be one line with no semicolon")
            notes.append(f"PRINTED: {printed}")
        value = f.get("value")
        if isinstance(value, str) and not value.strip():
            value = None
        if f.get("formula"):
            value = None  # a derived row's value comes only from its formula, never from the file
        source = str(f.get("source") or "").strip() or "UNSOURCED"
        if value is None and not f.get("formula"):
            notes.insert(0, "MISSING: no document holds it; do not estimate")
        rows[fid] = {"id": fid, "value": value, "unit": f.get("unit"), "period": f.get("period"),
                     "basis": f.get("basis"), "source": source, "recomputed": None,
                     "notes": "; ".join(notes), "printed": f.get("printed")}
    for f in order_derived(derived, errors):
        try:
            v = evaluate(f["formula"], rows)
        except (ValueError, ZeroDivisionError) as e:
            errors.append(f"{f['id']}: {e}")
            continue
        r = rows[f["id"]]
        r["value"] = v
        r["source"] = f"derived: {f['formula']}"
        r["notes"] = "; ".join(x for x in [f"DERIVED: approved by {f['approved']}", r["notes"]] if x)
    na = {}
    for item in spec.get("not_applicable", []):
        name = item.get("item")
        if name not in dict(CONTRACT):
            errors.append(f"not_applicable item {name!r} is not a contract item")
            continue
        if not str(item.get("source") or "").strip():
            errors.append(f"not_applicable {name}: source is required (the document or the user's confirmation)")
            continue
        na[name] = item
    for kc in spec.get("known_conflicts", []):
        ids = kc.get("ids")
        if not isinstance(ids, list) or not ids:
            errors.append("known_conflicts: ids must be a non-empty list of id prefixes")
            continue
        hit = [r for r in rows.values() if any(r["id"].startswith(p) for p in ids if p)]
        if not hit:
            errors.append(f"known_conflicts: {ids} match no figure")
        for r in hit:
            text = f"CONFLICT: {kc.get('note', 'sources disagree')}"
            r["notes"] = f"{text}; {r['notes']}" if r["notes"] else text
    if errors:
        print("Nothing written.")
        for e in errors:
            print(f"ERROR: {e}")
        return 1

    for name, prefixes in CONTRACT:
        if name in na:
            item = na[name]
            fid = PLACEHOLDER.get(name, prefixes[0])
            if fid not in rows:
                rows[fid] = {"id": fid, "value": "not applicable", "unit": "text", "period": "All figures",
                             "basis": "pro forma", "source": item["source"], "recomputed": None,
                             "notes": f"Not applicable: {item.get('reason', '')}".strip()}
            continue
        if name == "Scenario name":
            continue
        need = prefixes if name in ("Debt terms", "Sale assumptions", "Trailing figures") else [prefixes[0]]
        for p in need:
            have = any(r["id"].startswith(p) and r["value"] is not None for r in rows.values())
            if not have:
                fid = p if not p.endswith(".") else PLACEHOLDER[name]
                if fid not in rows:
                    rows[fid] = {"id": fid, "value": None, "unit": "text", "period": "All figures",
                                 "basis": "pro forma", "source": "UNSOURCED", "recomputed": None,
                                 "notes": f"MISSING: contract item {name} is not in the documents; ask the sponsor"}
    derivable = cross_check(rows)
    propagate_inputs(rows)

    out = args.out_dir
    data = csv_bytes(rows)
    files = {"results.csv": data}
    for mf in spec.get("model_files", []):
        p = mf if os.path.isabs(mf) else os.path.join(os.path.dirname(os.path.abspath(args.figures)), mf)
        if not os.path.exists(p):
            print(f"Nothing written.\nERROR: model file not found: {mf}")
            return 1
        name = os.path.basename(p)
        if name in RESERVED:
            print(f"Nothing written.\nERROR: model file {mf} is named {name}, which the export writes itself. "
                  "Rename the copy before exporting.")
            return 1
        if name in files:
            print(f"Nothing written.\nERROR: two model files are both named {name}. Rename one before exporting.")
            return 1
        files[name] = open(p, "rb").read()
    hashes = {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}
    sha_text = "".join(f"{hashes[n]}  {n}\n" for n in sorted(hashes))
    existing = os.path.join(out, "export.sha256")
    if os.path.exists(existing) and open(existing, encoding="utf-8").read() != sha_text and not args.replace:
        print(f"Nothing written. A different export is already in {out}. "
              "Pass --replace only after the user confirms the new export.")
        return 3
    os.makedirs(out, exist_ok=True)
    for n, b in files.items():
        with open(os.path.join(out, n), "wb") as fh:
            fh.write(b)
    with open(existing, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(sha_text)
    flagged = report(rows, derivable)
    print(f"Wrote {len(rows)} rows to {out}: {', '.join(sorted(files))}, export.sha256")
    return 2 if flagged else 0


def report(rows, derivable, as_json=False):
    flagged = []
    for fid in sorted(rows):
        r = rows[fid]
        state = omlib.row_state(r)
        if state:
            flagged.append({"id": fid, "state": state, "source": r.get("source"), "notes": r.get("notes")})
    derived = [fid for fid in sorted(rows) if "DERIVED:" in (rows[fid].get("notes") or "")]
    if as_json:
        print(json.dumps({"flagged": flagged, "derived": derived, "derivable_not_in_export": derivable}, indent=2))
    else:
        for f in flagged:
            print(f"{f['state']}: {f['id']} | source: {f['source']} | {f['notes']}")
        for fid in derived:
            print(f"DERIVED: {fid} | {rows[fid]['source']}")
        for d in derivable:
            print(f"DERIVABLE, NOT IN EXPORT: {d['id']} = {d['formula']} would be {d['would_be']!r}. Not printed.")
    return flagged


def check(args):
    d = args.dir
    sha = os.path.join(d, "export.sha256")
    if not os.path.exists(sha):
        print(f"FAIL: {sha} not found")
        return 1
    ok = True
    lines = [ln for ln in open(sha, encoding="utf-8").read().splitlines() if ln.strip()]
    names = []
    for ln in lines:
        h, _, name = ln.partition("  ")
        if not re.fullmatch(r"[0-9a-f]{64}", h.strip()) or not name.strip():
            print(f"FAIL: malformed manifest line: {ln[:80]!r}")
            ok = False
            continue
        names.append(name.strip())
    if "results.csv" not in names:
        print("FAIL: export.sha256 has no entry for results.csv, so the figures cannot be verified")
        return 1
    for ln in lines:
        h, _, name = ln.partition("  ")
        if name.strip() not in names:
            continue
        p = os.path.join(d, name.strip())
        got = omlib.sha256_file(p) if os.path.exists(p) else None
        status = "OK" if got == h.strip() else "FAILED"
        ok = ok and status == "OK"
        if not args.json:
            print(f"{name.strip()}: {status}")
    if args.baseline:
        same = open(args.baseline, encoding="utf-8").read().split() == open(sha, encoding="utf-8").read().split()
        if not args.json:
            print("Baseline: " + ("MATCH" if same else "DIFFERENT (a new export; the user must confirm it)"))
        ok = ok and same
    if not ok:
        return 1
    rows = omlib.load_results(os.path.join(d, "results.csv"))
    derivable = cross_check(rows)
    propagate_inputs(rows)
    flagged = report(rows, derivable, args.json)
    return 2 if flagged else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("figures")
    b.add_argument("--out-dir", required=True)
    b.add_argument("--replace", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("dir")
    c.add_argument("--baseline")
    c.add_argument("--json", action="store_true")
    args = ap.parse_args()
    sys.exit(build(args) if args.cmd == "build" else check(args))


if __name__ == "__main__":
    main()
