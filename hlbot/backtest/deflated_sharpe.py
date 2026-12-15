"""Deflated Sharpe Ratio (López de Prado) — the anti-p-hacking research gate (#026).

Two pure functions over a *return series* (per-trade or per-bar returns):

- ``probabilistic_sharpe_ratio`` (PSR): probability the TRUE Sharpe exceeds a
  benchmark, correcting the observed Sharpe for sample length, skew and kurtosis
  (López de Prado & Bailey, "The Sharpe Ratio Efficient Frontier", 2012).
- ``deflated_sharpe_ratio`` (DSR): PSR evaluated against the *expected maximum*
  Sharpe under the null after ``n_trials`` independent backtests — i.e. the
  Sharpe you'd expect from luck alone given how many configs were tried
  (Bailey & López de Prado, "The Deflated Sharpe Ratio", 2014).

All Sharpe quantities here are NON-ANNUALIZED (per-observation), as the theory
requires: SR_hat, the benchmark SR0, and the cross-trial variance must share the
same frequency. Skewness/kurtosis are standardized (scale-invariant) moments, so
the input series may be raw PnL or normalized returns — same result.

A strategy clears the gate when ``DSR > 0.95`` (95% confidence its edge survives
the multiple-testing correction).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

EULER_MASCHERONI = 0.5772156649015329


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs)


def _std(xs: list[float], ddof: int = 1) -> float:
    n = len(xs)
    if n - ddof <= 0:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - ddof))


def observed_sharpe(returns: list[float]) -> float:
    """Non-annualized Sharpe = mean/std (sample std, ddof=1), rf=0. 0 if undefined."""
    if len(returns) < 2:
        return 0.0
    s = _std(returns)
    if s == 0:
        return 0.0
    return _mean(returns) / s


def skewness(returns: list[float]) -> float:
    """Sample skewness (population formula, biased — matches López de Prado's γ3)."""
    n = len(returns)
    if n < 3:
        return 0.0
    m = _mean(returns)
    s = _std(returns, ddof=0)
    if s == 0:
        return 0.0
    return sum((x - m) ** 3 for x in returns) / (n * s**3)


def kurtosis(returns: list[float]) -> float:
    """Non-excess kurtosis γ4 (normal == 3.0). 3.0 fallback for tiny samples."""
    n = len(returns)
    if n < 4:
        return 3.0
    m = _mean(returns)
    s = _std(returns, ddof=0)
    if s == 0:
        return 3.0
    return sum((x - m) ** 4 for x in returns) / (n * s**4)


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_ppf(p: float) -> float:
    """Inverse standard-normal CDF (Acklam's rational approximation, ~1e-9)."""
    if not 0.0 < p < 1.0:
        raise ValueError(f"p must be in (0,1), got {p}")
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00]
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def probabilistic_sharpe_ratio(
    sr_hat: float, n: int, skew: float, kurt: float, sr_benchmark: float = 0.0
) -> float:
    """P(true Sharpe > sr_benchmark) given observed sr_hat, sample size n, skew, kurt.

    All Sharpe quantities NON-ANNUALIZED (same per-observation frequency).
    """
    if n < 2:
        return 0.0
    denom = 1.0 - skew * sr_hat + ((kurt - 1.0) / 4.0) * sr_hat**2
    if denom <= 0:
        return 0.0
    z = (sr_hat - sr_benchmark) * math.sqrt(n - 1) / math.sqrt(denom)
    return _norm_cdf(z)


def expected_max_sharpe(variance_across_trials: float, n_trials: int) -> float:
    """Expected MAX of n_trials Sharpe estimates under the null (E[max] from order
    statistics of the Gaussian), per Bailey & López de Prado (2014). This is the
    benchmark SR0 the deflated Sharpe must beat — the Sharpe luck alone produces."""
    if n_trials < 1 or variance_across_trials <= 0:
        return 0.0
    sigma = math.sqrt(variance_across_trials)
    if n_trials == 1:
        return 0.0
    e = math.e
    term = ((1 - EULER_MASCHERONI) * _norm_ppf(1 - 1.0 / n_trials)
            + EULER_MASCHERONI * _norm_ppf(1 - 1.0 / (n_trials * e)))
    return sigma * term


@dataclass(frozen=True)
class DeflatedSharpe:
    sr_hat: float            # observed non-annualized Sharpe of the selected config
    n: int                   # number of return observations (trades/bars)
    skew: float
    kurt: float
    n_trials: int            # number of independent backtests tried
    var_across_trials: float # variance of the trial Sharpe estimates
    sr0: float               # expected-max Sharpe under the null (the benchmark)
    psr_vs_zero: float       # P(true SR > 0) — sample-quality check
    dsr: float               # P(true SR > SR0) — THE gate (clears at > 0.95)

    @property
    def passes(self) -> bool:
        return self.dsr > 0.95

    def as_dict(self) -> dict:
        from dataclasses import asdict
        d = asdict(self)
        d["passes"] = self.passes
        return d


def deflated_sharpe_ratio(
    returns: list[float], trial_sharpes: list[float], n_trials: int | None = None
) -> DeflatedSharpe:
    """Full DSR for a selected strategy.

    Parameters
    ----------
    returns : the per-trade (or per-bar) return series of the SELECTED config.
    trial_sharpes : the NON-ANNUALIZED Sharpe of every config tried (the trials),
        used to estimate the cross-trial Sharpe variance.
    n_trials : override the trial count (e.g. the session-wide ~70 mechanisms×params
        multiple-testing budget); defaults to ``len(trial_sharpes)``.
    """
    sr = observed_sharpe(returns)
    n = len(returns)
    sk = skewness(returns)
    ku = kurtosis(returns)
    var_trials = _std(trial_sharpes, ddof=1) ** 2 if len(trial_sharpes) > 1 else 0.0
    nt = n_trials if n_trials is not None else len(trial_sharpes)
    sr0 = expected_max_sharpe(var_trials, nt)
    psr0 = probabilistic_sharpe_ratio(sr, n, sk, ku, sr_benchmark=0.0)
    dsr = probabilistic_sharpe_ratio(sr, n, sk, ku, sr_benchmark=sr0)
    return DeflatedSharpe(
        sr_hat=sr, n=n, skew=sk, kurt=ku, n_trials=nt,
        var_across_trials=var_trials, sr0=sr0, psr_vs_zero=psr0, dsr=dsr,
    )
