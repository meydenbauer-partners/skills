#!/usr/bin/env python3
"""GP-buyer underwriting calculator for the cre-underwriter skill (v1.0.0).

Pure Python 3 standard library. No third-party packages, no network, no file writes.

Usage:
    python3 gp_underwrite.py INPUT.json            # markdown tables for the memo
    python3 gp_underwrite.py INPUT.json --json     # machine-readable results
    python3 gp_underwrite.py INPUT.json --both     # markdown, then JSON

Input schema: see assets/examples/juniper-flats-input.json (a fictional deal) and
references/gp-buyer-workflow.md.

Conventions (all stated so the memo can cite them):
- Project-level levered returns are struck on TOTAL equity (all-in basis less loan) BEFORE any
  promote or waterfall. Unlevered returns are struck on the all-in basis.
- Annual periods, end-of-year cash flows, one t0 outflow. IRR is solved by bisection on the
  dated vector; a solver that cannot bracket the root reports a bound, never a number.
- Debt service is computed monthly: interest-only years first, then a level-payment
  amortization over `amort_years` starting after the IO period. Payoff = balance at sale.
- Exit value = exit NOI / exit cap. Exit cap is an input, never derived from the entry cap.
- Sale proceeds are net of sale costs, exit fee and (levered) loan payoff.
- Every derived figure is tagged D (derived); inputs carry the tag supplied in the JSON.
"""

import argparse
import copy
import json
import math
import sys

VERSION = "1.0.0"

# ----------------------------------------------------------------------------- formatting
# Output rules (references/output-format.md): dollars whole with thousands separators,
# percentages one decimal, multiples two decimals, ASCII hyphen for negatives, no em or en
# dashes anywhere.


def usd(x):
    if x is None:
        return "n/a"
    return f"{int(round(x)):,}"


def pct(x):
    if x is None:
        return "n/a"
    return f"{x * 100:.1f}%"


def mult(x):
    if x is None:
        return "n/a"
    return f"{x:.2f}x"


def bps(x):
    if x is None:
        return "n/a"
    return f"{int(round(x * 10000)):,} bps"


def irr_text(res):
    if res["value"] is not None:
        return pct(res["value"])
    if res["bound"] == "floor":
        return "below -99.0% (solver floor)"
    if res["bound"] == "ceiling":
        return "above 1,000.0% (solver ceiling)"
    return "unresolved"


# ----------------------------------------------------------------------------- math core


def npv(rate, cfs):
    return sum(cf / (1.0 + rate) ** t for t, cf in enumerate(cfs))


def irr(cfs, lo=-0.99, hi=10.0, tol=1e-10, max_iter=500):
    """Bisection IRR with honest bound reporting.

    Returns {"value": float|None, "bound": None|"floor"|"ceiling"|"unresolved",
             "sign_changes": int, "npv_at_root": float|None}
    """
    signs = [1 if c > 0 else -1 for c in cfs if c != 0]
    sign_changes = sum(1 for a, b in zip(signs, signs[1:]) if a != b)
    out = {"value": None, "bound": None, "sign_changes": sign_changes, "npv_at_root": None}
    if sign_changes == 0:
        # No sign change means no root. Every flow negative is a total loss (below the floor);
        # every flow positive is above the ceiling. An empty vector stays unresolved.
        out["bound"] = "floor" if signs and signs[0] < 0 else "ceiling" if signs else "unresolved"
        return out
    f_lo, f_hi = npv(lo, cfs), npv(hi, cfs)
    if f_lo * f_hi > 0:
        # NPV is decreasing in rate for a conventional vector (outflow first).
        if f_hi > 0:
            out["bound"] = "ceiling"
        elif f_lo < 0:
            out["bound"] = "floor"
        else:
            out["bound"] = "unresolved"
        return out
    a, b = lo, hi
    for _ in range(max_iter):
        m = (a + b) / 2.0
        f_m = npv(m, cfs)
        if abs(f_m) < 1e-9 or (b - a) / 2.0 < tol:
            break
        if f_lo * f_m < 0:
            b = m
        else:
            a, f_lo = m, f_m
    root = (a + b) / 2.0
    # Rail check: a root within tolerance of either rail is a saturated bound, not an answer.
    if abs(root - lo) < 1e-6:
        out["bound"] = "floor"
        return out
    if abs(root - hi) < 1e-6:
        out["bound"] = "ceiling"
        return out
    out["value"] = root
    out["npv_at_root"] = npv(root, cfs)
    return out


def annuity_payment_monthly(principal, annual_rate, years):
    r = annual_rate / 12.0
    n = int(round(years * 12))
    if r == 0:
        return principal / n
    return principal * r * (1 + r) ** n / ((1 + r) ** n - 1)


def debt_schedule(loan, rate, io_years, amort_years, years):
    """Monthly schedule rolled up to annual rows."""
    rows = []
    bal = loan
    pmt_amort = annuity_payment_monthly(loan, rate, amort_years) if amort_years else None
    for y in range(1, years + 1):
        ds = interest = principal = 0.0
        for _ in range(12):
            i = bal * rate / 12.0
            if y <= io_years or pmt_amort is None:
                p = 0.0
                pay = i
            else:
                pay = pmt_amort
                p = pay - i
            bal -= p
            ds += pay
            interest += i
            principal += p
        rows.append({"year": y, "debt_service": ds, "interest": interest,
                     "principal": principal, "end_balance": bal})
    return rows


def amort_constant(rate, amort_years):
    return annuity_payment_monthly(1.0, rate, amort_years) * 12.0


# ----------------------------------------------------------------------------- scenario build


def basis_at_price(inp, price):
    b = inp["basis"]
    capex = b.get("capex", 0.0)
    lines = []
    for c in b["components"]:
        if "amount" in c:
            amt = c["amount"]
        elif "pct_of_price" in c:
            amt = c["pct_of_price"] * price
        elif "pct_of_capex" in c:
            amt = c["pct_of_capex"] * capex
        else:
            raise ValueError(f"basis component {c.get('label')} needs amount, pct_of_price or pct_of_capex")
        lines.append({"label": c["label"], "amount": amt, "tag": c.get("tag", "untagged"),
                      "gp_fee": bool(c.get("gp_fee", False)), "source": c.get("source", "")})
    all_in = price + sum(l["amount"] for l in lines)
    return all_in, lines


