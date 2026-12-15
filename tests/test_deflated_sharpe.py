"""QA gatekeeping tests for the Deflated Sharpe Ratio module (#026 anti-p-hacking).

This module is THE research-clear gate: if its math drifts, the whole live-gate
decision is compromised. These tests pin the López de Prado / Bailey formulas to
reference values and lock the anti-p-hacking *direction* (more trials -> higher
benchmark -> lower DSR) so a future edit can't silently make the gate permissive.
"""
import math

import pytest

from hlbot.backtest import deflated_sharpe as d


# -- primitives: inverse-normal (Acklam) + normal CDF ------------------------
@pytest.mark.parametrize("p,exact", [
    (0.975, 1.959963985),
    (0.95, 1.644853627),
    (0.5, 0.0),
    (0.025, -1.959963985),
    (0.99, 2.326347874),
    (0.001, -3.090232306),  # deep tail -> exercises Acklam's low branch
])
def test_norm_ppf_matches_known_quantiles(p, exact):
    assert d._norm_ppf(p) == pytest.approx(exact, abs=1e-7)


def test_norm_ppf_rejects_out_of_range():
    for bad in (0.0, 1.0, -0.1, 1.1):
        with pytest.raises(ValueError):
            d._norm_ppf(bad)


def test_norm_cdf_reference():
    assert d._norm_cdf(0.0) == pytest.approx(0.5)
    assert d._norm_cdf(1.959963985) == pytest.approx(0.975, abs=1e-9)
    assert d._norm_cdf(1.644853627) == pytest.approx(0.95, abs=1e-9)


# -- moments -----------------------------------------------------------------
def test_observed_sharpe_undefined_cases():
    assert d.observed_sharpe([1.0]) == 0.0          # n<2
    assert d.observed_sharpe([1.0, 1.0, 1.0]) == 0.0  # zero variance
    # mean/sample-std, rf=0
    xs = [0.01, -0.02, 0.03, 0.0, 0.015]
    assert d.observed_sharpe(xs) == pytest.approx(d._mean(xs) / d._std(xs, ddof=1))


def test_skew_kurt_normal_fallbacks():
    assert d.skewness([1.0, 2.0]) == 0.0   # n<3
    assert d.kurtosis([1.0, 2.0, 3.0]) == 3.0  # n<4 -> normal
    # symmetric series -> ~0 skew
    sym = [-2.0, -1.0, 0.0, 1.0, 2.0]
    assert d.skewness(sym) == pytest.approx(0.0, abs=1e-12)


# -- PSR: formula faithful to López de Prado & Bailey (2012) ------------------
def test_psr_matches_explicit_formula_normal():
    sr, n = 0.1, 100
    denom = 1.0 - 0.0 * sr + ((3.0 - 1.0) / 4.0) * sr**2
    z = (sr - 0.0) * math.sqrt(n - 1) / math.sqrt(denom)
    assert d.probabilistic_sharpe_ratio(sr, n, 0.0, 3.0) == pytest.approx(d._norm_cdf(z))


def test_psr_guards():
    assert d.probabilistic_sharpe_ratio(0.1, 1, 0.0, 3.0) == 0.0  # n<2
    # denominator <= 0 (pathological skew/kurt) -> 0, never a math domain error
    assert d.probabilistic_sharpe_ratio(0.5, 50, 10.0, 3.0) == 0.0


def test_psr_higher_benchmark_lowers_probability():
    # P(true SR > 0) must exceed P(true SR > a positive benchmark)
    base = d.probabilistic_sharpe_ratio(0.1, 100, 0.0, 3.0, sr_benchmark=0.0)
    deflated = d.probabilistic_sharpe_ratio(0.1, 100, 0.0, 3.0, sr_benchmark=0.05)
    assert base > deflated


