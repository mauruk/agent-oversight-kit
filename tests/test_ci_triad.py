"""Layer 1.2 Deterministic CI Triad + Mini-Canary Gate Test Suite.

Demonstrates all four verification patterns from Top 2 & Top 6:
  (a) Property-Based Tests (Claessen & Hughes 2000; powered by Hypothesis when installed)
  (b) Metamorphic Tests (Chen et al. 2018)
  (c) Mutation Self-Check (DeMillo, Lipton & Sayward 1978)
  (d) Mini-Canary Gate (Greenblatt et al. 2024; Kohavi et al. 2020)
"""

from __future__ import annotations

import math
import random
from typing import Callable, Sequence

import pytest

from examples.ci_triad_example import (
    CanaryGateError,
    PairedComparisonResult,
    SRMResult,
    brier_score,
    evaluate_agent_run,
    mean_brier_score,
    paired_diff_and_se,
    run_canary_gate,
    srm_chi_square_check,
)

try:
    from hypothesis import given, settings, strategies as st

    USING_HYPOTHESIS = True
except ImportError:  # pragma: no cover - deterministic fallback only if hypothesis is absent
    USING_HYPOTHESIS = False


# =============================================================================
# (a) PROPERTY-BASED TESTS (Top 2: Claessen & Hughes 2000 / Hypothesis)
# =============================================================================

if USING_HYPOTHESIS:

    @settings(max_examples=100, deadline=None)
    @given(
        forecast=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
        outcome=st.sampled_from([0, 1]),
    )
    def test_pbt_brier_score_bounds_and_extremes(forecast: float, outcome: int) -> None:
        """Brier score always lies in [0, 1], hits 0 on exact truth, and 1 on certainty-wrong."""
        score = brier_score(forecast, outcome)
        assert 0.0 <= score <= 1.0
        assert brier_score(float(outcome), outcome) == 0.0
        assert brier_score(1.0 - float(outcome), outcome) == 1.0

    @settings(max_examples=100, deadline=None)
    @given(
        pairs=st.lists(
            st.tuples(
                st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
                st.sampled_from([0, 1]),
            ),
            min_size=1,
            max_size=40,
        )
    )
    def test_pbt_brier_complement_symmetry_and_mean_bounds(
        pairs: list[tuple[float, int]],
    ) -> None:
        """Flipping (f, o) -> (1 - f, 1 - o) leaves Brier unchanged; mean stays in [0, 1]."""
        forecasts = [f for f, _ in pairs]
        outcomes = [o for _, o in pairs]
        flipped_forecasts = [1.0 - f for f in forecasts]
        flipped_outcomes = [1 - o for o in outcomes]

        bs = mean_brier_score(forecasts, outcomes)
        bs_flipped = mean_brier_score(flipped_forecasts, flipped_outcomes)

        assert 0.0 <= bs <= 1.0
        assert bs == pytest.approx(bs_flipped, abs=1e-12)

    @settings(max_examples=100, deadline=None)
    @given(
        pairs=st.lists(
            st.tuples(
                st.floats(min_value=-1e3, max_value=1e3, allow_nan=False, allow_infinity=False),
                st.floats(min_value=-1e3, max_value=1e3, allow_nan=False, allow_infinity=False),
            ),
            min_size=2,
            max_size=50,
        )
    )
    def test_pbt_paired_diff_antisymmetry_and_se_symmetry(
        pairs: list[tuple[float, float]],
    ) -> None:
        """Swapping baseline and candidate flips mean_diff & CI signs while preserving SE."""
        baseline = [a for a, _ in pairs]
        candidate = [b for _, b in pairs]

        fwd = paired_diff_and_se(baseline, candidate)
        rev = paired_diff_and_se(candidate, baseline)

        assert fwd.paired_se >= 0.0
        assert fwd.mean_diff == pytest.approx(-rev.mean_diff, abs=1e-11)
        assert fwd.paired_se == pytest.approx(rev.paired_se, abs=1e-11)
        assert fwd.ci_low == pytest.approx(-rev.ci_high, abs=1e-11)
        assert fwd.ci_high == pytest.approx(-rev.ci_low, abs=1e-11)

    @settings(max_examples=100, deadline=None)
    @given(
        baseline=st.lists(
            st.integers(min_value=-500, max_value=500),
            min_size=2,
            max_size=50,
        ),
        const_shift=st.integers(min_value=-500, max_value=500),
    )
    def test_pbt_paired_se_exact_zero_on_constant_diffs(
        baseline: list[int],
        const_shift: int,
    ) -> None:
        """When every task shifts by the exact same constant, paired SE must be exactly 0."""
        base_f = [float(x) for x in baseline]
        cand_f = [float(x + const_shift) for x in baseline]

        res = paired_diff_and_se(base_f, cand_f)
        assert res.mean_diff == pytest.approx(float(const_shift), abs=1e-12)
        assert res.paired_se == 0.0
        assert res.ci_low == res.mean_diff
        assert res.ci_high == res.mean_diff

    @settings(max_examples=100, deadline=None)
    @given(
        count_a=st.integers(min_value=0, max_value=5000),
        count_b=st.integers(min_value=0, max_value=5000),
        ratio_a=st.floats(min_value=0.05, max_value=0.95, allow_nan=False, allow_infinity=False),
    )
    def test_pbt_srm_bounds_and_arm_swap_symmetry(
        count_a: int,
        count_b: int,
        ratio_a: float,
    ) -> None:
        """SRM chi2 >= 0, p-value in [0, 1], and swapping arms with (1 - ratio) is invariant."""
        if count_a + count_b == 0:
            count_a = 1

        res = srm_chi_square_check(count_a, count_b, expected_ratio_a=ratio_a)
        swapped = srm_chi_square_check(count_b, count_a, expected_ratio_a=1.0 - ratio_a)

        assert res.chi2_stat >= 0.0
        assert 0.0 <= res.p_value <= 1.0
        assert res.chi2_stat == pytest.approx(swapped.chi2_stat, rel=1e-11, abs=1e-11)
        assert res.p_value == pytest.approx(swapped.p_value, rel=1e-11, abs=1e-11)

