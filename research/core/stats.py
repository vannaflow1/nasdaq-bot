"""stats.py - inference for every research domain. Small on purpose.

1. One test:    hac_mean / hac_regression (autocorrelation-robust t-tests), boot_mean / boot_regression (block bootstrap)
2. Many tests:  benjamini_yekutieli, expected_max_z, max_z_threshold, deflated_p, correct_ledger (the whole ledger at once)
3. Power:       mde, power_at
4. Calibration: calibrate(test, make_data) -> how often a test rejects on data where the truth is known

HAC here is the equal-weighted cosine (EWC) long-run variance with Student-t critical values (Lazarus, Lewis, Stock,
Watson 2018). Newey-West with normal critical values rejects too often when data are autocorrelated.
The bootstrap is the second opinion; when the two disagree near a threshold, trust the larger p.
Known limit: very persistent series (AR 0.9, n = 500) still reject about 10% of true nulls at 5%. Use non-overlapping or
differenced data there. The process must be roughly stable. Nothing here repairs look-ahead, survivorship, or the
small-sample bias of a very persistent predictor (Stambaugh). Data must be in time order, one row per period: sum same-day
trades and average the cross-section per date first."""
import math
import numpy as np, pandas as pd
from scipy import stats as st

EULER = 0.5772156649015329


def _p(t, df, alternative):
    if alternative == "greater": return float(st.t.sf(t, df))
    if alternative == "less": return float(st.t.cdf(t, df))
    if alternative == "two-sided": return float(2 * st.t.sf(abs(t), df))
    raise ValueError(alternative)


def _clean(*cols):
    """Drop rows with NaN (missing). Infinite values are an error, never silently dropped."""
    cols = [np.asarray(c, float) for c in cols]
    if any(np.isinf(c).any() for c in cols): raise ValueError("infinite values in the data")
    ok = np.logical_and.reduce([~np.isnan(c).reshape(len(c), -1).any(1) for c in cols])
    return [c[ok] for c in cols]


def _must_vary(x, what="the series", scale=None):
    """Constant data has no error to measure; rounding noise would otherwise look like overwhelming evidence."""
    if len(x) < 2 or np.std(x) <= 1e-10 * (np.abs(x).max() if scale is None else scale): raise ValueError(f"{what} does not vary")


# ------------------------------------------------------------------ 1. one test
def _waves(T, B):
    return np.sqrt(2 / T) * np.cos(np.pi * np.outer(np.arange(1, B + 1), np.arange(T) + 0.5) / T)


def ewc_longrun_cov(Z, B=None):
    """Long-run covariance of the columns of Z (mean zero) from its B slowest cosine waves. Returns (cov, B)."""
    Z = np.asarray(Z, float); Z = Z[:, None] if Z.ndim == 1 else Z; T = len(Z)
    B = B or max(4, int(0.41 * T ** (2 / 3)))
    if T < 2 * B: raise ValueError(f"only {T} observations: too few for a robust test")
    L = _waves(T, B) @ Z
    return L.T @ L / B, B


def hac_regression(y, X, alternative="two-sided", B=None):
    """OLS of y on X (a constant is added) with EWC standard errors. DataFrame: effect, se, t, p, n, df per coefficient."""
    names = list(X.columns) if isinstance(X, pd.DataFrame) else None
    y, X = _clean(y, np.asarray(X, float).reshape(len(y), -1)); _must_vary(y, "y")
    for j in range(X.shape[1]): _must_vary(X[:, j], "a predictor")
    X = np.c_[np.ones(len(y)), X]
    if np.linalg.matrix_rank(X) < X.shape[1]: raise ValueError("a predictor is constant or a copy of another one")
    T = len(y); XtX = np.linalg.inv(X.T @ X / T); b = XtX @ (X.T @ y / T)
    _must_vary(y - X @ b, "the residual (perfect fit)", np.abs(y).max())
    V, df = ewc_longrun_cov(X * (y - X @ b)[:, None], B)
    se = np.sqrt(np.diag(XtX @ V @ XtX) / T)
    return pd.DataFrame({"effect": b, "se": se, "t": b / se, "p": [_p(t, df, alternative) for t in b / se], "n": T, "df": df},
                        index=["const"] + (names or [f"x{j + 1}" for j in range(X.shape[1] - 1)]))


