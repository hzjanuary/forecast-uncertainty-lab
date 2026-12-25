"""Original deterministic synthetic series; no external records or weights."""
import math
import random

CONDITIONS = ("stationary", "variance_jump", "level_jump", "drift_and_outliers")


def series(seed: int, condition: str, length: int, shift_at: int, period: int) -> list[float]:
    if condition not in CONDITIONS or not 0 < shift_at < length or period < 1:
        raise ValueError("Invalid synthetic scenario.")
    rng = random.Random(seed)
    phase = rng.uniform(-math.pi, math.pi)
    y = []
    for t in range(length):
        post = t >= shift_at
        step = t-shift_at
        sigma = 0.7 if not (post and condition == "variance_jump") else 2.8
        level = 7.0 if post and condition == "level_jump" else 0.0
        drift = .055 * step if post and condition == "drift_and_outliers" else 0.0
        outlier = (rng.choice((-1,1)) * 8.0 if post and condition == "drift_and_outliers" and t % 17 == 0 else 0.0)
        y.append(20 + 3 * math.sin(t * 2 * math.pi / period + phase) + level + drift + rng.gauss(0, sigma) + outlier)
    return y