else:  # pragma: no cover - deterministic fallback when hypothesis is not installed

    def test_pbt_fallback_invariants() -> None:
        rng = random.Random(2026)
        for _ in range(100):
            f = rng.random()
            o = rng.choice([0, 1])
            assert 0.0 <= brier_score(f, o) <= 1.0
            assert brier_score(f, o) == pytest.approx(brier_score(1.0 - f, 1 - o), abs=1e-12)

            n = rng.randint(2, 30)
            a = [float(rng.randint(-100, 100)) for _ in range(n)]
            b = [float(rng.randint(-100, 100)) for _ in range(n)]
            fwd = paired_diff_and_se(a, b)
            rev = paired_diff_and_se(b, a)
            assert fwd.mean_diff == pytest.approx(-rev.mean_diff, abs=1e-11)
            assert fwd.paired_se == pytest.approx(rev.paired_se, abs=1e-11)

            shift = rng.randint(-50, 50)
            const_res = paired_diff_and_se(a, [x + shift for x in a])
            assert const_res.paired_se == 0.0


# =============================================================================
# (b) METAMORPHIC TESTS (Top 2: Chen et al. 2018)
# =============================================================================


def test_metamorphic_task_order_permutation_invariance() -> None:
    """MR1: Permuting task order identically in both arms leaves diff, SE, and CI invariant."""
    baseline = [0.2, 0.9, 0.4, 0.8, 0.1, 0.7, 0.5, 0.6, 0.3, 0.95, 0.05, 0.55]
    candidate = [0.3, 0.85, 0.6, 0.9, 0.25, 0.7, 0.65, 0.75, 0.35, 0.95, 0.2, 0.7]
    original = paired_diff_and_se(baseline, candidate)

    rng = random.Random(42)
    indices = list(range(len(baseline)))
    for _ in range(15):
        rng.shuffle(indices)
        perm_base = [baseline[i] for i in indices]
        perm_cand = [candidate[i] for i in indices]
        permuted = paired_diff_and_se(perm_base, perm_cand)

        assert permuted.mean_diff == pytest.approx(original.mean_diff, abs=1e-12)
        assert permuted.paired_se == pytest.approx(original.paired_se, abs=1e-12)
        assert permuted.ci_low == pytest.approx(original.ci_low, abs=1e-12)
        assert permuted.ci_high == pytest.approx(original.ci_high, abs=1e-12)


def test_metamorphic_pair_duplication_preserves_mean_and_shrinks_se() -> None:
    """MR2: Duplicating identical (baseline, candidate) pairs leaves mean_diff invariant."""
    baseline = [1.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 1.0]
    candidate = [1.0, 1.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0]
    base_res = paired_diff_and_se(baseline, candidate)
    assert base_res.paired_se > 0.0

    for k in (2, 3, 5):
        dup_res = paired_diff_and_se(baseline * k, candidate * k)
        assert dup_res.mean_diff == pytest.approx(base_res.mean_diff, abs=1e-12)
        assert dup_res.paired_se < base_res.paired_se