def loan_amount(inp, price, all_in, noi_y1, noi_inplace):
    d = inp["debt"]
    s = d["sizing"]
    if s["type"] == "pct_of_all_in":
        loan = s["value"] * all_in
    elif s["type"] == "pct_of_price":
        loan = s["value"] * price
    elif s["type"] == "amount":
        loan = s["value"]
    else:
        raise ValueError("debt.sizing.type must be pct_of_all_in, pct_of_price or amount")
    if d.get("constrain_to_sizing_tests"):
        t = d.get("sizing_tests", {})
        k = amort_constant(d["rate"], d["amort_years"])
        basis_noi = noi_y1 if t.get("noi_basis", "year1") == "year1" else noi_inplace
        caps = []
        if t.get("dscr_min"):
            caps.append(basis_noi / t["dscr_min"] / k)
        if t.get("debt_yield_min"):
            caps.append(basis_noi / t["debt_yield_min"])
        if caps:
            loan = min(loan, min(caps))
    return min(loan, all_in)


def operating_series(inp, sc):
    """Income, opex, NOI per year after scenario overrides."""
    n = inp["noi"]
    hold = inp["exit"]["hold_years"]
    need = hold + (1 if inp["exit"].get("exit_noi_basis", "year_n") == "forward" else 0)
    noi = list(n["years"])
    inc = list(n.get("total_income_years") or [None] * len(noi))
    if len(noi) < need:
        raise ValueError(f"noi.years needs at least {need} years for this exit basis")
    opex = [(i - x) if i is not None else None for i, x in zip(inc, noi)]
    inc0 = n.get("t12_total_income")
    noi0 = n["t12"]
    opex0 = (inc0 - noi0) if inc0 is not None else None

    capture = sc.get("income_capture", 1.0)
    if capture != 1.0:
        if inc0 is None or None in inc:
            raise ValueError("income_capture needs noi.t12_total_income and noi.total_income_years")
        inc = [inc0 + capture * (i - inc0) for i in inc]
    pc = sc.get("premium_capture", 1.0)
    if pc != 1.0:
        bp = inp.get("business_plan")
        if not bp or None in inc:
            raise ValueError("premium_capture needs business_plan rents and noi.total_income_years")
        prem = (bp["renovated_rent_monthly_total"] - bp["in_place_rent_monthly_total"]) * 12
        inc1 = inc[0]
        inc = [i - (1 - pc) * prem * (i / inc1) for i in inc]
    shock = sc.get("opex_shock", 0.0)
    if shock:
        if None in opex:
            raise ValueError("opex_shock needs noi.total_income_years")
        opex = [o * (1 + shock) for o in opex]
    if capture != 1.0 or shock or pc != 1.0:
        noi = [i - o for i, o in zip(inc, opex)]
    delay = int(sc.get("delay_years", 0))
    if delay:
        base_inc = inc0 if inc0 is not None else None
        noi = [noi0] * delay + noi[: len(noi) - delay]
        inc = [base_inc] * delay + inc[: len(inc) - delay]
        opex = [opex0] * delay + opex[: len(opex) - delay]
    return inc, opex, noi


def below_noi_series(inp, inc, years):
    rows = []
    for item in inp.get("below_noi", {}).get("fixed", []):
        vals = [item["amount_y1"] * (1 + item.get("growth", 0.0)) ** t for t in range(years)]
        rows.append({"label": item["label"], "values": vals, "gp_fee": bool(item.get("gp_fee")),
                     "tag": item.get("tag", "untagged")})
    for item in inp.get("below_noi", {}).get("pct_of_income", []):
        if None in inc[:years]:
            raise ValueError("pct_of_income below-NOI items need noi.total_income_years")
        vals = [item["pct"] * inc[t] for t in range(years)]
        rows.append({"label": item["label"], "values": vals, "gp_fee": bool(item.get("gp_fee")),
                     "tag": item.get("tag", "untagged")})
    total = [sum(r["values"][t] for r in rows) for t in range(years)]
    return rows, total


def run(inp, sc=None):
    sc = sc or {}
    hold = inp["exit"]["hold_years"]
    price = sc.get("price", inp["price"]["proposed"])
    inc, opex, noi = operating_series(inp, sc)
    all_in, basis_lines = basis_at_price(inp, price)
    loan = loan_amount(inp, price, all_in, noi[0], inp["noi"]["t12"])
    equity = all_in - loan
    d = inp["debt"]
    sched = debt_schedule(loan, d["rate"], d.get("io_years", 0), d.get("amort_years", 30), hold)
    below_rows, below = below_noi_series(inp, inc, hold)

    ex = inp["exit"]
    exit_cap = ex["exit_cap"] + sc.get("exit_cap_delta", 0.0)
    exit_noi = noi[hold] if ex.get("exit_noi_basis", "year_n") == "forward" else noi[hold - 1]
    gross_sale = exit_noi / exit_cap
    sale_cost = gross_sale * ex.get("sale_cost_pct", 0.0)
    exit_fee = gross_sale * ex.get("exit_fee_pct", 0.0)
    net_unlev = gross_sale - sale_cost - exit_fee
    payoff = sched[-1]["end_balance"]
    net_lev = net_unlev - payoff

    unlev_ops = [noi[t] - below[t] for t in range(hold)]
    lev_ops = [unlev_ops[t] - sched[t]["debt_service"] for t in range(hold)]
    unlev_cf = [-all_in] + unlev_ops[:-1] + [unlev_ops[-1] + net_unlev]
    lev_cf = [-equity] + lev_ops[:-1] + [lev_ops[-1] + net_lev]

    lev_irr = irr(lev_cf)
    unlev_irr = irr(unlev_cf)
    lev_em = sum(lev_cf[1:]) / equity if equity > 0 else None
    unlev_em = sum(unlev_cf[1:]) / all_in
    avg_coc = (sum(lev_ops) / hold) / equity if equity > 0 else None
    dscr = [noi[t] / sched[t]["debt_service"] if sched[t]["debt_service"] else None for t in range(hold)]

    return {
        "price": price, "all_in": all_in, "basis_lines": basis_lines, "loan": loan, "equity": equity,
        "income": inc[:hold + 1], "opex": opex[:hold + 1], "noi": noi[:hold + 1],
        "below_noi_rows": below_rows, "below_noi_total": below, "schedule": sched,
        "exit_cap": exit_cap, "exit_noi": exit_noi, "gross_sale": gross_sale, "sale_cost": sale_cost,
        "exit_fee": exit_fee, "net_sale_unlevered": net_unlev, "loan_payoff": payoff,
        "net_sale_levered": net_lev, "unlevered_ops": unlev_ops, "levered_ops": lev_ops,
        "unlevered_cf": unlev_cf, "levered_cf": lev_cf, "levered_irr": lev_irr,
        "unlevered_irr": unlev_irr, "levered_em": lev_em, "unlevered_em": unlev_em,
        "avg_cash_on_cash": avg_coc, "dscr": dscr, "min_dscr": min(x for x in dscr if x is not None),
    }


