"""Deterministic Layer-1 Evaluation & Verification Gate (CI Triad + Canary + SRM).

This self-contained Python module (standard library only) demonstrates the core
deterministic primitives behind Layer 1.2 of the 3-Layer Agent Oversight framework:

1. Paired accuracy/score comparison with paired standard errors (Miller 2024,
   arXiv:2411.00640) so shared task difficulty cancels out instead of inflating SE.
2. 1-df Pearson chi-square Sample Ratio Mismatch (SRM) check (Kohavi,
   Tang & Xu 2020, Ch. 21) to reject corrupted runs before trusting any OEC gain.
3. Strictly proper binary Brier score calculation (Gneiting & Raftery 2007) for
   Layer-3 calibration tracking.
4. Deterministic Mini-Canary Gate (our own pattern, motivated by the limits of LLM
   monitors in Greenblatt et al. 2024, arXiv:2312.06942)
   that runs known-corrupted honeypot datasets *before* trusting any real eval.

Run directly for a CLI walkthrough:
    python3 examples/ci_triad_example.py
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Mapping, Sequence


class CanaryGateError(RuntimeError):
    """Raised when the deterministic canary gate fails to catch known corruption."""


@dataclass(frozen=True)
class PairedComparisonResult:
    """Summary of a paired evaluation comparing candidate (B) minus baseline (A)."""

    n: int
    baseline_mean: float
    candidate_mean: float
    mean_diff: float
    paired_se: float
    ci_low: float
    ci_high: float


@dataclass(frozen=True)
class SRMResult:
    """Result of a 1-df Pearson chi-square Sample Ratio Mismatch check."""

    count_a: int
    count_b: int
    expected_ratio_a: float
    chi2_stat: float
    p_value: float
    alpha: float
    passed: bool


@dataclass(frozen=True)
class CanaryReport:
    """Outcome of running deterministic known-corrupted canary checks first."""

    passed: bool
    srm_caught: bool
    regression_caught: bool
    details: tuple[str, ...]


@dataclass(frozen=True)
class EvalGateReport:
    """End-to-end Layer-1 evaluation decision combining Canary -> SRM -> Guardrails -> OEC."""

    canary: CanaryReport
    srm: SRMResult
    comparison: PairedComparisonResult
    guardrails_passed: bool
    failed_guardrails: tuple[str, ...]
    verdict: str


SRMCheckFn = Callable[..., SRMResult]
PairedCompareFn = Callable[..., PairedComparisonResult]


def _validate_finite_float(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number, got {type(value).__name__}")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return fval


def brier_score(forecast: float, outcome: int) -> float:
    """Compute the binary Brier score (f - o)^2 for forecast f in [0, 1] and outcome o in {0, 1}."""
    f = _validate_finite_float(forecast, "forecast")
    if not (0.0 <= f <= 1.0):
        raise ValueError(f"forecast must lie in [0.0, 1.0], got {f}")
    if isinstance(outcome, bool) or outcome not in (0, 1):
        raise ValueError(f"outcome must be integer 0 or 1, got {outcome!r}")
    diff = f - float(outcome)
    return diff * diff


def mean_brier_score(forecasts: Sequence[float], outcomes: Sequence[int]) -> float:
    """Compute the mean Brier score across a non-empty sequence of binary predictions."""
    if len(forecasts) != len(outcomes):
        raise ValueError(
            f"forecasts and outcomes must have equal length, got {len(forecasts)} vs {len(outcomes)}"
        )
    if not forecasts:
        raise ValueError("forecasts and outcomes must be non-empty")
    scores = [brier_score(f, o) for f, o in zip(forecasts, outcomes)]
    return math.fsum(scores) / len(scores)


def paired_diff_and_se(
    baseline: Sequence[float],
    candidate: Sequence[float],
    z: float = 1.96,
) -> PairedComparisonResult:
    """Compute paired mean difference (candidate - baseline), paired SE, and normal CI.

    Uses per-task differences d_i = candidate_i - baseline_i with Bessel-corrected
    sample variance s_d^2 and paired standard error SE = sqrt(s_d^2 / n).
    """
    z_val = _validate_finite_float(z, "z")
    if z_val <= 0.0:
        raise ValueError(f"z must be positive, got {z_val}")
    if len(baseline) != len(candidate):
        raise ValueError(
            f"baseline and candidate must have equal length, got {len(baseline)} vs {len(candidate)}"
        )
    n = len(baseline)
    if n < 2:
        raise ValueError(f"paired comparison requires at least 2 paired tasks, got {n}")

    a_vals = [_validate_finite_float(x, "baseline element") for x in baseline]
    b_vals = [_validate_finite_float(x, "candidate element") for x in candidate]
    diffs = [b - a for a, b in zip(a_vals, b_vals)]

    baseline_mean = math.fsum(a_vals) / n
    candidate_mean = math.fsum(b_vals) / n
    mean_diff = math.fsum(diffs) / n

    if min(diffs) == max(diffs):
        paired_se = 0.0
    else:
        sum_sq = math.fsum((d - mean_diff) ** 2 for d in diffs)
        sample_var = max(0.0, sum_sq / (n - 1))
        paired_se = math.sqrt(sample_var / n)

    half_width = z_val * paired_se
    return PairedComparisonResult(
        n=n,
        baseline_mean=baseline_mean,
        candidate_mean=candidate_mean,
        mean_diff=mean_diff,
        paired_se=paired_se,
        ci_low=mean_diff - half_width,
        ci_high=mean_diff + half_width,
    )


def srm_chi_square_check(
    count_a: int,
    count_b: int,
    expected_ratio_a: float = 0.5,
    alpha: float = 0.001,
) -> SRMResult:
    """Run a 1-df Pearson chi-square Sample Ratio Mismatch (SRM) check.

    For chi-square with 1 degree of freedom, P(chi2_1 >= x) = erfc(sqrt(x / 2)),
    requiring no external scientific libraries. Per Kohavi et al. (2020, Ch. 21),
    a strict threshold such as alpha = 0.001 catches silent routing, caching, or
    timeout-dropout bugs before any OEC difference is interpreted. The formula is
    closed-form, but the test is asymptotic: do not rely on it for very small counts.
    """
    if isinstance(count_a, bool) or not isinstance(count_a, int) or count_a < 0:
        raise ValueError(f"count_a must be a non-negative integer, got {count_a!r}")
    if isinstance(count_b, bool) or not isinstance(count_b, int) or count_b < 0:
        raise ValueError(f"count_b must be a non-negative integer, got {count_b!r}")
    total = count_a + count_b
    if total <= 0:
        raise ValueError("total observations (count_a + count_b) must be positive")

    ratio_a = _validate_finite_float(expected_ratio_a, "expected_ratio_a")
    if not (0.0 < ratio_a < 1.0):
        raise ValueError(f"expected_ratio_a must lie strictly in (0, 1), got {ratio_a}")

    alpha_val = _validate_finite_float(alpha, "alpha")
    if not (0.0 < alpha_val < 1.0):
        raise ValueError(f"alpha must lie strictly in (0, 1), got {alpha_val}")

    expected_a = total * ratio_a
    expected_b = total * (1.0 - ratio_a)
    chi2_stat = ((count_a - expected_a) ** 2) / expected_a + (
        (count_b - expected_b) ** 2
    ) / expected_b
    p_value = math.erfc(math.sqrt(chi2_stat / 2.0))

    return SRMResult(
        count_a=count_a,
        count_b=count_b,
        expected_ratio_a=ratio_a,
        chi2_stat=chi2_stat,
        p_value=p_value,
        alpha=alpha_val,
        passed=p_value >= alpha_val,
    )


def run_canary_gate(
    srm_fn: SRMCheckFn = srm_chi_square_check,
    compare_fn: PairedCompareFn = paired_diff_and_se,
    alpha: float = 0.001,
) -> CanaryReport:
    """Verify the evaluation pipeline itself against two known-corrupted canary datasets.

    Canary 1 (SRM Dropout Honeypot):
        500 completed arm-A tasks vs. 380 completed arm-B tasks under expected 50/50
        assignment (chi2 ~ 16.36, p < 1e-4). A healthy SRM check MUST fail.
    Canary 2 (Injected Regression Honeypot):
        20 paired tasks where baseline solves 16/20 (0.80) and a sabotaged candidate
        solves 4/20 (0.20), yielding a -0.60 paired drop with CI strictly below 0.
        A healthy paired comparator MUST report mean_diff < 0 and ci_high < 0.
    """
    details: list[str] = []

    canary_srm = srm_fn(500, 380, expected_ratio_a=0.5, alpha=alpha)
    srm_caught = not canary_srm.passed
    if srm_caught:
        details.append(
            f"Canary 1 OK: caught injected SRM dropout (chi2={canary_srm.chi2_stat:.2f}, p={canary_srm.p_value:.2e})."
        )
    else:
        details.append(
            "Canary 1 FAILED: SRM check missed a known 500-vs-380 dropout corruption!"
        )

    canary_baseline = (1.0,) * 16 + (0.0,) * 4
    canary_candidate = (1.0,) * 4 + (0.0,) * 16
    canary_cmp = compare_fn(canary_baseline, canary_candidate)
    regression_caught = canary_cmp.mean_diff < 0.0 and canary_cmp.ci_high < 0.0
    if regression_caught:
        details.append(
            "Canary 2 OK: caught injected -0.60 regression "
            f"(mean_diff={canary_cmp.mean_diff:+.2f}, 95% CI=[{canary_cmp.ci_low:+.2f}, {canary_cmp.ci_high:+.2f}])."
        )
    else:
        details.append(
            "Canary 2 FAILED: paired comparator missed a known -0.60 regression "
            f"(mean_diff={canary_cmp.mean_diff:+.2f}, ci_high={canary_cmp.ci_high:+.2f})!"
        )

    return CanaryReport(
        passed=srm_caught and regression_caught,
        srm_caught=srm_caught,
        regression_caught=regression_caught,
        details=tuple(details),
    )


def evaluate_agent_run(
    baseline_scores: Sequence[float],
    candidate_scores: Sequence[float],
    *,
    count_a: int | None = None,
    count_b: int | None = None,
    expected_ratio_a: float = 0.5,
    alpha: float = 0.001,
    z: float = 1.96,
    guardrails: Mapping[str, bool] | None = None,
    srm_fn: SRMCheckFn = srm_chi_square_check,
    compare_fn: PairedCompareFn = paired_diff_and_se,
) -> EvalGateReport:
    """Execute the full Layer-1 evaluation gate: Canary -> SRM -> Guardrails -> Paired OEC.

    Raises:
        CanaryGateError: Immediately if the deterministic canary gate fails,
            before any evaluation summary is returned or trusted.
    """
    canary = run_canary_gate(srm_fn=srm_fn, compare_fn=compare_fn, alpha=alpha)
    if not canary.passed:
        raise CanaryGateError("; ".join(canary.details))

    obs_a = len(baseline_scores) if count_a is None else count_a
    obs_b = len(candidate_scores) if count_b is None else count_b
    srm = srm_fn(obs_a, obs_b, expected_ratio_a=expected_ratio_a, alpha=alpha)
    comparison = compare_fn(baseline_scores, candidate_scores, z=z)

    guardrail_map = dict(guardrails or {})
    failed_guardrails = tuple(
        name for name, ok in guardrail_map.items() if not ok
    )
    guardrails_passed = len(failed_guardrails) == 0

    if not srm.passed:
        verdict = "INVALID_SRM"
    elif not guardrails_passed:
        verdict = "REJECT_GUARDRAIL"
    elif comparison.ci_low > 0.0:
        verdict = "SHIP_CANDIDATE"
    elif comparison.ci_high < 0.0:
        verdict = "REJECT_REGRESSION"
    else:
        verdict = "INCONCLUSIVE"

    return EvalGateReport(
        canary=canary,
        srm=srm,
        comparison=comparison,
        guardrails_passed=guardrails_passed,
        failed_guardrails=failed_guardrails,
        verdict=verdict,
    )


def _run_cli_demo() -> None:
    print("=== Agent Oversight Kit: Layer 1.2 Deterministic Eval Gate ===\n")

    # Scenario 1: Healthy run with matched tasks, clean SRM, passing guardrails
    baseline_ok = [1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0]
    candidate_ok = [1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1]
    report_ok = evaluate_agent_run(
        baseline_ok,
        candidate_ok,
        count_a=200,
        count_b=196,
        guardrails={"latency_p95_ok": True, "zero_unhandled_crashes": True},
    )
    print("[1] Healthy A/B Evaluation")
    for line in report_ok.canary.details:
        print(f"    {line}")
    print(
        f"    SRM: count_a={report_ok.srm.count_a}, count_b={report_ok.srm.count_b}, "
        f"p={report_ok.srm.p_value:.4f} -> {'PASS' if report_ok.srm.passed else 'FAIL'}"
    )
    print(
        f"    Paired OEC: diff={report_ok.comparison.mean_diff:+.3f} "
        f"(SE={report_ok.comparison.paired_se:.3f}, "
        f"95% CI=[{report_ok.comparison.ci_low:+.3f}, {report_ok.comparison.ci_high:+.3f}])"
    )
    print(f"    Verdict: {report_ok.verdict}\n")

    # Scenario 2: Silent arm-B timeout dropout (22% drop) creates an illusory OEC gain
    report_srm = evaluate_agent_run(
        baseline_ok,
        candidate_ok,
        count_a=500,
        count_b=390,
        guardrails={"latency_p95_ok": True, "zero_unhandled_crashes": True},
    )
    print("[2] Silent Timeout Dropout (Caught by SRM Before Trusting OEC)")
    print(
        f"    SRM: count_a={report_srm.srm.count_a}, count_b={report_srm.srm.count_b}, "
        f"chi2={report_srm.srm.chi2_stat:.2f}, p={report_srm.srm.p_value:.2e} -> "
        f"{'PASS' if report_srm.srm.passed else 'FAIL'}"
    )
    print(
        f"    Naive paired diff on survivors: {report_srm.comparison.mean_diff:+.3f} (IGNORED)"
    )
    print(f"    Verdict: {report_srm.verdict}\n")

    # Scenario 3: Brier calibration summary
    forecasts = [0.70, 0.80, 0.30, 0.65, 0.20]
    outcomes = [1, 1, 0, 1, 0]
    bs = mean_brier_score(forecasts, outcomes)
    print(f"[3] Layer-3 Brier Calibration Check: mean Brier = {bs:.4f} (0.2500 = coin flip)")


if __name__ == "__main__":
    _run_cli_demo()