def hac_mean(x, mu0=0.0, alternative="two-sided", B=None):
    """Is the mean of a time series different from mu0?"""
    x, = _clean(x); _must_vary(x); m = x.mean()
    V, df = ewc_longrun_cov(x - m, B); se = math.sqrt(V[0, 0] / len(x))
    if not se > 0: raise ValueError("the series does not vary")
    t = (m - mu0) / se
    return {"n": len(x), "effect": float(m), "se": se, "t": t, "p": _p(t, df, alternative), "df": df}


def auto_block(x):
    """Mean block length for the stationary bootstrap (Politis-White rule with an AR(1) fit). At least 1, at most n/5."""
    x = np.asarray(x, float) - np.mean(x); n = len(x); r = float(np.clip((x[1:] @ x[:-1]) / (x @ x), -0.97, 0.97))
    return float(np.clip(((2 * r / (1 - r * r)) ** 2 * n) ** (1 / 3), 1, max(1, n / 5)))


def block_index(n, block, reps, rng):
    """Stationary bootstrap (Politis-Romano) row numbers, shape (reps, n)."""
    new = rng.random((reps, n)) < 1 / block; new[:, 0] = True
    pos = np.arange(n); start = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(rng.integers(0, n, (reps, n)), start, 1) + pos - start) % n


def _slope(y, x):
    """Slope of y on x and its EWC standard error, for each row of (reps, n) arrays."""
    n = y.shape[-1]; B = max(4, int(0.41 * n ** (2 / 3))); xc = x - x.mean(-1, keepdims=True); s2 = (xc * xc).sum(-1)
    b = (xc * y).sum(-1) / s2; u = xc * (y - y.mean(-1, keepdims=True) - b[..., None] * xc)
    return b, np.sqrt(n * ((u @ _waves(n, B).T) ** 2).mean(-1)) / s2


def _mean(x):
    n = x.shape[-1]; B = max(4, int(0.41 * n ** (2 / 3))); m = x.mean(-1)
    return m, np.sqrt((((x - m[..., None]) @ _waves(n, B).T) ** 2).mean(-1) / n)


def _boot(stat, data, mu0, alternative, block, reps, seed):
    """Studentized block bootstrap: the t-value is compared with t-values of resampled blocks, centred on the estimate.
    (Comparing plain means instead rejected 9-10% of true nulls at a nominal 5% in our own calibration.)"""
    n = data[0].shape[0]; e, se = stat(*data); t = float((e - mu0) / se)
    I = block_index(n, block, reps, np.random.default_rng(seed)); eb, sb = stat(*[d[I] for d in data]); tb = (eb - e) / sb
    k = {"greater": tb >= t, "less": tb <= t, "two-sided": np.abs(tb) >= abs(t)}[alternative].sum()
    q = np.quantile(np.abs(tb), 0.90)                           # p is never 0: 1999 draws cannot prove p < 0.0005
    return {"n": n, "effect": float(e), "se": float(se), "t": t, "p": float((1 + k) / (1 + reps)),
            "lo90": float(e - q * se), "hi90": float(e + q * se), "block": block}


def boot_mean(x, mu0=0.0, alternative="two-sided", block=None, reps=1999, seed=0):
    x, = _clean(x); _must_vary(x)
    if len(x) < 8: raise ValueError(f"only {len(x)} observations: too few for a robust test")
    return _boot(_mean, (x,), mu0, alternative, block or auto_block(x), reps, seed)


def boot_regression(y, x, alternative="two-sided", block=None, reps=1999, seed=0):
    """Slope of y on ONE predictor x; rows (y, x) are resampled together in blocks."""
    y, x = _clean(y, x); _must_vary(y, "y"); _must_vary(x, "the predictor")
    if len(x) < 8: raise ValueError(f"only {len(x)} observations: too few for a robust test")
    k = np.polyfit(x - x.mean(), y, 1); _must_vary(y - np.polyval(k, x - x.mean()), "the residual (perfect fit)", np.abs(y).max())
    if block is None:
        xc = x - x.mean(); b = xc @ y / (xc @ xc); block = auto_block(xc * (y - y.mean() - b * xc))
    return _boot(_slope, (y, x), 0.0, alternative, block, reps, seed)