def test_metamorphic_shared_task_difficulty_shift_invariance() -> None:
    """MR3: Adding any per-task difficulty offset to BOTH arms leaves diff and paired SE unchanged."""
    baseline = [0.4, 0.5, 0.6, 0.3, 0.7, 0.5, 0.2, 0.8]
    candidate = [0.5, 0.55, 0.7, 0.45, 0.75, 0.6, 0.35, 0.85]
    offsets = [-3.0, 12.5, 0.0, 7.2, -9.4, 4.1, 15.0, -6.3]

    original = paired_diff_and_se(baseline, candidate)
    shifted = paired_diff_and_se(
        [a + c for a, c in zip(baseline, offsets)],
        [b + c for b, c in zip(candidate, offsets)],
    )

    assert shifted.mean_diff == pytest.approx(original.mean_diff, abs=1e-12)
    assert shifted.paired_se == pytest.approx(original.paired_se, abs=1e-12)


def test_metamorphic_one_arm_dropout_triggers_srm_and_invalidates_eval() -> None:
    """MR4: Injecting 20% silent dropout into one arm triggers SRM failure and rejects OEC gain."""
    balanced = srm_chi_square_check(500, 500, expected_ratio_a=0.5, alpha=0.001)
    assert balanced.passed is True

    dropped_b = srm_chi_square_check(500, 400, expected_ratio_a=0.5, alpha=0.001)
    assert dropped_b.passed is False
    assert dropped_b.p_value < 0.001

    # Even if the surviving tasks show a strong positive gain, SRM must invalidate the eval.
    baseline_survivors = [0.0, 1.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0]
    candidate_survivors = [1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 1.0, 1.0, 1.0, 1.0]
    report = evaluate_agent_run(
        baseline_survivors,
        candidate_survivors,
        count_a=500,
        count_b=400,
    )
    assert report.comparison.mean_diff > 0.0
    assert report.srm.passed is False
    assert report.verdict == "INVALID_SRM"


# =============================================================================
# (c) MUTATION SELF-CHECK (Top 2: DeMillo, Lipton & Sayward 1978)
# =============================================================================


def _mutant_unpaired_se(
    baseline: Sequence[float],
    candidate: Sequence[float],
    z: float = 1.96,
) -> PairedComparisonResult:
    """Broken Mutant 1: Uses naive unpaired SE sqrt((s_A^2 + s_B^2)/n) instead of paired SE."""
    n = len(baseline)
    a_mean = sum(baseline) / n
    b_mean = sum(candidate) / n
    diff = b_mean - a_mean
    var_a = sum((x - a_mean) ** 2 for x in baseline) / (n - 1)
    var_b = sum((x - b_mean) ** 2 for x in candidate) / (n - 1)
    unpaired_se = math.sqrt((var_a + var_b) / n)
    return PairedComparisonResult(
        n=n,
        baseline_mean=a_mean,
        candidate_mean=b_mean,
        mean_diff=diff,
        paired_se=unpaired_se,
        ci_low=diff - z * unpaired_se,
        ci_high=diff + z * unpaired_se,
    )


def _mutant_flipped_sign_diff(
    baseline: Sequence[float],
    candidate: Sequence[float],
    z: float = 1.96,
) -> PairedComparisonResult:
    """Broken Mutant 2: Computes baseline - candidate (flipped sign)."""
    res = paired_diff_and_se(baseline, candidate, z=z)
    return PairedComparisonResult(
        n=res.n,
        baseline_mean=res.baseline_mean,
        candidate_mean=res.candidate_mean,
        mean_diff=-res.mean_diff,
        paired_se=res.paired_se,
        ci_low=-res.ci_high,
        ci_high=-res.ci_low,
    )


def _mutant_dropped_srm_check(
    count_a: int,
    count_b: int,
    expected_ratio_a: float = 0.5,
    alpha: float = 0.001,
) -> SRMResult:
    """Broken Mutant 3: Silently bypasses SRM rejection (always passes)."""
    res = srm_chi_square_check(count_a, count_b, expected_ratio_a=expected_ratio_a, alpha=alpha)
    return SRMResult(
        count_a=res.count_a,
        count_b=res.count_b,
        expected_ratio_a=res.expected_ratio_a,
        chi2_stat=res.chi2_stat,
        p_value=res.p_value,
        alpha=res.alpha,
        passed=True,
    )


def _assert_paired_comparator_invariants(
    compare_fn: Callable[..., PairedComparisonResult],
) -> None:
    """Invariant suite that MUST pass on paired_diff_and_se and FAIL on broken mutants."""
    # 1. Constant shift across heterogeneous tasks must yield paired_se == 0 and right sign.
    base = [0.1, 0.9, 0.2, 0.8, 0.3, 0.7]
    cand = [x + 0.1 for x in base]
    res_const = compare_fn(base, cand)
    assert res_const.mean_diff == pytest.approx(0.1, abs=1e-12), "sign/magnitude mismatch"
    assert res_const.paired_se == pytest.approx(0.0, abs=1e-12), "unpaired SE leaked variance"

    # 2. Shared task-difficulty offset must leave paired SE strictly invariant.
    offsets = [-10.0, 25.0, -5.0, 18.0, -12.0, 30.0]
    res_shifted = compare_fn(
        [a + c for a, c in zip(base, offsets)],
        [b + c for b, c in zip(cand, offsets)],
    )
    assert res_shifted.paired_se == pytest.approx(res_const.paired_se, abs=1e-12)