# ----------------------------------------------------------------------------- waterfalls


def waterfall(inp, r):
    w = inp.get("waterfall")
    if not w:
        return None
    hold = inp["exit"]["hold_years"]
    ops = r["levered_ops"]
    sale = r["net_sale_levered"]
    equity = r["equity"]
    capital_calls = [max(0.0, -x) for x in ops]
    dist_ops = [max(0.0, x) for x in ops]

    if w["type"] == "preferred_plus_common":
        P = w["pref_equity"]["amount"] if "amount" in w["pref_equity"] else w["pref_equity"]["pct_of_all_in"] * r["all_in"]
        P = min(P, equity)
        C = equity - P
        rate = w["pref_rate"]
        pref_ops = dist_ops if w.get("pref_gets_operating_cash_flow", True) else [0.0] * hold
        common_ops = [0.0] * hold if w.get("pref_gets_operating_cash_flow", True) else dist_ops
        accrual = 0.0
        for t in range(hold):
            accrual = accrual + P * rate - pref_ops[t]
        if w.get("accrual_floor_zero", False):
            accrual = max(0.0, accrual)
        S = max(0.0, sale)
        pref_base = max(0.0, P + accrual)
        pay_pref = min(S, pref_base)
        r1 = S - pay_pref
        pref_profit = w.get("pref_profit_share", 0.0) * max(0.0, r1 - C)
        r2 = r1 - pref_profit
        common_roc = min(r2, C)
        r3 = max(0.0, r2 - common_roc)
        gp_split = w["common_split_gp"]
        lp_split = w["common_split_lp"]
        promote = gp_split * r3
        common_holders = common_roc + lp_split * r3
        g = w.get("gp_coinvest_pct_of_common")
        pref_cf = [-P] + pref_ops[:-1] + [pref_ops[-1] + pay_pref + pref_profit]
        common_cf = [-C] + [common_ops[t] - capital_calls[t] for t in range(hold - 1)] + \
                    [common_ops[-1] - capital_calls[-1] + common_holders]
        classes = {
            "Preferred equity": {"contributed": P, "cf": pref_cf},
            "Common equity (before promote share)": {"contributed": C, "cf": common_cf},
        }
        gp_coinvest_cf = None
        if g is not None:
            gp_coinvest_cf = [x * g for x in common_cf]
            lp_common_cf = [x * (1 - g) for x in common_cf]
            if g < 1:
                classes["Common LP (excl. GP co-invest)"] = {"contributed": C * (1 - g), "cf": lp_common_cf}
        tiers = [
            ("Net sale proceeds after loan payoff", S),
            ("Pref equity: capital plus accrued pref", pay_pref),
            ("Pref equity: profit participation", pref_profit),
            ("Common: return of capital", common_roc),
            ("Residual split to common holders", lp_split * r3),
            ("Residual split to GP (promote)", promote),
        ]
        check = S - (pay_pref + pref_profit + common_roc + lp_split * r3 + promote)
        out = {"type": w["type"], "classes": classes, "promote": promote,
               "gp_coinvest_cf": gp_coinvest_cf, "tiers": tiers, "tie_out": check,
               "pref_accrual_at_sale": accrual, "capital_calls": capital_calls}
    elif w["type"] == "simple":
        g = w.get("gp_coinvest_pct", 0.0)
        rate = w["pref_rate"]
        accruing = w.get("pref_accruing", True)
        promote_pct = w["promote_pct"]
        unpaid = 0.0
        inv_cf = [-equity]
        promote_flows = [0.0]
        for t in range(hold):
            due = equity * rate + (unpaid if accruing else 0.0)
            pay = min(dist_ops[t], due)
            unpaid = (due - pay) if accruing else 0.0
            excess = dist_ops[t] - pay
            prom = promote_pct * excess
            inv_cf.append(pay + excess - prom - capital_calls[t])
            promote_flows.append(prom)
        S = max(0.0, sale)
        pay_pref = min(S, unpaid)
        r1 = S - pay_pref
        roc = min(r1, equity)
        r2 = max(0.0, r1 - roc)
        prom = promote_pct * r2
        inv_cf[-1] += pay_pref + roc + r2 - prom
        promote_flows[-1] += prom
        promote = sum(promote_flows)
        classes = {"All equity investors (incl. GP co-invest)": {"contributed": equity, "cf": inv_cf}}
        gp_coinvest_cf = [x * g for x in inv_cf] if g else None
        if g < 1:
            classes["LP net (excl. GP co-invest)"] = {"contributed": equity * (1 - g), "cf": [x * (1 - g) for x in inv_cf]}
        tiers = [("Net sale proceeds after loan payoff", S), ("Unpaid pref", pay_pref),
                 ("Return of capital", roc), ("Residual to investors", r2 - prom), ("Residual promote to GP", prom)]
        out = {"type": "simple", "classes": classes, "promote": promote, "gp_coinvest_cf": gp_coinvest_cf,
               "tiers": tiers, "tie_out": S - (pay_pref + roc + r2), "capital_calls": capital_calls}
    else:
        raise ValueError("waterfall.type must be preferred_plus_common or simple")

    for k, v in out["classes"].items():
        v["irr"] = irr(v["cf"])
        v["em"] = sum(v["cf"][1:]) / v["contributed"] if v["contributed"] > 0 else None
    return out