# -- expected-max Sharpe (SR0): Bailey & López de Prado (2014) ----------------
@pytest.mark.parametrize("var,nt", [(0.01, 10), (0.01, 70), (0.04, 9), (0.0025, 100)])
def test_expected_max_sharpe_matches_explicit(var, nt):
    g = d.EULER_MASCHERONI
    sigma = math.sqrt(var)
    man = sigma * ((1 - g) * d._norm_ppf(1 - 1.0 / nt)
                   + g * d._norm_ppf(1 - 1.0 / (nt * math.e)))
    assert d.expected_max_sharpe(var, nt) == pytest.approx(man, abs=1e-12)


def test_expected_max_sharpe_edges():
    assert d.expected_max_sharpe(0.01, 1) == 0.0     # single trial -> no deflation
    assert d.expected_max_sharpe(0.0, 10) == 0.0     # zero spread
    assert d.expected_max_sharpe(-1.0, 10) == 0.0    # invalid variance


def test_expected_max_sharpe_monotonic_in_trials():
    # THE anti-p-hacking property: more configs tried -> higher luck benchmark.
    prev = -1.0
    for nt in (2, 5, 10, 50, 100, 500):
        cur = d.expected_max_sharpe(0.01, nt)
        assert cur > prev
        prev = cur


# -- full DSR: the gate ------------------------------------------------------
def test_dsr_deflates_with_more_trials():
    """Same selected series, more trials -> strictly lower DSR (cannot game the gate
    by under-counting the multiple-testing budget)."""
    returns = [math.sin(i) * 0.02 + 0.008 for i in range(150)]
    trials = [0.05 * math.cos(i) for i in range(60)]
    dsr_few = d.deflated_sharpe_ratio(returns, trials, n_trials=9).dsr
    dsr_many = d.deflated_sharpe_ratio(returns, trials, n_trials=70).dsr
    assert dsr_few >= dsr_many
    # and the benchmark SR0 rises with trials
    assert (d.deflated_sharpe_ratio(returns, trials, n_trials=70).sr0
            > d.deflated_sharpe_ratio(returns, trials, n_trials=9).sr0)


def test_dsr_under_counting_variance_is_optimistic():
    """Clustered (plateau-only) trial Sharpes UNDER-estimate cross-trial variance ->
    lower SR0 -> higher DSR. Pins the warning that feeding only the plateau cells
    inflates the gate; the honest full-grid variance must be used."""
    returns = [math.sin(i) * 0.02 + 0.012 for i in range(150)]
    clustered = [0.30, 0.31, 0.29, 0.30, 0.305]          # plateau only (low spread)
    full_grid = clustered + [0.05, -0.10, 0.45, 0.0, 0.6]  # the configs actually tried
    dsr_clustered = d.deflated_sharpe_ratio(returns, clustered, n_trials=10).dsr
    dsr_full = d.deflated_sharpe_ratio(returns, full_grid, n_trials=10).dsr
    assert dsr_clustered >= dsr_full  # under-counting variance is optimistic


def test_dsr_n_trials_defaults_to_len_trial_sharpes():
    returns = [0.01, -0.005, 0.02, 0.0, 0.015, -0.01, 0.008]
    trials = [0.1, 0.2, 0.05, 0.3]
    r = d.deflated_sharpe_ratio(returns, trials)
    assert r.n_trials == 4


def test_passes_threshold_is_strict_95():
    base = dict(sr_hat=0.1, n=100, skew=0.0, kurt=3.0, n_trials=10,
                var_across_trials=0.01, sr0=0.05, psr_vs_zero=0.99)
    assert d.DeflatedSharpe(dsr=0.951, **base).passes is True
    assert d.DeflatedSharpe(dsr=0.95, **base).passes is False   # boundary excluded
    assert d.DeflatedSharpe(dsr=0.949, **base).passes is False
    # as_dict surfaces the verdict for persistence/UI
    assert d.DeflatedSharpe(dsr=0.96, **base).as_dict()["passes"] is True
