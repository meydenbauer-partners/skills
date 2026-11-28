# Model integrity gates: the defect catalog

> Each entry is a failure mode that shows up in real underwriting models and apps, the evidence that exposes it, and the assertion that prevents its return. Read this before building or editing any returns engine, and before trusting someone else's.
>
> Numbers in this file are illustrations of the size of each error. They are not from any particular deal.

---

## Why a rival model is not a second opinion

The instinct when you want confidence in an underwriting is to run the deal through a second model and compare. **This is wrong unless you have audited the second model first.**

A rival model of unknown quality is not a second opinion; it is a second guess. Agreement between two models tells you nothing if you have not established that either one can be wrong. Worse: if the second model has a structural defect that flatters deals, agreement becomes *evidence of a problem* that you will read as reassurance.

**The replacement for a second model is an assertion harness against the first one.** `scripts/gp_underwrite.py` runs the core assertions on every run (its "Integrity checks" table) and exits 1 when one fails. If you build or edit a separate engine (a spreadsheet, a web calculator), port the assertion classes in SKILL.md gate 6 to it.

---

## Defect 1: Exit cap derived from entry cap

**What it looks like.** The exit cap computed as a fixed spread inside the entry cap:

```ts
const exitCap = (capRate - 0.5) / 100   // entry cap minus 50 bps
```

**Why it is fatal.** The entry cap moves with NOI. So when you lower NOI to test downside, the entry cap falls, the exit cap falls with it, and the exit value *rises*. The model cannot fail a deal: every downside test is silently neutralized by a compensating valuation gain. In a model built this way the whole sensitivity range can move only two or three IRR points, where a correctly built model on the same deal moves thirty or more between the pro forma and a bear case.

**Why arithmetic cannot catch it.** Every individual calculation is correct. The formulas reconcile. The outputs look reasonable. The defect is in the *dependency graph*, and a numeric spot-check will pass.

**The assertion.** Source-level, not arithmetic:

```js
ok('exitcap is a parameter of levered(), not a derived value',
  /function levered\([^)]*\bexitcap\b[^)]*\)/.test(src));
ok('exitcap is never reassigned inside the engine', !/\bexitcap\s*=[^=]/.test(src));
ok('exit cap is never computed off entry cap',
  !/exitcap[^;]*entrycap|entrycap[^;]*exitcap/i.test(src));
```

**Generalization.** Any assumption that is supposed to be adversarial to the model's conclusion must be an *input*. The moment it becomes a function of another model output, it stops being a test.

---

## Defect 2: Stabilized NOI over today's price, labeled a cap rate

**What it looks like.** A field labeled "cap rate" computed as `stabilizedNOI / purchasePrice`.

**The damage.** On a value-add deal this can print a "cap rate" twice the real one (for example 10.6% where trailing NOI over price is 4.9%), entirely in the seller's favor, on the single number a buyer screens with first.

**Why it survives review.** It is arithmetically valid; it is just not a cap rate. It answers "what would this yield if the business plan had already worked?" and then labels the answer as though it described the asset today.

**The assertion.**

```js
ok('entry cap is trailing NOI over price, not stabilized NOI over price',
  /entrycap:\s*T12_NOI\s*\/\s*price/.test(src));
ok('entry cap invariant across NOI cases (proves it uses the T-12)',
  new Set(cases.map(c => levered(price, c.noi, …).entrycap.toFixed(6))).size === 1);
```

The second assertion is the stronger one: if entry cap is genuinely struck off trailing NOI, it **cannot move** when you swap the stabilized NOI case. That invariance is a fingerprint.

---

## Defect 3: Power-of-ratio "IRR", struck off price

**What it looks like.** `Math.pow(totalReturn, 1/years) - 1`, using price rather than equity as the denominator.

**Two errors stacked.**
1. `EM^(1/hold) - 1` is the IRR *only* if every dollar of value arrives at exit. Any interim distribution pulls the true IRR above it. It is a **bound**, not a result.
2. Striking returns off price rather than equity throws away leverage, the entire point of the capital stack.

**How to detect it from the outside.** Compute the bracket and check the reported figure sits inside it. A tool that reports an 11.8% IRR on a 1.79x multiple over 5 years is below that multiple's own exit-only floor of 12.35%: proof of a defect without reading the code.

**The bracket, correctly oriented.** With one outflow at t0 and non-negative distributions:

- `atExit  = EM^(1/hold) - 1` (all value at exit)
- `atYear1 = EM - 1` (all value in year 1)
- For **EM ≥ 1**: `atExit` is the floor, `atYear1` the ceiling.
- For **EM < 1**: **the ordering flips.** `atExit` becomes the ceiling.
- With a **mid-hold capital call** (min DSCR < 1.00x, a second outflow) the lower bound does not apply at all. Only the ceiling survives.