def gp_economics(inp, r, wf):
    lines = []
    for b in r["basis_lines"]:
        if b["gp_fee"]:
            lines.append((b["label"], b["amount"], "at close", b["tag"]))
    for row in r["below_noi_rows"]:
        if row["gp_fee"]:
            lines.append((row["label"], sum(row["values"]), f"years 1 to {inp['exit']['hold_years']}", row["tag"]))
    if inp["exit"].get("exit_fee_is_gp_fee", True) and r["exit_fee"]:
        lines.append(("Exit fee", r["exit_fee"], f"year {inp['exit']['hold_years']}", "D"))
    fees_total = sum(l[1] for l in lines)
    promote = wf["promote"] if wf else None
    coinvest = None
    if wf and wf.get("gp_coinvest_cf"):
        cf = wf["gp_coinvest_cf"]
        contributed = -cf[0]
        coinvest = {"contributed": contributed, "distributions": sum(cf[1:]),
                    "irr": irr(cf), "em": (sum(cf[1:]) / contributed) if contributed else None}
    return {"fee_lines": lines, "fees_total": fees_total, "promote": promote, "coinvest": coinvest,
            "gp_total_take": fees_total + (promote or 0.0)}


# ----------------------------------------------------------------------------- solve + verdict


def solve_max_bid(inp, target, sc=None):
    sc = dict(sc or {})
    t = inp.get("targets", {})
    proposed = inp["price"]["proposed"]
    asking = inp["price"].get("asking") or proposed
    lo, hi = t.get("price_search", [0.5 * proposed, 1.5 * max(asking, proposed)])

    def f(p):
        sc["price"] = p
        res = run(inp, sc)["levered_irr"]
        if res["value"] is None:
            return -1.0 if res["bound"] == "floor" else 1.0 if res["bound"] == "ceiling" else None
        return res["value"] - target

    f_lo, f_hi = f(lo), f(hi)
    if f_lo is None or f_hi is None:
        return {"price": None, "bound": "unresolved", "search": [lo, hi]}
    if f_lo < 0:
        return {"price": None, "bound": "floor", "search": [lo, hi]}
    if f_hi > 0:
        return {"price": None, "bound": "ceiling", "search": [lo, hi]}
    a, b = lo, hi
    while b - a > 1.0:
        m = (a + b) / 2.0
        fm = f(m)
        if fm is None:
            return {"price": None, "bound": "unresolved", "search": [lo, hi]}
        if fm >= 0:
            a = m
        else:
            b = m
    return {"price": math.floor(a), "bound": None, "search": [lo, hi]}


def verdict(inp, r, max_bid, downside):
    t = inp.get("targets", {})
    dscr_floor = t.get("dscr_floor", inp["debt"].get("sizing_tests", {}).get("dscr_min", 1.20))
    cut = t.get("max_price_cut_pct", 0.10)
    proposed = r["price"]
    reasons = []
    if max_bid["price"] is None:
        if max_bid["bound"] == "ceiling":
            mb_ok = True
            reasons.append("target return clears across the whole price search range")
        else:
            return "PASS", ["no price in the search range reaches the target levered IRR"]
    else:
        mb_ok = proposed <= max_bid["price"]
    dscr_ok = r["min_dscr"] >= dscr_floor
    down_ok = downside["levered_em"] is not None and downside["levered_em"] >= 1.0
    if not dscr_ok:
        reasons.append(f"min DSCR {mult(r['min_dscr'])} below floor {mult(dscr_floor)}")
    if not down_ok:
        reasons.append("downside case (exit cap +100 bps) returns less than 1.00x equity")
    if mb_ok and dscr_ok and down_ok:
        return "GO", reasons or ["proposed price at or below max bid; DSCR and downside clear"]
    floor_price = (1 - cut) * proposed
    if max_bid["price"] is not None and max_bid["price"] >= floor_price:
        reasons.append(f"max bid {usd(max_bid['price'])} is within {pct(cut)} of proposed price")
        return "GO-AT-PRICE", reasons
    if max_bid["price"] is not None and max_bid["price"] < floor_price:
        reasons.append(f"max bid {usd(max_bid['price'])} needs more than a {pct(cut)} price cut")
    return "PASS", reasons


# ----------------------------------------------------------------------------- checks (gate 6)


