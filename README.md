# Agent Oversight Kit

**Practical templates, a sanitized Top-9 BibTeX bibliography, and runnable Python verification checks (Property-Based, Metamorphic, Mutation Self-Check, SRM, and Mini-Canary Gate) for solo engineers supervising coding and research agents.**

- **English Dossier:** [maurer-christoph.de/oversight/](https://maurer-christoph.de/oversight/)
- **German Dossier (Deutsch):** [maurer-christoph.de/aufsicht/](https://maurer-christoph.de/aufsicht/)
- **License:** MIT (2026 Christoph Maurer)

---

## Core Thesis: Capability Harnesses Die. Boundary Harnesses Stay.

A lot of wrapper code around today's AI agents only compensates for current model weaknesses—brittle prompt chains, retry glue, and manual tool adapters. That **Capability Harness** genuinely shrinks as models improve.

The **Boundary Harness** does the opposite: as agents become more capable and autonomous, **sandboxing, least-privilege capabilities, deterministic verification oracles, rollback-first deployment, and independent audit trails** become *more* critical, not less. Stronger engines do not make guardrails or brakes obsolete; a stronger model with ambient authority is simply a more potent *Confused Deputy* (Hardy 1988).

> *"Intelligence is becoming abundant. Intent is not."* — Angela Kreitenweis (Dec. 2026)

Robust intent is not something you write down once in a static prompt. It emerges in a **closed oversight loop**:

```text
Layer 1: Hard Guardrails (~5 h setup)
   │  protects runtime even when the human is tired or anchored
   ▼
Layer 2: Compact Sensor Compass (~50–70 h; Top-9 core reading ~13–15 h)
   │  sharpens failure sensors for specs, oracles, and gates
   ▼
Layer 3: 80/20 Compounding Routine (3–4 h/week permanently)
   │  hardens real weekly failures directly back into Layer 1 CI & policies
   └──────────────────────────────────────────────────────────────────► Layer 1
```

---

## The 3-Layer Oversight Architecture

| Layer | Time Budget | Core Question | Operational Focus |
|---|---|---|---|
| **Layer 1: Hard Guardrails** | Immediate, ~5 h one-time setup | *Which harms can we make structurally impossible or cheaply reversible?* | Capability & sandbox policies breaking the [Lethal Trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) (Hardy 1988; Debenedetti et al. 2025, `arXiv:2503.18813`); deterministic CI Triad + Mini-Canaries; Rollback-First & clear liability boundaries (EU-PLD 2024/2853). |
| **Layer 2: Compact Sensor Compass** | One-time (~50–70 h, incl. ~13–15 h Top-9 core texts) | *Which silent failure modes must I recognize to write specs, oracles, and gates?* | 6 oversight questions backed by the surgical Top-9 sources: security/capabilities, testing triad, human factors & deskilling, forensic judgment (ACH / Pre-Mortem), multitask moral hazard & Goodhart, solo-scale AI control, OEC/Guardrails/SRM, bottom-up Error Autopsy, and Rollback-First. |
| **Layer 3: 80/20 Compounding Routine** | Ongoing, 3–4 h/week (80% practice / 20% pull-on-failure) | *How do I prevent deskilling, automation bias, and echo chambers over 5–10 years?* | Narrow manual flying at the oracle edge (countering deskilling: Shen & Tamkin 2026, `arXiv:2601.20245`, −17 percentage points on comprehension/debugging; Budzyń et al. 2025, −6 percentage points / −21.1% rel. unassisted ADR); blind-first Brier bets (METR 2025, `arXiv:2507.09089`, +19% slower measured vs. −20% faster predicted); incident-driven Error Autopsy (Shankar et al. 2024, `arXiv:2404.12272`); monthly external human challenge; and 4 rational veto levers. |

*(Legal precision note on EU Product Liability Directive (EU) 2024/2853, transposition deadline 9 Dec 2026: software and AI are products under Art. 4(1) with post-market update liability under Art. 7; Art. 9 governs court-ordered disclosure of technical evidence while rebuttable presumptions sit strictly in Art. 10(2–4). Crucially, Art. 2(2) exempts free and open-source software outside commercial activity, and Art. 6 covers natural-person damage rather than pure B2B economic loss.)*

---

## Quickstart

Requires **Python >= 3.10**. The core evaluation module uses the Python standard library only; the test suite runs with `pytest` and uses `hypothesis` for property-based testing when installed (falling back cleanly to a seeded generator otherwise).

```bash
git clone https://github.com/mauruk/agent-oversight-kit.git
cd agent-oversight-kit

# Optional: install dev dependencies (pytest + hypothesis)
python3 -m pip install -e ".[dev]"

# Run the Layer 1.2 CI Triad + Mini-Canary + SRM test suite
pytest

# Run the standalone CLI walkthrough (healthy eval vs. silent timeout SRM failure)
python3 examples/ci_triad_example.py
```

---

## What Is Inside

### 1. Runnable Layer 1.2 Verification Demo (`examples/` & `tests/`)
- **[`examples/ci_triad_example.py`](examples/ci_triad_example.py)** — Zero-dependency Python implementation of:
  - `paired_diff_and_se()`: paired accuracy/score comparison and paired standard error (Miller 2024, `arXiv:2411.00640`).
  - `srm_chi_square_check()`: exact 1-df Pearson $\chi^2$ Sample Ratio Mismatch check via `math.erfc` (Kohavi, Tang & Xu 2020, Ch. 7).
  - `brier_score()` / `mean_brier_score()`: strictly proper binary calibration scoring (Gneiting & Raftery 2007).
  - `run_canary_gate()` & `evaluate_agent_run()`: deterministic Mini-Canary Gate (Greenblatt et al. 2024, `arXiv:2312.06942`; Terekhov et al. 2025, `arXiv:2510.09462` showing why deterministic oracles must sit ahead of LLM monitors) enforcing `Canary -> SRM -> Guardrails -> Paired OEC`.
- **[`tests/test_ci_triad.py`](tests/test_ci_triad.py)** — Executable `pytest` suite demonstrating all four Layer 1.2 patterns:
  1. **Property-Based Tests (`@given` via Hypothesis):** Brier score bounds & complement symmetry, paired diff antisymmetry & CI mirroring, exact zero paired SE on constant shifts, SRM bounds & arm-swap symmetry.
  2. **Metamorphic Tests:** task-order permutation invariance, pair duplication invariance, shared task-difficulty shift invariance, and one-arm silent dropout triggering `INVALID_SRM`.
  3. **Mutation Self-Check:** executes 3 targeted broken mutants (naive unpaired SE instead of paired SE, flipped sign `baseline - candidate`, and silently dropped SRM gate) and asserts that the invariant suite **kills every mutant**.
  4. **Mini-Canary Gate:** verifies that known-corrupted SRM and regression honeypots abort `evaluate_agent_run()` with `CanaryGateError` *before* any evaluation summary can be trusted.

### 2. Copy-Ready Oversight Templates (`templates/`)
- **[`templates/premortem.md`](templates/premortem.md)** — 5-minute Pre-Mortem & Framing Note (framing, rejected alternative, Lethal Trifecta check, blast-radius & rollback-first plan, stop criterion, blind-first Brier bet).
- **[`templates/ach-matrix.md`](templates/ach-matrix.md)** — Mini Analysis of Competing Hypotheses matrix counting refutations (`-`) and checking sensitivity to low-independence agent self-reports (Heuer 1999, Ch. 8).
- **[`templates/error-autopsy.md`](templates/error-autopsy.md)** — Incident-driven Open & Axial Coding failure log feeding recurring failures directly back into Layer-1 CI checks (Shankar et al. 2024; Husain 2024).
- **[`templates/brier-log.md`](templates/brier-log.md)** — Binary calibration tracker using $(f - o)^2$ with monthly binned calibration review and base-rate benchmark.

### 3. Sanitized Bibliography (`bibliography/`)
- **[`bibliography/top9.bib`](bibliography/top9.bib)** — Clean, public BibTeX with verified DOIs, arXiv IDs, and primary URLs covering all **19 Top-9 core works**, **6 empirical context anchors**, and **12 2036 epistemology, calibration, and governance foundations**.

---

## Open Call: Issues, PRs & Red-Team Objections

This kit explicitly practices what Layer 3 preaches: **external human challenge is required to break solo echo chambers.**

If you work in security engineering, SRE, formal verification, ML evaluation, product management, or software liability law, **substantive objections are the highest-value contribution you can make**:

- Open an **Issue** to challenge a thesis, point out a blind spot in the 3-layer loop, or report a real-world agent failure mode that bypassed deterministic checks.
- Open a **Pull Request** to contribute additional deterministic metamorphic relations, realistic mutation probes, language ports (TypeScript, Go, Rust), or sharper templates.
- Read the full companion essays and join the discussion via [maurer-christoph.de/oversight/](https://maurer-christoph.de/oversight/) (EN) or [maurer-christoph.de/aufsicht/](https://maurer-christoph.de/aufsicht/) (DE).

---

## License

Released under the [MIT License](LICENSE).