```js
const atExit = Math.pow(em, 1/hold) - 1, atYear1 = em - 1;
const call = minDSCR < 1.0;
const lo = call ? -0.999 : Math.min(atExit, atYear1);
const hi = Math.max(atExit, atYear1);
ok(`IRR brackets EM${call ? ' (capital-call case, upper bound only)' : ''}`,
   irr >= lo - 1e-6 && irr <= hi + 1e-6);
```

**Report the capital call, do not excuse it.** When the bracket is relaxed because of a capital call, that fact is printed. A widened tolerance with no stated reason is how a harness quietly stops testing.

**The correct construction.** IRR is solved from a dated cash-flow vector whose first element is negative equity:

```js
ok('IRR is solved from a dated cash-flow vector, not a power-of-ratio shortcut',
  /irr:\s*irr\(\s*\[\s*-\s*equity\s*\]/.test(src));
```

---

## Defect 4: Hardcoded OpEx default

**What it looks like.** `const expenseRatio = inputs.expenseRatio ?? 0.35`.

**Why it is the most dangerous defect in the list.** It is invisible. The user does not see a default applied; they see a complete-looking analysis. And a low OpEx ratio flatters **four** headline metrics at once (NOI, cap rate, DSCR and IRR), so nothing looks anomalous. Older Class C buildings often run well above 45% of EGI; a silent 35% default is a double-digit haircut on costs.

**The rule.** A missing input stays missing. It surfaces in the killer questions, tagged `[SPONSOR-DATA]`. It is never filled with a plausible number, including a "typical" ratio the user suggests in passing. If the user wants a placeholder to see a rough screen, it is a labeled assumption (tag A), shown as a sensitivity, and the output says "preliminary screen" in its first line.

**Corollary: opacity is itself the finding.** If a sponsor discloses stabilized OpEx only as a percentage of revenue with no line-item build, do not reconstruct the build. Score down for opacity and ask for the lines.

---

## Defect 5: Unreachable verdict

**What it looks like.** A "Pass" branch that no input combination can reach, sitting beside an auto-escalate on `irr > 15`. The tool can promote a deal. It cannot reject one.

**The rule.** Before shipping any model, **find the input set that makes it say no, and record it.** If you cannot construct one, the model is decoration. `gp_underwrite.py` prints "Verdicts reached across the sensitivity grids" on every run; if that line shows only GO, suspect the model before you believe the deal.

**The assertion.**

```js
ok('bear case is allowed to fail', bear.irr < 0);
ok('downside actually bites, IRR spread',
   (best.irr - worst.irr) > 0.15, `spread ${pct(best.irr - worst.irr)}`);
```

---

## Defect 6: Silent solver saturation

**What it looks like.** An `irr()` bisecting between -0.95 and +3.0 and returning the interval midpoint as a bare number.

**Why it matters.** A result sitting on a rail is not a solved IRR, it is the search boundary, reported as though it were an answer. Same failure mode as a price solver returning its search bound as a bid. The bare-number return type makes it undetectable downstream.

**Discovered by probing, not by reading.** Sweep the engine across the operating band. A high enough price returns exactly the rail (for example -95.00%) instead of saying "below the floor".

**Two assertions.**

```js
/* 1. no reported figure rides a rail across the band */
ok('no reported IRR is riding the bisection rail', railed === null);

/* 2. a solver that hits its boundary must SAY so */
ok('unreachable target returns bound:"floor"',
   solvePrice(0.60, …).bound === 'floor');
ok('reachable target returns a priced crossing, not a bound',
   solvePrice(-0.50, …).bound === null);
```

`bound: 'floor' | 'ceiling' | null` is the correct return shape for any solver in this system: the caller must be able to distinguish "the answer is 18.62M" from "no price in the searchable range achieves this." `gp_underwrite.py` follows it, including for a cash-flow vector with no sign change (all negative reports `floor`).

**Probe the boundary, do not guess it.** When asserting that a target is unreachable, derive the target from the engine (`levered(ceilingPrice, …).irr - 0.01`) rather than picking a number that looks extreme.

---

## Defect 7: A value estimate shown as a bid range