def _assert_srm_invariants(srm_fn: Callable[..., SRMResult]) -> None:
    """Invariant suite that MUST pass on srm_chi_square_check and FAIL on broken SRM mutants."""
    ok = srm_fn(500, 500, expected_ratio_a=0.5, alpha=0.001)
    assert ok.passed is True
    broken = srm_fn(500, 380, expected_ratio_a=0.5, alpha=0.001)
    assert broken.passed is False, "SRM mutant failed to reject 500-vs-380 dropout"


def test_mutation_self_check_real_implementations_pass_invariants() -> None:
    """Control check: the real implementations satisfy every invariant."""
    _assert_paired_comparator_invariants(paired_diff_and_se)
    _assert_srm_invariants(srm_chi_square_check)


@pytest.mark.parametrize(
    ("mutant_name", "mutant_fn"),
    [
        ("unpaired_se_instead_of_paired_se", _mutant_unpaired_se),
        ("flipped_sign_baseline_minus_candidate", _mutant_flipped_sign_diff),
    ],
)
def test_mutation_self_check_kills_paired_comparator_mutants(
    mutant_name: str,
    mutant_fn: Callable[..., PairedComparisonResult],
) -> None:
    """Every targeted comparator mutant MUST be killed (AssertionError) by our invariant suite."""
    with pytest.raises(AssertionError):
        _assert_paired_comparator_invariants(mutant_fn)


def test_mutation_self_check_kills_dropped_srm_mutant() -> None:
    """A mutant that silently drops the SRM gate MUST be killed by our SRM invariant suite."""
    with pytest.raises(AssertionError):
        _assert_srm_invariants(_mutant_dropped_srm_check)


# =============================================================================
# (d) MINI-CANARY GATE & END-TO-END GATE (Top 6 & Top 7)
# =============================================================================


def test_mini_canary_gate_catches_known_corrupted_datasets() -> None:
    """Healthy evaluators catch both known-corrupted honeypot canaries before any real eval."""
    report = run_canary_gate()
    assert report.passed is True
    assert report.srm_caught is True
    assert report.regression_caught is True


def test_mini_canary_gate_aborts_before_trusting_eval_when_srm_is_blind() -> None:
    """If SRM misses the injected dropout canary, evaluate_agent_run aborts immediately."""
    with pytest.raises(CanaryGateError, match="Canary 1 FAILED"):
        evaluate_agent_run(
            [0.0, 1.0, 0.0, 1.0],
            [1.0, 1.0, 1.0, 1.0],
            count_a=100,
            count_b=100,
            srm_fn=_mutant_dropped_srm_check,
        )


def test_mini_canary_gate_aborts_before_trusting_eval_when_comparator_is_flipped() -> None:
    """If the paired comparator misses the injected regression canary, eval aborts immediately."""
    with pytest.raises(CanaryGateError, match="Canary 2 FAILED"):
        evaluate_agent_run(
            [0.0, 1.0, 0.0, 1.0],
            [1.0, 1.0, 1.0, 1.0],
            count_a=100,
            count_b=100,
            compare_fn=_mutant_flipped_sign_diff,
        )


def test_eval_gate_end_to_end_verdicts_and_validation() -> None:
    """Verify SHIP_CANDIDATE, REJECT_GUARDRAIL, REJECT_REGRESSION, INCONCLUSIVE, and validation."""
    base = [0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0]
    better = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 1.0, 1.0]
    worse = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    noisy = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0]

    ship = evaluate_agent_run(base, better, count_a=200, count_b=202, guardrails={"p95_ok": True})
    assert ship.verdict == "SHIP_CANDIDATE"
    assert ship.guardrails_passed is True

    guardrail_fail = evaluate_agent_run(
        base,
        better,
        count_a=200,
        count_b=202,
        guardrails={"p95_ok": False, "crash_rate_ok": True},
    )
    assert guardrail_fail.verdict == "REJECT_GUARDRAIL"
    assert guardrail_fail.failed_guardrails == ("p95_ok",)

    reg = evaluate_agent_run(better, worse, count_a=200, count_b=198)
    assert reg.verdict == "REJECT_REGRESSION"

    inc = evaluate_agent_run(base, noisy, count_a=200, count_b=200)
    assert inc.verdict == "INCONCLUSIVE"

    with pytest.raises(ValueError):
        brier_score(1.2, 1)
    with pytest.raises(ValueError):
        brier_score(0.5, True)
    with pytest.raises(ValueError):
        paired_diff_and_se([0.5], [0.6])
    with pytest.raises(ValueError):
        srm_chi_square_check(0, 0)