def checks(inp, base):
    out = []

    def add(name, ok, detail):
        out.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})

    add("Reconciliation: all-in minus equity equals loan",
        abs(base["all_in"] - base["equity"] - base["loan"]) < 0.01, f"{usd(base['all_in'])} - {usd(base['equity'])} = {usd(base['loan'])}")
    add("Reconciliation: exit value equals exit NOI / exit cap",
        abs(base["gross_sale"] - base["exit_noi"] / base["exit_cap"]) < 0.01,
        f"{usd(base['exit_noi'])} / {pct(base['exit_cap'])} = {usd(base['gross_sale'])}")
    seq = [run(inp, {"exit_cap_delta": d})["levered_irr"]["value"] for d in (0.0, 0.005, 0.01)]
    ok = all(x is not None for x in seq) and seq[0] > seq[1] > seq[2]
    add("Monotonicity: higher exit cap lowers levered IRR", ok, " > ".join(pct(x) for x in seq))
    p = base["price"]
    seq = [run(inp, {"price": p * k})["levered_irr"]["value"] for k in (0.95, 1.0, 1.05)]
    ok = all(x is not None for x in seq) and seq[0] > seq[1] > seq[2]
    add("Monotonicity: higher price lowers levered IRR", ok, " > ".join(pct(x) for x in seq))
    if inp.get("business_plan") and inp["noi"].get("total_income_years"):
        seq = [run(inp, {"premium_capture": c})["levered_irr"]["value"] for c in (1.0, 0.75, 0.5)]
        ok = all(x is not None for x in seq) and seq[0] > seq[1] > seq[2]
        add("Monotonicity: lower renovation premium lowers levered IRR", ok, " > ".join(pct(x) for x in seq))
    if inp["noi"].get("t12_total_income") and inp["noi"].get("total_income_years"):
        seq = [run(inp, {"income_capture": c})["levered_irr"]["value"] for c in (1.0, 0.75, 0.5)]
        ok = all(x is not None for x in seq) and seq[0] > seq[1] > seq[2]
        add("Monotonicity: lower income capture lowers levered IRR", ok, " > ".join(pct(x) for x in seq))
    for label, res, em in (("levered", base["levered_irr"], base["levered_em"]),
                           ("unlevered", base["unlevered_irr"], base["unlevered_em"])):
        if res["value"] is not None and em is not None:
            add(f"Sign agreement ({label}): EM >= 1 iff IRR >= 0", (em >= 1) == (res["value"] >= 0),
                f"EM {mult(em)}, IRR {pct(res['value'])}")
            hold = inp["exit"]["hold_years"]
            if em > 0:
                b1, b2 = em ** (1.0 / hold) - 1, em - 1
                lo_b, hi_b = min(b1, b2), max(b1, b2)
                ok = lo_b - 1e-9 <= res["value"] <= hi_b + 1e-9
                add(f"IRR to EM bracket ({label})", ok,
                    f"{pct(lo_b)} <= {pct(res['value'])} <= {pct(hi_b)} (bracket can fail with large interim cash; check, do not tune)")
        else:
            add(f"Bound honesty ({label})", res["bound"] is not None, f"solver reported bound {res['bound']}")
    return out


# ----------------------------------------------------------------------------- analysis


