#!/usr/bin/env python3
"""Write the frozen export for an offering memorandum (OM) builder (cre-underwriter v1.0.0).

Pure Python 3 standard library. No network. Writes three files into --out-dir:
  model.xlsx      the workbook: Figures, Cash flows and Inputs sheets
  results.csv     one row per figure: id, value, unit, period, basis, source, recomputed, notes
  export.sha256   SHA-256 of both files; check with `shasum -a 256 -c export.sha256`

Contract: references/om-export-contract.md. Any OM workflow that reads results.csv can use it.

Usage:
    python3 to_om_export.py INPUT.json --scenario "Sponsor case, 5-year hold" --out-dir frozen/
    python3 to_om_export.py INPUT.json --scenario "..." --out-dir frozen/ --replace

INPUT.json is the gp_underwrite.py input for the one case the OM prints, plus an `om_export`
block for what the calculator does not need (see assets/examples/juniper-flats-input.json):
  default_source     document cited, as "cell not cited", on rows whose input has no source of its own
  trailing_period    the T-12 period, for example "Apr 2025 to Mar 2026"
  rent_schedule      [{unit_type, units, in_place_rent, in_place_source, pro_forma_rent, pro_forma_source}]
  renovation_scope   [{group, units, cost, interior, source}]
  known_conflicts    [{ids: [id prefix, ...], note}], carried into `notes` as CONFLICT
debt.maturity_years and debt.maturity_source sit in the calculator's debt block. basis.capex_source
cites the stated budget, debt.terms_source the rate and term rows. A fixed-amount fee line
carries fee_basis.

Values are never rounded. The script calls gp_underwrite.analyze directly because its --json
output rounds to 6 places. A figure the inputs do not hold is written blank with a MISSING note,
never estimated. Output is byte-stable: the same input and scenario give the same hashes.

Exit codes: 0 complete. 1 nothing written (a calculator gate failed, a term the math uses is absent, or the input
is invalid).
2 written, but a row is MISSING or UNSOURCED. 3 nothing written (a different export is already in
--out-dir; pass --replace once the owner confirms a new export).
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import zipfile
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp_underwrite as gu  # noqa: E402

VERSION = "1.0.0"
FIELDS = ["id", "value", "unit", "period", "basis", "source", "recomputed", "notes"]
DASHES = (chr(0x2014), chr(0x2013))  # em dash, en dash
CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")  # illegal in the workbook's XML
CALC = "gp_underwrite.py"
UNCITED = ", cell not cited"
CONVENTION = f"{CALC}: waterfall convention{UNCITED}"

# Contract item -> id prefixes that must hold a value.
CONTRACT = [
    ("Fee table", ["fee."]),
    ("Preferred return", ["pref."]),
    ("Promote tiers", ["promote."]),
    ("Debt terms", ["debt.amount", "debt.rate", "debt.io_years", "debt.maturity_years"]),
    ("Rent schedule", ["rent."]),
    ("Renovation scope", ["reno."]),
    ("Trailing figures", ["trailing."]),
    ("Sale assumptions", ["sale.exit_cap", "sale.hold_years", "sale.cost_pct"]),
    ("Scenario name", ["scenario.name"]),
]


def slug(text, keep_parens=False):
    text = str(text) if keep_parens else re.sub(r"\(.*?\)", "", str(text))
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class Rows:
    def __init__(self, default_source):
        self.rows = []
        self.default_source = default_source

    def src(self, source):
        if source and str(source).strip():
            if self.default_source and re.match(r"[^,;]*!", str(source)):
                return f"{self.default_source} {source}"
            return source
        if self.default_source:
            return f"{self.default_source}{UNCITED}"
        return "UNSOURCED"

    def add(self, id_, value, unit, period, basis, source, recomputed=None, notes="", tol=None):
        if any(r["id"] == id_ for r in self.rows):
            raise ValueError(f"duplicate figure id {id_}")
        flags = []
        if isinstance(value, str) and not value.strip():
            value = None
        if value is None:
            flags.append("MISSING: not in the inputs; do not estimate")
        elif num(value) and num(recomputed):
            limit = tol if tol is not None else max(1e-6, abs(recomputed) * 1e-9)
            if abs(value - recomputed) > limit:
                flags.append(f"CONFLICT: stated {value!r} differs from recomputed {recomputed!r}")
        self.rows.append({"id": id_, "value": value, "unit": unit, "period": period, "basis": basis,
                          "source": source, "recomputed": recomputed,
                          "notes": "; ".join(flags + ([notes] if notes else []))})

    def conflict(self, prefixes, note):
        if not isinstance(prefixes, list) or not prefixes:
            raise ValueError(f"known_conflicts ids must be a non-empty list: {prefixes}")
        text = f"CONFLICT: {note}"
        hits = set()
        for p in prefixes:
            found = [r for r in self.rows if p and r["id"].startswith(p)]
            if not found:
                raise ValueError(f"known_conflicts id matches no figure: {p!r}")
            hits.update(r["id"] for r in found)
        for r in self.rows:
            if r["id"] in hits:
                r["notes"] = f"{text}; {r['notes']}" if r["notes"] else text


def add_deal(R, inp, scenario):
    m = inp["meta"]
    R.add("scenario.name", scenario, "text", "All figures", "pro forma", "Named by the deal owner")
    R.add("scenario.hold_years", inp["exit"]["hold_years"], "years", "All figures", "projected", R.src(None))
    for key, unit in (("property", "text"), ("address", "text"), ("units", "units"),
                      ("rentable_sf", "SF"), ("year_built", "year")):
        R.add(f"deal.{key}", m.get(key), unit, "At close", "actual", R.src(m.get("source")))


def add_price_and_uses(R, inp, a):
    base, p, units, sf = a["base"], inp["price"], inp["meta"].get("units"), inp["meta"].get("rentable_sf")
    price = base["price"]
    src = R.src(p.get("source"))
    R.add("price.asking", p.get("asking"), "USD", "At close", "actual", src, notes=f"tag {p.get('asking_tag', 'untagged')}")
    R.add("price.proposed", price, "USD", "At close", "pro forma", src, notes=f"tag {p.get('proposed_tag', 'untagged')}")
    if units:
        R.add("price.per_unit", price / units, "USD per unit", "At close", "pro forma", f"{CALC}: price / units",
              recomputed=p["proposed"] / inp["meta"]["units"])
    if sf:
        R.add("price.per_sf", price / sf, "USD per SF", "At close", "pro forma", f"{CALC}: price / rentable SF",
              recomputed=p["proposed"] / inp["meta"]["rentable_sf"])
    R.add("uses.purchase_price", price, "USD", "At close", "pro forma", src)
    for line in base["basis_lines"]:
        R.add(f"uses.{slug(line['label'])}", line["amount"], "USD", "At close", "pro forma", R.src(line["source"]),
              notes=f"tag {line['tag']}")
    total = price + sum(line["amount"] for line in base["basis_lines"])
    R.add("uses.total", base["all_in"], "USD", "At close", "pro forma", f"{CALC}: price plus every use", recomputed=total)
    stated = inp["basis"].get("all_in_stated")
    if stated is not None:
        R.add("uses.total_stated", stated, "USD", "At close", "pro forma", R.src(None), recomputed=base["all_in"], tol=0.5)
    R.add("sources.loan", base["loan"], "USD", "At close", "pro forma", f"{CALC}: debt sizing")
    R.add("sources.equity", base["equity"], "USD", "At close", "pro forma", f"{CALC}: uses less loan",
          recomputed=base["all_in"] - base["loan"])


def add_fees(R, inp, a):
    base = a["base"]
    hold = inp["exit"]["hold_years"]
    capex = inp["basis"].get("capex", 0.0)
    price = base["price"]
    for c, line in zip(inp["basis"]["components"], base["basis_lines"]):
        if not (line["gp_fee"] or "fee_basis" in c or "fee" in line["label"].lower()):
            continue
        key = f"fee.{slug(line['label'])}"
        src = R.src(line["source"])
        note = f"{line['label']}; tag {line['tag']}"
        if "pct_of_price" in c:
            R.add(f"{key}.rate", c["pct_of_price"], "fraction of price", "At close", "pro forma", src)
            R.add(f"{key}.amount", line["amount"], "USD", "At close", "pro forma", src,
                  recomputed=c["pct_of_price"] * price, notes=note)
        elif "pct_of_capex" in c:
            R.add(f"{key}.rate", c["pct_of_capex"], "fraction of capex", "At close", "pro forma", src)
            R.add(f"{key}.amount", line["amount"], "USD", "At close", "pro forma", src,
                  recomputed=c["pct_of_capex"] * capex, notes=note)
        else:
            R.add(f"{key}.basis", c.get("fee_basis"), "text", "At close", "pro forma", src)
            R.add(f"{key}.amount", line["amount"], "USD", "At close", "pro forma", src, notes=note)
    below = inp.get("below_noi", {})
    for item, row in zip(below.get("fixed", []) + below.get("pct_of_income", []), base["below_noi_rows"]):
        if not (row["gp_fee"] or "fee_basis" in item or "fee" in row["label"].lower()):
            continue
        key = f"fee.{slug(row['label'])}"
        src = R.src(item.get("source"))
        period = f"Years 1 to {hold}"
        if "pct" in item:
            R.add(f"{key}.rate", item["pct"], "fraction of total income", period, "projected", src)
            R.add(f"{key}.total", sum(row["values"]), "USD", period, "projected", src,
                  recomputed=item["pct"] * sum(base["income"][:hold]), notes=row["label"])
        else:
            R.add(f"{key}.basis", item.get("fee_basis"), "text", period, "projected", src)
            R.add(f"{key}.growth", item["growth"], "fraction per year", period, "projected", src)
            R.add(f"{key}.year_1", item["amount_y1"], "USD", "Year 1", "projected", src, notes=row["label"])
            R.add(f"{key}.total", sum(row["values"]), "USD", period, "projected", src, notes=row["label"])
    ex = inp["exit"]
    if ex["exit_fee_pct"] is not None:
        src = R.src(ex.get("source"))
        R.add("fee.exit_fee.rate", ex["exit_fee_pct"], "fraction of gross sale value", f"Year {hold}", "projected", src)
        R.add("fee.exit_fee.amount", base["exit_fee"], "USD", f"Year {hold}", "projected", src,
              recomputed=ex["exit_fee_pct"] * base["gross_sale"])
    if not any(r["id"].startswith("fee.") and not r["id"].startswith("fee.exit_fee") for r in R.rows):
        R.add("fee.table", None, "text", "At close", "pro forma", "UNSOURCED")


def yes_no(flag):
    return None if flag is None else "yes" if flag else "no"


def irr_value(res):
    return res["value"] if res["value"] is not None else gu.irr_text(res)


def add_waterfall(R, inp, a):
    w, wf, hold = inp.get("waterfall"), a["waterfall"], inp["exit"]["hold_years"]
    if not w:
        R.add("pref.rate", None, "fraction per year", "Hold", "pro forma", "UNSOURCED")
        R.add("promote.tier_1.hurdle", None, "text", "Hold", "pro forma", "UNSOURCED")
        return
    src = R.src(w.get("source"))
    rate = f"{w['pref_rate'] * 100:g}%"
    R.add("pref.rate", w["pref_rate"], "fraction per year", "Hold", "pro forma", src)
    if wf["type"] == "preferred_plus_common":
        pe = w["pref_equity"]
        P = wf["classes"]["Preferred equity"]["contributed"]
        if "pct_of_all_in" in pe:
            R.add("pref.pct_of_all_in", pe["pct_of_all_in"], "fraction of total uses", "At close", "pro forma", src)
        R.add("pref.equity_amount", P, "USD", "At close", "pro forma", src,
              recomputed=pe["amount"] if "amount" in pe else pe["pct_of_all_in"] * a["base"]["all_in"], tol=0.5)
        R.add("pref.profit_share", w.get("pref_profit_share"), "fraction of profit after common capital", "At sale", "pro forma", src)
        R.add("pref.gets_operating_cash_flow", yes_no(w.get("pref_gets_operating_cash_flow")), "text", "Hold", "pro forma", src)
        R.add("pref.accrual_method", "Simple, not compounded: rate x preferred capital each year, less operating cash paid",
              "text", "Hold", "pro forma", CONVENTION, notes="Confirm against the offering documents")
        R.add("pref.accrual_floor_zero", yes_no(w["accrual_floor_zero"]), "text", "Hold", "pro forma", f"Input assumption{UNCITED}")
        R.add("pref.accrual_at_sale", wf["pref_accrual_at_sale"], "USD", f"Year {hold}", "projected", f"{CALC}: unpaid pref at sale")
        R.add("promote.tier_1.hurdle", f"Preferred capital and accrued pref at {rate}, preferred profit share, then return of common capital",
              "text", "At sale", "pro forma", CONVENTION)
        R.add("promote.tier_1.lp_split", w["common_split_lp"], "fraction of residual", "At sale", "pro forma", src)
        R.add("promote.tier_1.gp_split", w["common_split_gp"], "fraction of residual", "At sale", "pro forma", src,
              recomputed=1 - w["common_split_lp"], tol=1e-9)
    else:
        R.add("pref.accruing", yes_no(w.get("pref_accruing")), "text", "Hold", "pro forma", src)
        R.add("pref.accrual_method", "Rate x total equity each year, plus unpaid pref when accruing, paid from operating cash",
              "text", "Hold", "pro forma", CONVENTION, notes="Confirm against the offering documents")
        R.add("promote.tier_1.hurdle", f"Each year, operating cash above the preferred return at {rate}, before any return of capital",
              "text", "Each year", "pro forma", CONVENTION)
        R.add("promote.tier_2.hurdle", "At sale, after unpaid pref and return of capital", "text", "At sale", "pro forma", CONVENTION)
        for tier, per in (("tier_1", "Each year"), ("tier_2", "At sale")):
            R.add(f"promote.{tier}.gp_split", w["promote_pct"], "fraction of residual", per, "pro forma", src)
            R.add(f"promote.{tier}.lp_split", 1 - w["promote_pct"], "fraction of residual", per, "pro forma", src)
    for label, amount in wf["tiers"]:
        R.add(f"waterfall.{slug(label)}", amount, "USD", f"Year {hold}", "projected", f"{CALC}: waterfall")
    R.add("waterfall.tie_out", wf["tie_out"], "USD", f"Year {hold}", "projected", f"{CALC}: proceeds less every tier", recomputed=0.0, tol=0.01)
    for name, c in wf["classes"].items():
        key = f"returns.{slug(name)}"
        R.add(f"{key}.irr", irr_value(c["irr"]), "fraction per year", f"Years 0 to {hold}", "projected", f"{CALC}: class cash flows")
        R.add(f"{key}.equity_multiple", c["em"], "x", f"Years 0 to {hold}", "projected", f"{CALC}: class cash flows",
              recomputed=(sum(c["cf"][1:]) / c["contributed"]) if c["contributed"] > 0 else None)


def add_debt(R, inp, a):
    d, base = inp["debt"], a["base"]
    src = R.src(d.get("sizing_source"))
    s = d["sizing"]
    expected = {"pct_of_all_in": s["value"] * base["all_in"], "pct_of_price": s["value"] * base["price"],
                "amount": s["value"]}[s["type"]]
    R.add("debt.amount", base["loan"], "USD", "At close", "pro forma",
          f"{CALC}: loan after sizing tests" if abs(base["loan"] - min(expected, base["all_in"])) > 0.5 else src,
          recomputed=min(expected, base["all_in"]), tol=0.5, notes=f"Recomputed is the stated sizing: {src}")
    terms = R.src(d.get("terms_source"))
    R.add("debt.rate", d["rate"], "fraction per year", "Loan term", "pro forma", terms)
    R.add("debt.io_years", d["io_years"], "years", "Loan term", "pro forma", terms)
    R.add("debt.amort_years", d["amort_years"], "years", "Loan term", "pro forma", terms)
    R.add("debt.maturity_years", d.get("maturity_years"), "years", "Loan term", "pro forma",
          R.src(d.get("maturity_source")))
    for t, row in enumerate(base["schedule"], 1):
        R.add(f"debt.debt_service.year_{t}", row["debt_service"], "USD", f"Year {t}", "projected", f"{CALC}: debt schedule")
        R.add(f"debt.dscr.year_{t}", base["dscr"][t - 1], "x", f"Year {t}", "projected", f"{CALC}: NOI / debt service",
              recomputed=(base["noi"][t - 1] / row["debt_service"]) if row["debt_service"] else None)


def add_rents(R, inp, ox):
    sched = ox.get("rent_schedule")
    bp = inp.get("business_plan") or {}
    if not sched:
        R.add("rent.schedule", None, "text", "At close", "actual", "UNSOURCED")
        return
    tot_units = tot_in = tot_pf = 0
    known_units = known_in = known_pf = True
    for u in sched:
        key = f"rent.{slug(u['unit_type'], keep_parens=True)}"
        src_in = R.src(u.get("in_place_source"))
        src_pf = R.src(u.get("pro_forma_source"))
        R.add(f"{key}.units", u.get("units"), "units", "At close", "actual", R.src(u.get("units_source")), notes=u["unit_type"])
        R.add(f"{key}.in_place_rent", u.get("in_place_rent"), "USD per unit per month", "At close", "actual", src_in)
        R.add(f"{key}.pro_forma_rent", u.get("pro_forma_rent"), "USD per unit per month", "After renovation", "pro forma", src_pf)
        n = u.get("units") or 0
        tot_units += n
        known_units = known_units and u.get("units") is not None
        known_in = known_in and u.get("in_place_rent") is not None
        known_pf = known_pf and u.get("pro_forma_rent") is not None
        tot_in += n * (u.get("in_place_rent") or 0)
        tot_pf += n * (u.get("pro_forma_rent") or 0)
    src = R.src(bp.get("source"))
    R.add("rent.units_total", inp["meta"].get("units"), "units", "At close", "actual", R.src(None), recomputed=tot_units if known_units else None)
    if bp.get("in_place_rent_monthly_total") is not None:
        R.add("rent.in_place_monthly_total", bp["in_place_rent_monthly_total"], "USD per month", "At close", "actual", src,
              recomputed=tot_in if known_in and known_units else None, tol=0.5)
    if bp.get("renovated_rent_monthly_total") is not None:
        R.add("rent.pro_forma_monthly_total", bp["renovated_rent_monthly_total"], "USD per month", "After renovation", "pro forma", src,
              recomputed=tot_pf if known_pf and known_units else None, tol=0.5)


def add_renovation(R, inp, ox):
    scope = ox.get("renovation_scope")
    if not scope:
        R.add("reno.scope", None, "text", "Business plan", "pro forma", "UNSOURCED")
        return
    for g in scope:
        key = f"reno.{slug(g['group'], keep_parens=True)}"
        src = R.src(g.get("source"))
        R.add(f"{key}.cost", g.get("cost"), "USD", "Business plan", "pro forma", src, notes=g["group"])
        if "units" in g:
            R.add(f"{key}.units", g["units"], "units", "Business plan", "pro forma", src)
    costs = [g.get("cost") for g in scope]
    bp = inp.get("business_plan") or {}
    stated = inp["basis"].get("capex")
    src = R.src(bp.get("source"))
    R.add("reno.budget_stated", stated, "USD", "Business plan", "pro forma", R.src(inp["basis"].get("capex_source")),
          recomputed=sum(costs) if None not in costs else None, tol=0.5, notes="Recomputed is the sum of the scope lines")
    if bp.get("capex_interior") is not None:
        interior = [g.get("cost") for g in scope if g.get("interior")]
        R.add("reno.interior_stated", bp["capex_interior"], "USD", "Business plan", "pro forma", src,
              recomputed=sum(interior) if interior and None not in interior else None, tol=0.5,
              notes="Recomputed is the sum of the interior scope lines")


def add_noi(R, inp, a, ox):
    n, base, hold = inp["noi"], a["base"], inp["exit"]["hold_years"]
    period = (ox.get("trailing_period") or "").strip() or None
    src = R.src(n.get("t12_source"))
    R.add("trailing.period", period, "text", period or "T-12", "trailing", src)
    R.add("trailing.noi", n["t12"], "USD", period or "T-12", "trailing", src, notes=f"tag {n.get('t12_tag', 'untagged')}")
    inc = n.get("t12_total_income")
    if inc is not None:
        R.add("trailing.total_income", inc, "USD", period or "T-12", "trailing", src)
        R.add("trailing.operating_costs", inc - n["t12"], "USD", period or "T-12", "trailing", f"{CALC}: income less NOI")
    R.add("trailing.cap_rate_on_price", n["t12"] / base["price"], "fraction", period or "T-12", "trailing",
          f"{CALC}: T-12 NOI / price", recomputed=n["t12"] / inp["price"]["proposed"])
    for rr in n.get("run_rate", []):
        R.add(f"noi.run_rate.{slug(rr['label'], keep_parens=True)}", rr["value"], "USD", "Annual", "pro forma", R.src(rr.get("source")),
              notes=f"{rr['label']}; tag {rr.get('tag', 'untagged')}")
    if n.get("broker") is not None:
        R.add("noi.broker", n["broker"], "USD", "Annual", "pro forma", R.src(n.get("broker_source")))
    ysrc = R.src(n.get("years_source"))
    for t in range(hold):
        R.add(f"noi.year_{t + 1}", base["noi"][t], "USD", f"Year {t + 1}", "projected", ysrc)
        if base["income"][t] is not None:
            R.add(f"income.year_{t + 1}", base["income"][t], "USD", f"Year {t + 1}", "projected", ysrc)
    R.add("noi.stabilized", a["base"]["noi"][a["stab_year"] - 1], "USD", f"Year {a['stab_year']}", "projected", ysrc)
    R.add("returns.yield_on_cost_stabilized", a["yoc_stabilized"], "fraction", f"Year {a['stab_year']}", "projected",
          f"{CALC}: stabilized NOI / total uses", recomputed=base["noi"][a["stab_year"] - 1] / base["all_in"])


def add_sale(R, inp, a):
    ex, base, hold = inp["exit"], a["base"], inp["exit"]["hold_years"]
    src = R.src(ex.get("source"))
    per = f"Year {hold}"
    R.add("sale.exit_cap", ex["exit_cap"], "fraction", per, "projected", src)
    R.add("sale.hold_years", hold, "years", per, "projected", src)
    R.add("sale.cost_pct", ex.get("sale_cost_pct"), "fraction of gross sale value", per, "projected", src)
    noi_year = hold + 1 if ex.get("exit_noi_basis", "year_n") == "forward" else hold
    R.add("sale.exit_noi", base["exit_noi"], "USD", f"Year {noi_year}", "projected", R.src(inp["noi"].get("years_source")))
    R.add("sale.gross_value", base["gross_sale"], "USD", per, "projected", f"{CALC}: exit NOI / exit cap",
          recomputed=base["exit_noi"] / ex["exit_cap"])
    R.add("sale.costs", base["sale_cost"], "USD", per, "projected", f"{CALC}: gross value x cost rate",
          recomputed=base["gross_sale"] * ex.get("sale_cost_pct", 0.0))
    R.add("sale.loan_payoff", base["loan_payoff"], "USD", per, "projected", f"{CALC}: debt schedule")
    R.add("sale.net_proceeds_levered", base["net_sale_levered"], "USD", per, "projected", f"{CALC}: gross less costs, exit fee and payoff",
          recomputed=base["gross_sale"] - base["sale_cost"] - base["exit_fee"] - base["loan_payoff"])


def add_returns(R, inp, a):
    base, hold = a["base"], inp["exit"]["hold_years"]
    per = f"Years 0 to {hold}"
    R.add("returns.levered_irr", irr_value(base["levered_irr"]), "fraction per year", per, "projected", f"{CALC}: before promote")
    R.add("returns.levered_equity_multiple", base["levered_em"], "x", per, "projected", f"{CALC}: before promote",
          recomputed=sum(base["levered_cf"][1:]) / base["equity"] if base["equity"] > 0 else None)
    R.add("returns.unlevered_irr", irr_value(base["unlevered_irr"]), "fraction per year", per, "projected", f"{CALC}: before promote")
    R.add("returns.average_cash_on_cash", base["avg_cash_on_cash"], "fraction per year", f"Years 1 to {hold}", "projected", f"{CALC}: before promote",
          recomputed=(sum(base["levered_ops"]) / hold) / base["equity"] if base["equity"] > 0 else None)
    tol = {"pct": 0.0005, "x": 0.005, "usd": 1.0}
    for r in a["sponsor_recon"]:
        R.add(f"sponsor.{r['metric']}", r["sponsor"], {"pct": "fraction", "x": "x", "usd": "USD"}.get(r["kind"], "number"),
              {"year1_dscr": "Year 1", "exit_value": f"Year {hold}"}.get(r["metric"], per), "projected", R.src(r["source"]),
              recomputed=r["model"], tol=tol.get(r["kind"]),
              notes="Sponsor's printed figure; recomputed is the calculator's")


def flatten(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from flatten(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from flatten(v, f"{path}[{i}]")
    else:
        yield path, obj


def cash_flow_sheet(a):
    base = a["base"]
    hold = len(base["schedule"])
    rows = [["Line"] + ["Year 0"] + [f"Year {t}" for t in range(1, hold + 1)]]
    rows.append(["Total income", None] + base["income"][:hold])
    rows.append(["NOI", None] + base["noi"][:hold])
    rows.append(["Below-NOI items", None] + base["below_noi_total"])
    rows.append(["Debt service", None] + [s["debt_service"] for s in base["schedule"]])
    rows.append(["Loan balance, year end", None] + [s["end_balance"] for s in base["schedule"]])
    rows.append(["DSCR", None] + base["dscr"])
    rows.append(["Unlevered cash flow"] + base["unlevered_cf"])
    rows.append(["Levered cash flow"] + base["levered_cf"])
    return rows


def col(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def sheet_xml(rows):
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
    for r, row in enumerate(rows, 1):
        cells = []
        for c, v in enumerate(row):
            if v is None:
                continue
            ref = f"{col(c)}{r}"
            if num(v):
                cells.append(f'<c r="{ref}"><v>{v!r}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>')
        out.append(f'<row r="{r}">{"".join(cells)}</row>')
    out.append("</sheetData></worksheet>")
    return "".join(out)


def workbook_bytes(sheets):
    names = list(sheets)
    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>']
    ct += [f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
           for i in range(1, len(names) + 1)]
    ct.append("</Types>")
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>')
    wb = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>']
    wb += [f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(names, 1)]
    wb.append("</sheets></workbook>")
    wbrels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
              '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    wbrels += [f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
               f'Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(names) + 1)]
    wbrels.append("</Relationships>")
    parts = [("[Content_Types].xml", "".join(ct)), ("_rels/.rels", rels), ("xl/workbook.xml", "".join(wb)),
             ("xl/_rels/workbook.xml.rels", "".join(wbrels))]
    parts += [(f"xl/worksheets/sheet{i}.xml", sheet_xml(sheets[n])) for i, n in enumerate(names, 1)]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for name, text in parts:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            z.writestr(info, text.encode("utf-8"))
    return buf.getvalue()


def csv_bytes(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: ("" if r[k] is None else repr(r[k]) if isinstance(r[k], float) else r[k]) for k in FIELDS})
    return buf.getvalue().encode("utf-8")


def check_terms(inp):
    """The calculator defaults these when absent, and exported figures depend on them."""
    w = inp.get("waterfall") or {}
    d = inp["debt"]
    terms = [("debt", d, k) for k in ("io_years", "amort_years", "constrain_to_sizing_tests")]
    terms += [("exit", inp["exit"], k) for k in ("sale_cost_pct", "exit_fee_pct", "exit_noi_basis")]
    terms += [("basis", inp["basis"], "capex"), ("noi", inp["noi"], "stabilized_year"), ("input", inp, "below_noi")]
    if w.get("type") == "preferred_plus_common":
        terms += [("waterfall", w, k) for k in ("pref_profit_share", "pref_gets_operating_cash_flow", "accrual_floor_zero")]
    elif w.get("type") == "simple":
        terms += [("waterfall", w, k) for k in ("pref_accruing", "gp_coinvest_pct")]
    if d.get("constrain_to_sizing_tests"):
        tests = d.get("sizing_tests") or {}
        terms.append(("debt.sizing_tests", tests, "noi_basis"))
        if not (tests.get("dscr_min") or tests.get("debt_yield_min")):
            raise ValueError("constrain_to_sizing_tests needs dscr_min or debt_yield_min")
    for item in (inp.get("below_noi") or {}).get("fixed", []):
        terms.append((f"below_noi {item.get('label')}", item, "growth"))
    absent = [f"{block}.{k}" for block, src, k in terms if src.get(k) is None]
    if absent:
        raise ValueError(f"state these terms, zero included: {', '.join(absent)}")
    if inp["exit"]["exit_noi_basis"] not in ("year_n", "forward"):
        raise ValueError("exit.exit_noi_basis must be year_n or forward")
    if d["constrain_to_sizing_tests"] and d["sizing_tests"]["noi_basis"] not in ("year1", "in_place"):
        raise ValueError("debt.sizing_tests.noi_basis must be year1 or in_place")
    if d.get("maturity_years") is not None and d["maturity_years"] < inp["exit"]["hold_years"]:
        raise ValueError("the loan matures before the modeled sale; resolve this with the owner")


def build(inp, scenario, input_bytes):
    check_terms(inp)
    a = gu.analyze(inp)
    failed = [c for c in a["checks"] if c["result"] == "FAIL"]
    if failed:
        raise SystemExit("calculator gate failed, nothing written: " + "; ".join(c["check"] for c in failed))
    ox = inp.get("om_export") or {}
    R = Rows(ox.get("default_source"))
    add_deal(R, inp, scenario)
    add_price_and_uses(R, inp, a)
    add_fees(R, inp, a)
    add_waterfall(R, inp, a)
    add_debt(R, inp, a)
    add_rents(R, inp, ox)
    add_renovation(R, inp, ox)
    add_noi(R, inp, a, ox)
    add_sale(R, inp, a)
    add_returns(R, inp, a)
    R.add("export.skill_version", VERSION, "text", "All figures", "pro forma", "to_om_export.py")
    R.add("export.input_sha256", hashlib.sha256(input_bytes).hexdigest(), "text", "All figures", "pro forma", "SHA-256 of the input JSON")
    for k in ox.get("known_conflicts", []):
        R.conflict(k["ids"], k["note"])
    budget = next((r for r in R.rows if r["id"] == "reno.budget_stated"), None)
    if budget and budget["notes"].startswith("CONFLICT:"):
        ids = [f"uses.{slug(c['label'])}" for c in inp["basis"]["components"] if "pct_of_capex" in c]
        ids += [f"fee.{slug(c['label'])}.amount" for c in inp["basis"]["components"] if "pct_of_capex" in c
                and any(r["id"] == f"fee.{slug(c['label'])}.amount" for r in R.rows)]
        if ids:
            R.conflict(ids, "Computed from basis.capex, which does not tie to the renovation scope lines.")
    return a, R.rows


def coverage(rows):
    out = []
    for item, prefixes in CONTRACT:
        gaps = []
        for p in prefixes:
            hits = [r for r in rows if r["id"].startswith(p)]
            if not hits:
                gaps.append(p)
            gaps += [r["id"] for r in hits if r["value"] is None]
        out.append((item, gaps))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write the frozen OM export")
    ap.add_argument("input", help="gp_underwrite.py input JSON for the OM's case, with an om_export block")
    ap.add_argument("--scenario", required=True, help="the governing scenario, named by the deal owner")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--replace", action="store_true", help="replace a different export; the owner has confirmed it")
    args = ap.parse_args(argv)
    if not args.scenario.strip():
        raise SystemExit("--scenario is empty; ask the deal owner which scenario governs")
    with open(args.input, "rb") as fh:
        raw = fh.read()
    def reject(name):
        raise SystemExit(f"invalid input, nothing written: {name} is not a number")
    inp = json.loads(raw, parse_constant=reject)
    try:
        a, rows = build(inp, args.scenario.strip(), raw)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, ZeroDivisionError) as e:
        raise SystemExit(f"invalid input, nothing written: {e!r}")
    text = "".join(str(v) for r in rows for v in r.values()) + "".join(f"{p}{v}" for p, v in flatten(inp))
    for ch in DASHES:
        if ch in text:
            raise SystemExit("input text contains an em or en dash, nothing written; fix the labels")
    if CONTROL.search(text):
        raise SystemExit("input text contains a control character, nothing written; fix the labels")
    results = csv_bytes(rows)
    model = workbook_bytes({
        "Figures": [FIELDS] + [[r[k] for k in FIELDS] for r in rows],
        "Cash flows": cash_flow_sheet(a),
        "Inputs": [["path", "value"]] + [[p, v] for p, v in flatten(inp)],
    })
    sums = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n, b in (("model.xlsx", model), ("results.csv", results)))
    files = {"model.xlsx": model, "results.csv": results, "export.sha256": sums.encode()}
    on_disk = {}
    for name in files:
        path = os.path.join(args.out_dir, name)
        if os.path.exists(path):
            with open(path, "rb") as fh:
                on_disk[name] = fh.read()
    if on_disk and on_disk != files and not args.replace:
        print(f"A different export is already in {args.out_dir}. Nothing written. "
              "Pass --replace once the owner confirms the new export.", file=sys.stderr)
        return 3
    os.makedirs(args.out_dir, exist_ok=True)
    for name, data in files.items():
        with open(os.path.join(args.out_dir, name), "wb") as fh:
            fh.write(data)
    conflicts = [r["id"] for r in rows if "CONFLICT:" in r["notes"]]
    missing = [r["id"] for r in rows if r["value"] is None]
    unsourced = [r["id"] for r in rows if r["source"] == "UNSOURCED" and r["value"] is not None]
    uncited = [r["id"] for r in rows if r["source"].endswith(UNCITED)]
    print(f"Scenario: {args.scenario.strip()}")
    print(f"Rows: {len(rows)}. CONFLICT rows: {len(conflicts)}. MISSING rows: {len(missing)}. "
          f"UNSOURCED rows: {len(unsourced)}. Rows with no cell or page: {len(uncited)}.")
    cov = coverage(rows)
    for item, gaps in cov:
        print(f"  {item}: {'covered' if not gaps else 'MISSING ' + ', '.join(gaps)}")
    for label, ids in (("MISSING", missing), ("UNSOURCED", unsourced), ("CONFLICT", conflicts), ("No cell or page", uncited)):
        if ids:
            print(f"{label}: {', '.join(ids)}")
    print(sums, end="")
    return 2 if missing or unsourced or any(g for _, g in cov) else 0


if __name__ == "__main__":
    sys.exit(main())