**What it looks like.** A quick "value" for an off-market lead or a pre-call screen: historic NOI (an old lender figure, a broker's T-12) divided by a cap rate, with historic taxes and insurance, no capex and no debt cost. The result is then printed as a "bid range" next to the calculator's max bid. Where taxes and insurance have risen sharply since the historic NOI, and the asset needs heavy capex, that value can sit at twice the real max bid.

**Why it is dangerous.** Both numbers look like prices, so a reader takes the higher one as the opening position. The value skips everything that makes a bid: today's taxes and insurance, the capex to get the units rentable, lease-up time, and the cost of the debt that funds it.

**The gate.**

1. Any figure built on historic NOI with historic taxes and insurance, no capex and no debt cost is labeled **"value estimate"**, never "bid", "bid range", "offer" or "max bid".
2. It is never shown as a bid range in any output (memo, chat summary, KPI tile, lead card).
3. Before it appears anywhere, reconcile it to the decision case: show the value estimate, the decision-case max bid, and the bridge between them (tax rebase, insurance rebase, capex, lease-up, debt cost). If the bridge is not built, the value estimate stays out of the output.
4. A bid comes only from `scripts/gp_underwrite.py` (max bid at the target IRR) on the decision case, or from the hand method in `underwriting-math.md` with the same inputs.

**Tax protest path.** Do not hold assessed value flat when the purchase price implies a much lower value. Where the jurisdiction does not reassess on sale, Year 1 taxes start from the assessor's current value, and a protest to purchase price plus capex is modeled from the next tax year. Label the protest an assumption (tag A), state the assumed value and year, show the tax line with and without it, and list "protest outcome" in the killer questions. Never assume the protest in Year 1 unless one is already filed.

**The assertion.** For any output that carries both a value and a bid: the value's label contains "value estimate"; the bid equals a `max_bids` price from the decision-case calculator output; and a reconciliation table sits between them.

---

## Building your own engine: extract, do not port

If you build a separate engine (for example a web calculator), test the shipped artifact, not a copy. Slice the assumptions block and the pure-math region out of the shipped file at run time and evaluate both:

```js
const a0 = html.indexOf('/* @assumptions-begin');
const a1 = html.indexOf('/* @assumptions-end');
const start = html.indexOf('function irr(cf){');
const end   = html.indexOf('var sIrr', start);
if (a0 === -1 || a1 === -1 || a1 < a0 || start === -1 || end === -1 || end < start) {
  throw new Error('engine extraction failed, shipped file no longer matches expected shape');
}
const api = new Function(
  `${html.slice(a0, a1)}\n${html.slice(start, end)}\nreturn {irr, levered, solvePrice, A};`
)();
```

Three properties follow:

1. **No drift by construction.** Edit the model, and the harness tests the edit. A ported copy tests a snapshot of what the model used to be, which is worse than no test, because it passes while the shipped model is broken.
2. **Extraction failure is FATAL, never a skip.** A harness that silently degrades to "0 assertions run, all passed" is the single most dangerous state a test suite can occupy.
3. **Sentinel-delimited extraction beats regex scraping.** The harness evaluates *the same constants object the page evaluates*, so it cannot test a value the deliverable does not use.

### The assumptions block: make the split mechanical

**The engine READS assumptions; it does not CONTAIN them.** Assert it at the source level so a pasted-in number is a build failure rather than a code-review miss.

```js
/* @assumptions-begin */
var A = {
  units: 120, t12Noi: 900000, ask: 18e6,
  debt:   { ltc:0.60, rate:0.0650, ioYrs:3, amortMonths:360 },
  hold:   { years:5, growth:0.025, ramp:[0.35, 0.85, 1.00, 1.00, 1.00] },
  equity: { pref:0.08, promote:0.20 },
  exit:   { cos:0.02, dispo:0.010 },
  solver: { floor:6e6, ceiling:40e6, iters:120 },
  review: { dscrFloor:1.20, minSpreadOverExit:0.0100 },
};
/* @assumptions-end */
```

(Illustrative values only.) The assertions that give it teeth:

- **No financial literal inside the math.** Scan the comment-stripped engine: anything with a decimal point, an exponent, or 3 or more digits is a financial value and belongs in `A`. Bare small integers stay legal; unit conversions and indices are not assumptions (12 months per year, cash-flow subscripts).
  ```js
  const strays = [...stripComments(mathSrc)
    .matchAll(/(?<![\w.$])(?:\d+\.\d+|\.\d+|\d+e[-+]?\d+|\d{3,})/gi)].map((m) => m[0]);
  ```
- **The block itself must be declarative**: zero parentheses after comment-stripping. An assumptions block that computes is the same defect as a template that computes.
- **Every slider default is asserted against its markup `value=` attribute.**
- **Presentation copy that names a figure is derived from `A`.** A label that restates a constant is a second place for it to drift.

---

## Presentation-layer gates (when the underwriting becomes a deliverable)

### Contrast, computed from rendered pixels

Not from source hex. Resolve the effective background, composite the foreground over it, then apply relative luminance. Thresholds: **4.5:1** body, **3:1** large text (24px or more, or 18.66px bold). Screenshots do not catch invisible text, because the text is technically present.

### Placeholder tokens vs. attributable "TBD"

Hard failures, always: `TODO` `FIXME` `XXX` `{{` `undefined` `NaN` `[insert` `Lorem ipsum`.

Bare **`TBD` is reported, not failed.** A broker's own guidance can literally read "price TBD by market." A check that fails on `TBD` pressures the next run to scrub a quoted source, which is falsifying a source to satisfy a linter. Surface it with surrounding context for a human to review.

### The engine/presentation seam

- The document layer **reads** frozen results and **may not compute.** If an offering memorandum needs a number the engine did not emit, the engine emits it. Two places computing the same figure is two places to disagree. `scripts/to_om_export.py` writes that frozen file (`om-export-contract.md`).
- The engine **never** emits presentation markup.