# ------------------------------------------------------------------ 2. many tests
def benjamini_yekutieli(p, m=None):
    """BY adjusted p-values: rejecting where q <= 0.05 keeps the false-discovery rate <= 5% under ANY dependence.
    m = number of tests that were run, if more than len(p); the missing ones count as p = 1."""
    p = np.asarray(p, float); m = int(m or len(p))
    if m < len(p): raise ValueError("m is smaller than the number of p-values")
    if not len(p): return p
    if not np.all((p >= 0) & (p <= 1)): raise ValueError("p-values must lie in [0, 1]")
    c = np.log(m) + EULER + 1 / (2 * m) if m > 10 ** 6 else (1 / np.arange(1, m + 1)).sum()
    o = np.argsort(p); q = p[o] * m * c / np.arange(1, len(p) + 1)
    out = np.empty(len(p)); out[o] = np.minimum(np.minimum.accumulate(q[::-1])[::-1], 1)
    return out


def expected_max_z(m):
    """Average best z-score among m independent tests with NO effect (Bailey & Lopez de Prado): what luck alone delivers."""
    return 0.0 if m <= 1 else float((1 - EULER) * st.norm.isf(1 / m) + EULER * st.norm.isf(1 / (m * math.e)))


def max_z_threshold(m, alpha=0.05):
    """One-sided z that the best of m no-effect tests stays below with probability 1 - alpha."""
    return float(st.norm.isf(-math.expm1(math.log1p(-alpha) / max(m, 1))))


def deflated_p(p, m):
    """Chance that the best of m independent no-effect tests has a p-value this small (Sidak)."""
    p = np.asarray(p, float)
    with np.errstate(divide="ignore"): return -np.expm1(m * np.log1p(-p))


def correct_ledger(ledger, q=0.05):
    """All finished trials with q_by and p_deflated. m = every test ever counted (open, failed and legacy ones too).
    `discovery` needs q_by <= q, `beats_luck` the stricter p_deflated <= q. Both are recomputed as the ledger grows."""
    m = ledger.count()["total"]; T = ledger.trials(); T = T[(T.status == "done") & T.p.notna()].copy()
    T["m"] = m; T["q_by"] = benjamini_yekutieli(T.p.values, m) if len(T) else []
    T["p_deflated"] = deflated_p(T.p.values, m) if len(T) else []
    T["discovery"] = T.q_by <= q; T["beats_luck"] = T.p_deflated <= q
    return T.sort_values("p").reset_index(drop=True)


# ------------------------------------------------------------------ 3. power
def power_at(effect, se, alpha=0.05, two_sided=True):
    """Chance to detect a true effect of this size (normal approximation; robust tests on short series have a bit less)."""
    z = st.norm.isf(alpha / 2 if two_sided else alpha); d = abs(effect) / se
    return float(st.norm.sf(z - d) + (st.norm.cdf(-z - d) if two_sided else 0))


def mde(se, alpha=0.05, power=0.8, two_sided=True):
    """Smallest true effect found with this power. If it is larger than any plausible effect, do not run the test.
    With m tests use alpha / m. For a new sample size: se_new = se_old * sqrt(n_old / n_new)."""
    return float(se * (st.norm.isf(alpha / 2 if two_sided else alpha) + st.norm.isf(1 - power)))


# ------------------------------------------------------------------ 4. calibration
def ar1(n, phi, rng, sd=1.0):
    """Autocorrelated noise with mean 0 and standard deviation sd."""
    from scipy.signal import lfilter
    e = rng.standard_normal(n + 200) * sd * math.sqrt(1 - phi * phi)
    return lfilter([1], [1, -phi], e)[200:]


def calibrate(test, make_data, worlds=1000, alpha=0.05, seed=0):
    """test(data) -> p-value; make_data(rng) -> data. With no effect planted the result is the false-positive rate (should
    be near alpha), with an effect planted it is the power. mc_se = simulation error of that rate."""
    rng = np.random.default_rng(seed); p = np.array([test(make_data(rng)) for _ in range(worlds)]); r = float((p <= alpha).mean())
    return {"rate": r, "mc_se": math.sqrt(max(r * (1 - r), 1 / worlds) / worlds), "worlds": worlds, "alpha": alpha}