def analyze(inp):
    base = run(inp)
    wf = waterfall(inp, base)
    gp = gp_economics(inp, base, wf)
    n = inp["noi"]
    price = base["price"]
    units = inp["meta"].get("units")
    sf = inp["meta"].get("rentable_sf")
    hold = inp["exit"]["hold_years"]

    # price and basis
    asking = inp["price"].get("asking")
    pb = {"asking": asking, "proposed": price, "discount_to_ask": (1 - price / asking) if asking else None,
          "all_in": base["all_in"], "price_per_unit": price / units if units else None,
          "price_per_sf": price / sf if sf else None, "all_in_per_unit": base["all_in"] / units if units else None,
          "all_in_per_sf": base["all_in"] / sf if sf else None,
          "all_in_stated": inp["basis"].get("all_in_stated")}

    # going-in caps
    caps = [("T-12 (trailing)", n["t12"], n.get("t12_tag", "sponsor-stated"), n.get("t12_source", ""))]
    for rr in n.get("run_rate", []):
        caps.append((rr["label"], rr["value"], rr.get("tag", "untagged"), rr.get("source", "")))
    if n.get("broker") is not None:
        caps.append(("Broker / OM current", n["broker"], n.get("broker_tag", "sponsor-stated"), n.get("broker_source", "")))
    caps.append(("Year 1 (sponsor pro forma)", base["noi"][0], n.get("years_tag", "sponsor-stated"), n.get("years_source", "")))
    stab_year = n.get("stabilized_year", hold)
    stab_noi = base["noi"][stab_year - 1]
    caps.append((f"Year {stab_year} stabilized", stab_noi, n.get("years_tag", "sponsor-stated"), n.get("years_source", "")))
    cap_rows = [{"basis": c[0], "noi": c[1], "cap_on_price": c[1] / price, "yield_on_all_in": c[1] / base["all_in"],
                 "tag": c[2], "source": c[3]} for c in caps]

    yoc_untrended = base["noi"][0] / base["all_in"]
    yoc_stab = stab_noi / base["all_in"]
    spread = yoc_stab - inp["exit"]["exit_cap"]

    # bridges
    bridges = []
    for br in n.get("bridges", []):
        total = br["start"] + sum(i["amount"] for i in br["items"])
        bridges.append({"from": br["from_label"], "to": br["to_label"], "start": br["start"],
                        "items": br["items"], "end_stated": br["end"], "end_computed": total,
                        "residual": br["end"] - total})

    # debt sizing
    d = inp["debt"]
    tests = d.get("sizing_tests", {})
    k_amort = amort_constant(d["rate"], d["amort_years"])
    sizing = []
    for label, val in (("In-place (T-12) NOI", n["t12"]), ("Year 1 NOI", base["noi"][0])):
        row = {"basis": label, "noi": val}
        row["max_loan_dscr"] = val / tests["dscr_min"] / k_amort if tests.get("dscr_min") else None
        row["max_loan_dscr_io"] = val / tests["dscr_min"] / d["rate"] if tests.get("dscr_min") and d.get("io_years") else None
        row["max_loan_dy"] = val / tests["debt_yield_min"] if tests.get("debt_yield_min") else None
        opts = [x for x in (row["max_loan_dscr"], row["max_loan_dy"]) if x]
        row["binding"] = min(opts) if opts else None
        row["debt_yield_on_actual_loan"] = val / base["loan"]
        sizing.append(row)

    # max bid
    # Fallback hurdle when the input names none: 15% with 20% also shown (tag A until confirmed).
    targets = inp.get("targets", {}).get("levered_irr", [0.15, 0.20])
    max_bids = [{"target": tg, **solve_max_bid(inp, tg)} for tg in targets]
    downside = run(inp, {"exit_cap_delta": 0.01})
    v, reasons = verdict(inp, base, max_bids[0], downside)
    v_ask = None
    if asking:
        r_ask = run(inp, {"price": asking})
        v_ask = verdict(inp, r_ask, max_bids[0], run(inp, {"price": asking, "exit_cap_delta": 0.01}))

    # business plan
    bp = inp.get("business_plan")
    bpo = None
    if bp:
        prem_m = bp["renovated_rent_monthly_total"] - bp["in_place_rent_monthly_total"]
        prem_y = prem_m * 12
        bpo = {"capex_total": bp["capex_total"], "capex_per_unit": bp["capex_total"] / units if units else None,
               "capex_interior": bp.get("capex_interior"), "units_renovated": bp.get("units_renovated"),
               "premium_per_unit_month": prem_m / bp["units_renovated"] if bp.get("units_renovated") else None,
               "annual_premium": prem_y, "roc_total_capex": prem_y / bp["capex_total"],
               "roc_interior_capex": prem_y / bp["capex_interior"] if bp.get("capex_interior") else None,
               "tag": bp.get("tag", "untagged"), "source": bp.get("source", "")}

    # sensitivities
    s = inp.get("sensitivities", {})
    ec = s.get("exit_cap_bps", [0, 50, 100])
    cap_list = s.get("income_uplift_capture", [1.0, 0.75, 0.5])
    ox = s.get("opex_shock", [0.0, 0.05, 0.10])
    dl = s.get("delay_years", [0, 1])
    pp = s.get("price_pct", [-0.10, -0.05, 0.0, 0.05])
    has_inc = bool(n.get("t12_total_income")) and bool(n.get("total_income_years"))

    def cell(scn):
        rr = run(inp, scn)
        mb = solve_max_bid(inp, targets[0], scn)
        vv, _ = verdict(inp, rr, mb, run(inp, {**scn, "exit_cap_delta": scn.get("exit_cap_delta", 0) + 0.01}))
        return {"irr": rr["levered_irr"], "em": rr["levered_em"], "min_dscr": rr["min_dscr"],
                "max_bid": mb, "verdict": vv}

    grid_a = None
    if has_inc:
        axis = "premium_capture" if bp else "income_capture"
        cols = s.get("rent_premium_capture", [1.0, 0.75, 0.5]) if bp else cap_list
        grid_a = {"axis": axis, "rows": ec, "cols": cols,
                  "cells": [[cell({"exit_cap_delta": e / 10000.0, axis: c}) for c in cols] for e in ec]}
    grid_b = None
    if has_inc:
        grid_b = {"rows": ox, "cols": dl,
                  "cells": [[cell({"opex_shock": o, "delay_years": de}) for de in dl] for o in ox]}
    price_rows = []
    for k in pp:
        rr = run(inp, {"price": price * (1 + k)})
        price_rows.append({"pct": k, "price": rr["price"], "irr": rr["levered_irr"], "em": rr["levered_em"],
                           "unlev": rr["unlevered_irr"], "dscr_y1": rr["dscr"][0]})

    # verdict reachability (gate 4)
    reach = set()
    for g in (grid_a, grid_b):
        if g:
            for row in g["cells"]:
                for c in row:
                    reach.add(c["verdict"])
    reach.add(v)
    if max_bids[0]["price"]:
        mbp = max_bids[0]["price"]
        r_mb = run(inp, {"price": mbp})
        reach.add(verdict(inp, r_mb, max_bids[0], run(inp, {"price": mbp, "exit_cap_delta": 0.01}))[0])

    # sponsor reconciliation (gate 7)
    recon = []
    st = inp.get("sponsor_stated", {})
    mapping = {"unlevered_irr": base["unlevered_irr"]["value"], "levered_irr_total_equity": base["levered_irr"]["value"],
               "year1_dscr": base["dscr"][0], "exit_value": base["gross_sale"]}
    if wf and wf["type"] == "preferred_plus_common":
        mapping["pref_irr"] = wf["classes"]["Preferred equity"]["irr"]["value"]
        mapping["common_irr"] = wf["classes"]["Common equity (before promote share)"]["irr"]["value"]
    for key, sv in st.items():
        if key not in mapping or not isinstance(sv, dict):
            continue
        mv = mapping[key]
        diff = (mv - sv["value"]) if mv is not None else None
        recon.append({"metric": key, "sponsor": sv["value"], "model": mv, "diff": diff, "source": sv.get("source", ""),
                      "kind": sv.get("kind", "pct")})

    return {"version": VERSION, "base": base, "waterfall": wf, "gp": gp, "price_basis": pb, "caps": cap_rows,
            "yoc_untrended": yoc_untrended, "yoc_stabilized": yoc_stab, "stab_year": stab_year, "spread": spread,
            "bridges": bridges, "sizing": sizing, "max_bids": max_bids, "downside": downside, "verdict": v,
            "verdict_reasons": reasons, "verdict_at_asking": v_ask, "business_plan": bpo, "grid_a": grid_a,
            "grid_b": grid_b, "price_rows": price_rows, "reachable_verdicts": sorted(reach),
            "sponsor_recon": recon, "checks": checks(inp, base)}


# ----------------------------------------------------------------------------- markdown


