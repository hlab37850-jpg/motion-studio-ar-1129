"""Timeline: easings, real spring physics, keyframe tracks, stagger/sequence helpers.
All functions are pure (no randomness, no global state) so rendering stays deterministic."""
from __future__ import annotations
import math
from typing import Callable, Iterable, Sequence, Union


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


def linear(t): return clamp(t)
def ease_out_cubic(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_in_cubic(t): t = clamp(t); return t ** 3
def ease_in_out_cubic(t): t = clamp(t); return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
def ease_out_expo(t): t = clamp(t); return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)
def ease_in_out_expo(t):
    t = clamp(t)
    if t in (0.0, 1.0): return t
    return 2 ** (20 * t - 10) / 2 if t < 0.5 else (2 - 2 ** (-20 * t + 10)) / 2
def ease_out_back(t, s=1.70158): t = clamp(t); c = s + 1; return 1 + c * (t - 1) ** 3 + s * (t - 1) ** 2
def ease_out_elastic(t):
    t = clamp(t)
    if t in (0.0, 1.0): return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1


EASINGS = {
    "linear": linear, "out_cubic": ease_out_cubic, "in_cubic": ease_in_cubic,
    "in_out_cubic": ease_in_out_cubic, "out_expo": ease_out_expo,
    "in_out_expo": ease_in_out_expo, "out_back": ease_out_back, "out_elastic": ease_out_elastic,
}


def spring(t: float, stiffness: float = 180.0, damping: float = 15.0, mass: float = 1.0) -> float:
    """Analytic step response of a damped spring (0 -> 1), v0 = 0. Real physics:
    m x'' + c x' + k (x - 1) = 0. Under-damped springs overshoot past 1 and settle."""
    if t <= 0:
        return 0.0
    w0 = math.sqrt(stiffness / mass)
    zeta = damping / (2 * math.sqrt(stiffness * mass))
    if zeta < 1 - 1e-9:
        wd = w0 * math.sqrt(1 - zeta * zeta)
        return 1 - math.exp(-zeta * w0 * t) * (math.cos(wd * t) + zeta * w0 / wd * math.sin(wd * t))
    if zeta <= 1 + 1e-9:
        return 1 - math.exp(-w0 * t) * (1 + w0 * t)
    s = math.sqrt(zeta * zeta - 1)
    r1, r2 = -w0 * (zeta - s), -w0 * (zeta + s)
    return 1 - (r2 * math.exp(r1 * t) - r1 * math.exp(r2 * t)) / (r2 - r1)


Easing = Union[str, Callable[[float], float]]


def _ease(e: Easing) -> Callable[[float], float]:
    return EASINGS[e] if isinstance(e, str) else e


class Track:
    """Keyframed scalar: Track([(t0, v0), (t1, v1, 'out_back'), ...]). The easing on a
    keyframe shapes the segment that ENDS at it. Clamped outside the range."""

    def __init__(self, keyframes: Sequence[tuple]):
        kfs = sorted(keyframes, key=lambda k: k[0])
        if not kfs:
            raise ValueError("Track needs at least one keyframe")
        self.kfs = [(k[0], k[1], k[2] if len(k) > 2 else "out_cubic") for k in kfs]

    def __call__(self, t: float) -> float:
        k = self.kfs
        if t <= k[0][0]: return k[0][1]
        if t >= k[-1][0]: return k[-1][1]
        for (t0, v0, _), (t1, v1, e) in zip(k, k[1:]):
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
                return v0 + (v1 - v0) * _ease(e)(u)
        return k[-1][1]


def stagger(n: int, step: float, start: float = 0.0) -> list[float]:
    return [start + i * step for i in range(n)]


def sequence(durations: Iterable[float], gap: float = 0.0, start: float = 0.0) -> list[float]:
    out, t = [], start
    for d in durations:
        out.append(t); t += d + gap
    return out


def parallel(n: int, start: float = 0.0) -> list[float]:
    return [start] * n
