# Brier Calibration Log (Binary Forecast Tracker)

Track whether your oversight judgment is actually calibrated—not just whether you *feel* confident. In Slovic's 1973 experiment, more information raised confidence while average accuracy stayed flat (Heuer 1999, Ch. 5); we suspect fluent agent explanations do the same. Self-assessment can be far off: in a METR trial, developers estimated a 20% time saving but took 19% longer (Becker et al. 2025; early-2025 tools, a result METR now calls out of date).

> **Sources:** Tilmann Gneiting & Adrian E. Raftery (2007), *Strictly Proper Scoring Rules, Prediction, and Estimation*, JASA 102(477), pp. 359–378 (`doi:10.1198/016214506000001437`); Layer 3 Anti-Anchoring & Track-Record discipline.

---

## Scoring Formula & Reference Points

For each binary prediction with forecast probability $f \in [0, 1]$ and realized outcome $o \in \{0, 1\}$:

$$\text{Brier}(f, o) = (f - o)^2$$

Across $N$ resolved forecasts, the **Mean Brier Score** is:

$$\overline{BS} = \frac{1}{N} \sum_{i=1}^{N} (f_i - o_i)^2$$

- **`0.000`** = perfect foresight (lower is better).
- **`0.250`** = uninformative constant `0.50` coin-flip baseline.
- **Base-rate benchmark** = $\bar{o}(1 - \bar{o})$, where $\bar{o}$ is the empirical frequency of `o = 1`. If your mean Brier score is worse than $\bar{o}(1 - \bar{o})$, your forecasts are adding noise relative to predicting the base rate.
- You can compute scores directly with `brier_score()` and `mean_brier_score()` in [`examples/ci_triad_example.py`](../examples/ci_triad_example.py).

---

## Operating Rules

1. **Blind before execution:** Write `f` *before* running the agent or inspecting the evaluation output.
2. **Binary, verifiable, time-bounded:** Every row must resolve cleanly to `0` or `1` by an explicit date—no fuzzy post-hoc reinterpretation.
3. **Append-only forecasts:** Never edit `f` after seeing the outcome.
4. **Target sample size:** Accumulate **25–50 resolved project bets** before drawing strong conclusions about your calibration curve.

---

## Copy-Ready Prediction Log

```markdown
## Brier Forecast Log — [Year / Project]

| Date | Binary Event (objectively verifiable + resolution deadline) | Forecast `f` | Outcome `o` (0/1) | Brier `(f - o)^2` | Takeaway / Model Update |
|---|---|---:|---:|---:|---|
| YYYY-MM-DD | Candidate prompt beats baseline by > 2pp on held-out eval with SRM pass by YYYY-MM-DD | 0.70 | 1 | 0.0900 | Paired SE was smaller than expected; canary caught an earlier timeout bug. |
| YYYY-MM-DD | ... | 0.__ | _ | _.____ | ... |
```

---

## Monthly Calibration Check

Group your resolved predictions into probability bins once a month. If your mean forecast consistently exceeds the empirical frequency in the `0.60–0.80` or `0.80–1.00` bins, you are **overconfident** (classic Automation Bias / fluent-narrative anchoring).

```markdown
## Calibration Summary — YYYY-MM (N = __ resolved bets)

- **Overall Mean Brier Score:** `____`
- **Empirical Base Rate `p_bar`:** `____` · **Base-Rate Brier `p_bar * (1 - p_bar)`:** `____`
- **Skill vs. Base Rate (`1 - BS / BS_base`):** `____` *(> 0 beats base rate)*

| Forecast Bin | Count `n` | Mean Forecast | Empirical Frequency (`mean o`) | Calibration Gap (`Forecast - Freq`) | Diagnosis |
|---|---:|---:|---:|---:|---|
| `0.00 – 0.20` | 0 | — | — | — | |
| `0.20 – 0.40` | 0 | — | — | — | |
| `0.40 – 0.60` | 0 | — | — | — | |
| `0.60 – 0.80` | 0 | — | — | — | |
| `0.80 – 1.00` | 0 | — | — | — | |
```
