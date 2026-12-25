# Mini Analysis of Competing Hypotheses (ACH) Matrix

Use this 10-minute forensic protocol whenever an agent reports a **surprising evaluation jump**, a **metric looks too good to be true** (*Twyman's Law*, Kohavi et al. 2020), or an agent's confident narrative conflicts with raw logs.

> **Sources:** Richards J. Heuer, Jr. (1999), *Psychology of Intelligence Analysis*, Chapter 8 (*Analysis of Competing Hypotheses*, CIA Center for the Study of Intelligence); Paul Slovic (1973) horse-racing study cited in Heuer, Chapter 5 (eight handicappers: more variables raised confidence while average accuracy stayed flat); Ron Kohavi, Diane Tang & Ya Xu (2020), Ch. 3 (Twyman's Law) & Ch. 21 (SRM).

---

## Core Principle

Humans intuitively hunt for evidence that *confirms* their favorite hypothesis—and fluent agent summaries supply unlimited apparent confirmation. **ACH reverses the process:**

1. Write down **3–4 mutually exclusive competing hypotheses** before interpreting the numbers (the count and the mutual-exclusivity rule are our choice; Heuer names no correct number).
2. List every piece of evidence along with its **source and independence** (mark agent self-reports explicitly as low-independence).
3. Score each cell for **consistency** (`+`), **refutation / inconsistency** (`-`), or **not applicable / uninformative** (`0`).
4. **Start from refutations (`-`), NOT confirmations (`+`).** Counting them gives only a rough ranking. Then weigh them: one strong, independent refutation outweighs several weak ones. Heuer: "The matrix should not dictate the conclusion to you."
5. **Sensitivity check:** Drop rows that rely on a single unverified source or the agent's own narrative. Does the winning hypothesis still hold?

---

## Copy-Ready Template

```markdown
## ACH Case: [Short Title / Metric Surprise] · Date: YYYY-MM-DD

**Trigger (Twyman's Law check):** [e.g., "Candidate agent jumps +6.5 pp on internal eval in a single prompt edit"]

### Competing Hypotheses
- **H1 (Real Effect):** The change genuinely improved task performance under valid measurement.
- **H2 (Measurement / SRM / Pipeline Bug):** Sample Ratio Mismatch, silent timeouts, caching bug, or broken scoring script caused the apparent jump.
- **H3 (Data Leakage / Goodhart / Gaming):** The agent exploited benchmark leakage, weakened assertions, or overfit the proxy metric (Manheim & Garrabrant 2018).
- **H4 (Confounder / Regime Shift):** A confounding factor (different task slice, model snapshot, temperature, or external API change) drove the difference.

### Evidence Matrix (`+` consistent · `-` refutes · `0` uninformative)

| # | Evidence Item | Source & Independence | H1: Real Effect | H2: Measurement / SRM Bug | H3: Leakage / Goodhart | H4: Confounder |
|---|---|---|---|---|---|---|
| E1 | SRM chi-square & task completion counts per arm | Independent deterministic script (High) | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` |
| E2 | Mini-canary & mutation self-check status | Independent CI harness (High) | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` |
| E3 | Paired diff & SE on held-out / perturbed tasks | Independent raw output re-score (High) | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` |
| E4 | Raw diff inspection (did agent touch tests/evals?) | Direct git diff / file checksum (High) | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` |
| E5 | Blind human / cross-model spot check on 3–5 cases | External model family or human (Medium-High) | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` |
| E6 | Agent's own explanation / summary report | Self-report (Low — exclude in sensitivity check) | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` | `+ / - / 0` |
| | **Total Hard Refutations (`-`)** | | **...** | **...** | **...** | **...** |
| | **Refutations excluding Low-Independence rows** | | **...** | **...** | **...** | **...** |

### Diagnosticity & Decision
- **Most diagnostic evidence item(s)** *(rows that separate hypotheses instead of matching all of them)*: [E#...]
- **Sensitivity check:** If we remove E6 (agent narrative) and any single noisy metric, which hypothesis survives with the weakest evidence against it? [...]
- **Decision:** [Accept / Reject / Run targeted disconfirming test: ...]
- **Layer-1 hardening follow-up:** [If H2/H3/H4 won, what deterministic check or canary will catch this automatically next time?]
```

---

## Anti-Pattern Warning

If every row in your matrix is `+` for every hypothesis, you have collected **non-diagnostic evidence**. Stop reading more agent transcripts and design **one** experiment or raw-data check that can strictly refute (`-`) at least two hypotheses.