def table(headers, rows):
    assert len(headers) <= 7, "tables are capped at 7 columns for claude.ai rendering"
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def to_markdown(inp, a):
    b = a["base"]
    m = inp["meta"]
    hold = inp["exit"]["hold_years"]
    L = []
    L.append(f"### Calculator output: {m.get('property', 'Deal')} (gp_underwrite.py v{VERSION})")
    L.append("All figures USD unless marked. Tags: S = sponsor-stated, R = rebased by you, D = derived, A = assumption to confirm.")
    mb0 = a["max_bids"][0]
    L.append("")
    L.append("**Five key numbers**")
    L.append(table(["Metric", "Value", "Tag"], [
        ["Proposed price", usd(a["price_basis"]["proposed"]), "S"],
        [f"Max bid at {pct(mb0['target'])} levered IRR", usd(mb0["price"]) if mb0["price"] else f"bound: {mb0['bound']}", "D, target A"],
        ["Levered IRR on total equity, pre-promote", irr_text(b["levered_irr"]), "D"],
        ["Year 1 DSCR", mult(b["dscr"][0]), "D"],
        ["Stabilized yield on cost less exit cap", bps(a["spread"]), "D"],
    ]))
    L.append(f"\nMechanical screen verdict at proposed price: **{a['verdict']}** ({'; '.join(a['verdict_reasons'])}).")
    if a["verdict_at_asking"]:
        L.append(f"At asking price: **{a['verdict_at_asking'][0]}**.")
    L.append(f"Verdicts reached across the sensitivity grids: {', '.join(a['reachable_verdicts'])}.")

    pb = a["price_basis"]
    L.append("\n**Price and basis**")
    rows = [["Asking price", usd(pb["asking"]), usd(pb["asking"] / m["units"]) if pb["asking"] and m.get("units") else "n/a", "S"],
            ["Proposed price", usd(pb["proposed"]), usd(pb["price_per_unit"]), "S"],
            ["Discount to ask", pct(pb["discount_to_ask"]), "", "D"],
            ["All-in basis", usd(pb["all_in"]), usd(pb["all_in_per_unit"]), "D"]]
    if pb["all_in_stated"]:
        rows.append(["All-in, sponsor-stated", usd(pb["all_in_stated"]), "", "S"])
    L.append(table(["Item", "USD", "USD per unit", "Tag"], rows))
    if pb["price_per_sf"]:
        L.append(f"Price per SF {usd(pb['price_per_sf'])}; all-in per SF {usd(pb['all_in_per_sf'])} on {usd(m['rentable_sf'])} rentable SF.")
    L.append("\nAll-in build:")
    L.append(table(["Line", "USD", "GP fee", "Tag"],
                   [["Purchase price", usd(b["price"]), "no", "S"]] +
                   [[l["label"], usd(l["amount"]), "yes" if l["gp_fee"] else "no", l["tag"]] for l in b["basis_lines"]] +
                   [["**All-in basis**", f"**{usd(b['all_in'])}**", "", "D"]]))

    L.append("\n**NOI bases and going-in yields**")
    L.append(table(["NOI basis", "NOI", "Cap on price", "Yield on all-in", "Tag"],
                   [[c["basis"], usd(c["noi"]), pct(c["cap_on_price"]), pct(c["yield_on_all_in"]), c["tag"]] for c in a["caps"]]))
    L.append(f"Untrended yield on cost (Year 1 NOI / all-in) {pct(a['yoc_untrended'])}; stabilized yield on cost "
             f"(Year {a['stab_year']} NOI / all-in) {pct(a['yoc_stabilized'])}; exit cap {pct(inp['exit']['exit_cap'])}; "
             f"development spread {bps(a['spread'])}.")
    for br in a["bridges"]:
        L.append(f"\n**NOI bridge: {br['from']} to {br['to']}**")
        rows = [[br["from"], usd(br["start"]), "", ""]]
        rows += [[i["label"], usd(i["amount"]), i.get("tag", "untagged"), i.get("source", "")] for i in br["items"]]
        rows.append([br["to"] + " (computed)", usd(br["end_computed"]), "D", ""])
        rows.append([br["to"] + " (stated)", usd(br["end_stated"]), "S", f"residual {usd(br['residual'])}"])
        L.append(table(["Step", "USD", "Tag", "Source or note"], rows))

    L.append("\n**Debt sizing**")
    d = inp["debt"]
    t = d.get("sizing_tests", {})
    L.append(f"Loan {usd(b['loan'])} ({pct(b['loan'] / b['all_in'])} of all-in) at {pct(d['rate'])}, "
             f"{d.get('io_years', 0)} years IO then {d['amort_years']}-year amortization. Sizing tests: DSCR "
             f"{mult(t.get('dscr_min'))}, debt yield {pct(t.get('debt_yield_min'))} (tag {t.get('tag', 'A')}).")
    L.append(table(["NOI basis", "NOI", "Max loan, DSCR amortizing", "Max loan, DSCR IO", "Max loan, debt yield", "Binding (amortizing)", "Debt yield on loan"],
                   [[s["basis"], usd(s["noi"]), usd(s["max_loan_dscr"]), usd(s["max_loan_dscr_io"]), usd(s["max_loan_dy"]),
                     usd(s["binding"]), pct(s["debt_yield_on_actual_loan"])] for s in a["sizing"]]))

    L.append("\n**Annual cash flow (project level, before promote)**")
    rows = []
    for y in range(hold):
        rows.append([f"Year {y + 1}", usd(b["noi"][y]), usd(b["below_noi_total"][y]), usd(b["schedule"][y]["debt_service"]),
                     usd(b["levered_ops"][y]), mult(b["dscr"][y]), pct(b["levered_ops"][y] / b["equity"])])
    L.append(table(["Year", "NOI", "Below-NOI items", "Debt service", "Levered cash flow", "DSCR", "Cash-on-cash"], rows))
    L.append(f"Exit: Year {hold} NOI {usd(b['exit_noi'])} / exit cap {pct(b['exit_cap'])} = gross value {usd(b['gross_sale'])}; "
             f"less sale costs {usd(b['sale_cost'])} and exit fee {usd(b['exit_fee'])} = {usd(b['net_sale_unlevered'])}; "
             f"less loan payoff {usd(b['loan_payoff'])} = {usd(b['net_sale_levered'])} to equity.")

    L.append("\n**Project returns (total equity, pre-promote)**")
    L.append(table(["Metric", "Unlevered", "Levered", "Tag"], [
        ["Capital at risk", usd(b["all_in"]), usd(b["equity"]), "D"],
        ["IRR", irr_text(b["unlevered_irr"]), irr_text(b["levered_irr"]), "D"],
        ["Equity multiple", mult(b["unlevered_em"]), mult(b["levered_em"]), "D"],
        ["Average cash-on-cash", pct(sum(b["unlevered_ops"]) / hold / b["all_in"]), pct(b["avg_cash_on_cash"]), "D"],
        ["Min DSCR over hold", "", mult(b["min_dscr"]), "D"],
    ]))

    L.append("\n**Max bid solve (price at which levered IRR on total equity hits target)**")
    rows = []
    for mb in a["max_bids"]:
        rows.append([pct(mb["target"]), usd(mb["price"]) if mb["price"] else f"not bracketed ({mb['bound']})",
                     usd(mb["price"] / m["units"]) if mb["price"] and m.get("units") else "n/a",
                     pct(mb["price"] / pb["proposed"] - 1) if mb["price"] else "n/a", "D, target A"])
    L.append(table(["Target levered IRR", "Max bid", "Per unit", "Vs proposed", "Tag"], rows))
    L.append("Method: all-in, loan and equity rescale with price; NOI path held constant; bisection to USD 1.")

    gp = a["gp"]
    L.append("\n**GP economics (secondary to project returns)**")
    rows = [[l[0], usd(l[1]), l[2], l[3]] for l in gp["fee_lines"]]
    rows.append(["Promote (GP share of residual)", usd(gp["promote"]), f"year {hold}", "D"])
    rows.append(["**Total fees plus promote**", f"**{usd(gp['gp_total_take'])}**", "", "D"])
    L.append(table(["GP line", "USD", "Timing", "Tag"], rows))
    if gp["coinvest"]:
        c = gp["coinvest"]
        L.append(f"GP co-invest: {usd(c['contributed'])} in, {usd(c['distributions'])} out, IRR {irr_text(c['irr'])}, EM {mult(c['em'])}.")
    else:
        L.append("GP co-invest share of common not supplied: co-invest return not computed (killer question).")
    wf = a["waterfall"]
    if wf:
        L.append("\n**LP and class net returns (after waterfall)**")
        L.append(table(["Class", "Contributed", "IRR", "Equity multiple"],
                       [[k, usd(v["contributed"]), irr_text(v["irr"]), mult(v["em"])] for k, v in wf["classes"].items()]))
        L.append(table(["Sale waterfall tier", "USD"], [[tname, usd(tv)] for tname, tv in wf["tiers"]]))
        L.append(f"Waterfall tie-out residual {usd(wf['tie_out'])}.")

    bp = a["business_plan"]
    if bp:
        L.append("\n**Business-plan test**")
        L.append(table(["Metric", "Value", "Tag"], [
            ["Capex total", usd(bp["capex_total"]), bp["tag"]],
            ["Capex per unit", usd(bp["capex_per_unit"]), "D"],
            ["Renovation premium per unit per month", usd(bp["premium_per_unit_month"]), "D"],
            ["Annual premium", usd(bp["annual_premium"]), "D"],
            ["Return on cost, total capex", pct(bp["roc_total_capex"]), "D"],
            ["Return on cost, interior capex", pct(bp["roc_interior_capex"]), "D"],
        ]))

    def gcell(c):
        return f"{irr_text(c['irr'])} / {mult(c['em'])} / {c['verdict']}"

    if a["grid_a"]:
        g = a["grid_a"]
        what = "renovation premium achieved" if g["axis"] == "premium_capture" else "income uplift over T-12 captured"
        L.append(f"\n**Sensitivity A: exit cap x {what} (levered IRR / EM / verdict)**")
        L.append(table(["Exit cap"] + [f"{pct(c)} of {'premium' if g['axis'] == 'premium_capture' else 'uplift'}" for c in g["cols"]],
                       [[f"{pct(inp['exit']['exit_cap'] + e / 10000.0)} (+{e} bps)"] + [gcell(c) for c in row]
                        for e, row in zip(g["rows"], g["cells"])]))
    if a["grid_b"]:
        g = a["grid_b"]
        L.append("\n**Sensitivity B: opex shock x business-plan delay (levered IRR / EM / verdict)**")
        L.append(table(["Opex"] + [f"Delay {d} yr" for d in g["cols"]],
                       [[f"+{pct(o)}"] + [gcell(c) for c in row] for o, row in zip(g["rows"], g["cells"])]))
    L.append("\n**Sensitivity C: purchase price**")
    L.append(table(["Price change", "Price", "Levered IRR", "Levered EM", "Unlevered IRR", "Year 1 DSCR"],
                   [[pct(r["pct"]), usd(r["price"]), irr_text(r["irr"]), mult(r["em"]), irr_text(r["unlev"]), mult(r["dscr_y1"])]
                    for r in a["price_rows"]]))

    if a["sponsor_recon"]:
        L.append("\n**Sponsor reconciliation**")
        rows = []
        for r in a["sponsor_recon"]:
            if r["kind"] == "usd":
                rows.append([r["metric"], usd(r["sponsor"]), usd(r["model"]), usd(r["diff"]), r["source"]])
            elif r["kind"] == "x":
                rows.append([r["metric"], mult(r["sponsor"]), mult(r["model"]), f"{r['diff']:.2f}x" if r["diff"] is not None else "n/a", r["source"]])
            else:
                flag = " (over 100 bps: reconcile)" if r["diff"] is not None and abs(r["diff"]) > 0.01 else ""
                rows.append([r["metric"], pct(r["sponsor"]), pct(r["model"]), bps(r["diff"]) + flag, r["source"]])
        L.append(table(["Metric", "Sponsor", "This model", "Difference", "Sponsor source"], rows))

    L.append("\n**Integrity checks (gate 6)**")
    L.append(table(["Check", "Result", "Detail"], [[c["check"], c["result"], c["detail"]] for c in a["checks"]]))
    return "\n".join(L)


# ----------------------------------------------------------------------------- json


def jsonable(a):
    def conv(o):
        if isinstance(o, dict):
            return {k: conv(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [conv(v) for v in o]
        if isinstance(o, float):
            return round(o, 6)
        return o
    return conv(a)


def main(argv=None):
    ap = argparse.ArgumentParser(description="GP-buyer CRE underwriting calculator")
    ap.add_argument("input", help="path to input JSON")
    ap.add_argument("--json", action="store_true", help="print JSON only")
    ap.add_argument("--both", action="store_true", help="print markdown then JSON")
    args = ap.parse_args(argv)
    with open(args.input) as fh:
        inp = json.load(fh)
    a = analyze(inp)
    if args.json:
        print(json.dumps(jsonable(a), indent=1))
        return 0
    md = to_markdown(inp, a)
    for ch in ("\u2014", "\u2013"):
        if ch in md:
            raise SystemExit("output contains an em or en dash; fix the input labels")
    print(md)
    if args.both:
        print("\n```json\n" + json.dumps(jsonable(a), indent=1) + "\n```")
    fails = [c for c in a["checks"] if c["result"] == "FAIL"]
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
