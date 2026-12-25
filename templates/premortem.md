# 5-Minute Pre-Mortem & Framing Note

Run this **before** starting any non-trivial agent run, schema migration, evaluation campaign, or external-facing automation. Write it **blind**—before asking an agent to plan or justify the approach—to prevent anchoring (Top 3 & Top 4).

> **Sources:** Gary Klein (2007), *Performing a Project Premortem*, Harvard Business Review 85(9), pp. 18–19 (Klein uses the reasons to strengthen the plan; turning them into guardrails and stop criteria is our addition); Norm Hardy (1988), *The Confused Deputy*; Simon Willison (2025), *The Lethal Trifecta*; Layer 1 *Rollback-First* discipline.

---

## Copy-Ready Template

```markdown
## Task: [Short Title] · Date: YYYY-MM-DD · Owner (DRI): [Name]

### 1. Framing & Scope
- **Actual problem we are solving:** [One concrete sentence—what real outcome changes?]
- **Validity boundary (ODD):** [Which inputs, environments, or failure domains are in scope vs. out of scope?]
- **Rejected alternative (what we deliberately do NOT build or delegate):** [Alternative + 1-line reason]

### 2. Lethal Trifecta & Capability Check (Layer 1.1)
Does this agent run simultaneously combine:
- [ ] Access to private data / secrets
- [ ] Exposure to untrusted external content (web pages, third-party issues/PRs, external docs, MCP payloads)
- [ ] External communication / write egress / irreversible mutation

> **Rule:** If all 3 boxes would be checked, **cut at least one edge** before running (e.g., disable egress, strip secrets from the sandbox, or isolate untrusted inputs from tool arguments).
- **Edge cut for this run:** [e.g., isolated git worktree, no network egress, read-only eval harness]

### 3. Five-Minute Pre-Mortem
*Assume it is tomorrow and this run caused a silent failure, broken release, or wasted day. List the 3 most likely root causes and turn each into a concrete guardrail before starting:*

1. **Failure mode 1:** [...]
   → **Countermeasure / Layer-1 Invariant:** [...]
2. **Failure mode 2:** [...]
   → **Countermeasure / Layer-1 Invariant:** [...]
3. **Failure mode 3:** [...]
   → **Countermeasure / Layer-1 Invariant:** [...]

### 4. Blast-Radius, Rollback-First & Circuit Breakers (Layer 1.3)
- **Isolation:** [Branch / git worktree / staging sandbox]
- **Dry-run & verification check:** [e.g., `pytest`, `rsync -n`, `sha256sum`, diff inspection]
- **Tested atomic rollback (<= 2 min):** [Exact revert command or snapshot restore]
- **Hard runtime breakers:** Max steps = [...], max wall time = [...], max token/cost budget = [...]
- **Human-approval gate required before:** [e.g., `git push`, deploy, PR open, external API write, destructive delete]

### 5. Stop / Abort Criterion
- **Abort immediately if:** [Concrete measurable trigger—e.g., canary fails, SRM p < 0.001, guardrail metric regresses, agent touches test/eval files]

### 6. Blind-First Hypothesis & Brier Calibration Bet
*(Log BEFORE seeing agent output; mirror into `templates/brier-log.md`.)*
- **Binary, verifiable event + deadline:** [e.g., "Candidate passes full CI Triad + canary on first run with paired accuracy gain > 0 by YYYY-MM-DD"]
- **Forecast probability `f` (0.00–1.00):** `0.__`
- **Observed outcome `o` (0 or 1, filled after deadline):** `_` · **Brier `(f - o)^2`:** `____`
```

---

## Quick Checklist Before Hitting Run

1. Did you write the framing and stop criterion **before** reading the agent's proposal?
2. Can the agent modify the evaluation harness, test assertions, or canary data during the same run? *(If yes, separate them first.)*
3. If the task is commercial / externally deployed software, are framing, validation logs, and approval archived in an immutable audit trail (relevant under EU Product Liability Directive (EU) 2024/2853: Art. 9 disclosure of evidence and Art. 10(2–5) rebuttable presumptions; note that Art. 2(2) exempts non-commercial FOSS, but not a manufacturer who integrates it into a commercial product (recital 15), that only natural persons are injured parties under Art. 5(1), and that pure economic loss is not covered (recital 24))?
