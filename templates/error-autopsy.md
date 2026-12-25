# Error Autopsy Log (Open & Axial Coding → Layer-1 Hardening)

**Start by annotating traces yourself:** at least 30 before you look at an agent's suggestions, then 100+ fresh traces per review cycle (typically 2–4 weeks) and 10–20 a week in between (Husain & Shankar). Reported failures alone miss the silent ones (our inference). On top of that, run a **weekly autopsy** on 3–5 real failures or surprises (our own minimum), and feed the top recurring failure mode directly back into deterministic **Layer-1 guardrails** (property tests, metamorphic checks, mutants, canaries, or sandbox policies).

> **Sources:** Shreya Shankar et al. (2024), *Who Validates the Validators?* (ACM UIST '24, `arXiv:2404.12272`, **Criteria Drift**); Hamel Husain & Shreya Shankar, *AI Evals: Everything You Need to Know* (`https://hamel.dev/blog/posts/evals-faq/`, **Open & Axial Coding**); Hamel Husain (2024), *Your AI Product Needs Evals* (`https://hamel.dev/blog/posts/evals/`).

---

## Workflow (Weekly 90-Min Slot + Monthly 30-Min Rollup)

1. **Open Coding (Weekly):** Inspect raw artifacts (diff, stacktrace, raw input/output)—not just the agent summary. Record the **first upstream failure** (root cause), not the downstream symptom. Write plain, unfiltered descriptions first; do not force a premature taxonomy.
2. **Axial Coding (Monthly):** Cluster your open-coded entries into **4–6 concrete failure classes** (typical starting buckets: `Spec/Framing`, `SRM/Pipeline`, `Security/Capability`, `Goodhart/Gaming`, `Criteria-Drift`, `Oracle-Gap`). Count frequencies.
3. **Layer-1 Hardening (Immediate):** Every week, convert at least the **#1 failure mode** into an automated deterministic test, canary, or sandbox policy so it cannot recur silently.

> **Recurring-Failure Alarm:** If the **same failure class occurs 3 times in one month** without a new automated Layer-1 check, pause feature work and harden the harness first.

---

## Copy-Ready Weekly Open-Coding Log

```markdown
## Error Autopsy Log — [Repo / System Name]

| Date | Project / Run | First Upstream Failure (Open Coding) | Axial Class | Hardened in Layer 1 (Test / Canary / Policy)? | Commit / PR |
|---|---|---|---|---|---|
| YYYY-MM-DD | `eval-runner` | Candidate arm timed out on 7 hard tasks; aggregator dropped NaNs silently instead of failing SRM. | `SRM/Pipeline` | Added `srm_chi_square_check` + timeout-dropout canary in `tests/test_ci_triad.py`. | `abc1234` |
| YYYY-MM-DD | ... | ... | `Spec/Framing` / `SRM/Pipeline` / `Security/Capability` / `Goodhart/Gaming` / `Criteria-Drift` / `Oracle-Gap` | [New property test / metamorphic relation / canary / sandbox rule] | [link] |
```

---

## Monthly Axial Coding Rollup

```markdown
## Monthly Rollup — YYYY-MM

| Axial Failure Class | Count | Share (%) | Hardened in Layer 1? (Yes / Partial / Open) | Top Layer-1 Action for Next Month |
|---|---:|---:|---|---|
| `Spec/Framing` | 0 | 0% | | |
| `SRM/Pipeline` | 0 | 0% | | |
| `Security/Capability` | 0 | 0% | | |
| `Goodhart/Gaming` | 0 | 0% | | |
| `Criteria-Drift` | 0 | 0% | | |
| `Oracle-Gap` | 0 | 0% | | |
| **Total incidents** | **0** | **100%** | | |

### Criteria-Drift Check (Shankar et al. 2024)
- **Which quality criterion did we add or change while grading outputs this month?** [...]
- **Which top-down checklist item turned out useless and should be deleted?** [...]
- **External human objection logged this month** *(outside reviewer from security, product, domain, or law)*: [...]
```
