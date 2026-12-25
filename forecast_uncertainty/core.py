import math
from dataclasses import dataclass
from typing import Iterable


def validate(values: Iterable[float]) -> list[float]:
    series = [float(v) for v in values]
    if not series or not all(math.isfinite(v) for v in series):
        raise ValueError("Series must be nonempty and contain only finite observations.")
    return series


def conformal_radius(scores: list[float], alpha: float) -> float:
    if not 0 < alpha < 1 or not scores or not all(math.isfinite(s) and s >= 0 for s in scores):
        raise ValueError("Invalid alpha or scores.")
    rank = math.ceil((len(scores) + 1) * (1 - alpha))
    if rank > len(scores):
        raise ValueError("Calibration set too small for the requested finite interval.")
    return sorted(scores)[rank - 1]


def empirical_radius(scores: list[float], alpha: float) -> float:
    return sorted(scores)[math.ceil(len(scores) * (1 - alpha)) - 1]


@dataclass(frozen=True)
class Prediction:
    origin: int
    actual: float
    point: float
    lower: float
    upper: float


def mase_scale(training: list[float], lag: int) -> float:
    if not 0 < lag < len(training):
        raise ValueError("Lag must be smaller than training length.")
    return sum(abs(training[i] - training[i - lag]) for i in range(lag, len(training))) / (len(training) - lag)


def metrics(rows: list[Prediction], *, alpha: float, scale: float) -> dict:
    if not rows or not 0 < alpha < 1 or not math.isfinite(scale) or scale < 0:
        raise ValueError("Invalid evaluation inputs.")
    width = score = error = covered = 0.0
    for r in rows:
        if not all(math.isfinite(v) for v in (r.actual, r.point, r.lower, r.upper)) or r.lower > r.upper:
            raise ValueError("Invalid prediction interval.")
        w = r.upper - r.lower
        width += w
        score += w + 2 / alpha * (max(0., r.lower - r.actual) + max(0., r.actual - r.upper))
        error += abs(r.actual - r.point)
        covered += r.lower <= r.actual <= r.upper
    n = len(rows)
    mae = error / n
    return {"n": n, "coverage": covered / n, "coverage_error": abs(covered / n - (1-alpha)),
            "mean_width": width / n, "interval_score": score / n,
            "mae": mae, "mase": mae / scale if scale > 0 else None}


def evaluate(values: Iterable[float], *, train_end: int, test_start: int, window: int,
             alpha: float, lag: int, shift_at: int | None = None,
             points: dict[int, float] | None = None) -> dict:
    """At t, issue intervals using only y[:t] and errors observed strictly before t.

    Optional externally generated points must be independently audited to ensure prefix-only
    forecasting; the caller owns that guarantee. The default seasonal-naive forecast is causal.
    """
    y = validate(values)
    if not 0 < lag < train_end < test_start < len(y) or not 0 < window <= test_start-train_end:
        raise ValueError("Invalid chronological boundaries or rolling window.")
    def center(t: int) -> float:
        p = y[t-lag] if points is None else float(points[t])
        if not math.isfinite(p):
            raise ValueError("Non-finite point forecast.")
        return p
    calibration = [abs(y[t] - center(t)) for t in range(train_end, test_start)]
    fixed = conformal_radius(calibration, alpha)
    empirical = empirical_radius(calibration, alpha)
    history = calibration.copy()
    rows = {"fixed_empirical": [], "fixed_conformal": [], "rolling_conformal": []}
    for t in range(test_start, len(y)):
        p = center(t)
        for method, radius in (("fixed_empirical", empirical), ("fixed_conformal", fixed),
                               ("rolling_conformal", conformal_radius(history[-window:], alpha))):
            rows[method].append(Prediction(t, y[t], p, p-radius, p+radius))
        history.append(abs(y[t]-p))
    scale = mase_scale(y[:train_end], lag)
    summaries = {}
    for k, rs in rows.items():
        s = {"overall": metrics(rs, alpha=alpha, scale=scale)}
        if shift_at is not None:
            for name, subset in (("pre_shift", [r for r in rs if r.origin < shift_at]),
                                 ("post_shift", [r for r in rs if r.origin >= shift_at])):
                if subset:
                    s[name] = metrics(subset, alpha=alpha, scale=scale)
        summaries[k] = s
    return {"summaries": summaries, "rows": rows, "mase_scale": scale}
