"""J and Z are movements. They are recognised by rules (hand shape + path of one fingertip), not by a trained model."""
import numpy as np

N = 32


def finger_shape(hand, width, height):
    """-> 'J' (only little finger up, as in I), 'Z' (only index up) or None."""
    p = np.array(hand, float)[:, :2]
    p[:, 0] *= width / height
    def extended(tip, pip):
        return np.linalg.norm(p[tip] - p[0]) > 1.15 * np.linalg.norm(p[pip] - p[0])
    index, middle, ring, little = (extended(t, t - 2) for t in (8, 12, 16, 20))
    if little and not (index or middle or ring):
        return "J"
    if index and not (middle or ring or little):
        return "Z"
    return None


def _resample(path):
    path = np.asarray(path, float)
    step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    at = np.linspace(0, step[-1], N)
    return np.stack([np.interp(at, step, path[:, 0]), np.interp(at, step, path[:, 1])], 1)


def _unit(path):
    p = _resample(path)
    p = p - p.mean(0)
    return p / max(np.ptp(p, axis=0).max(), 1e-6)


def _templates():
    hook = [(np.cos(a) * 0.3 - 0.3, np.sin(a) * 0.3 + 0.7) for a in np.linspace(0, np.pi, 10)]
    j = [(0, 0), (0, 0.35)] + hook
    z = [(0, 0), (1, 0), (0, 0.9), (1, 0.9)]
    flip = lambda t: [(-x, y) for x, y in t]
    return {"J": [_unit(j), _unit(flip(j))], "Z": [_unit(z), _unit(flip(z))]}


TEMPLATES = _templates()


def classify(shape, path, palm):
    """path: fingertip positions in aspect-corrected units; palm: wrist-to-knuckle length in the same units."""
    if shape not in TEMPLATES or len(path) < 8 or palm <= 0:
        return None
    path = np.asarray(path, float)
    length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    if length < (2.0 if shape == "Z" else 1.2) * palm or np.ptp(path, axis=0).max() < 0.6 * palm:
        return None
    unit = _unit(path)
    error = min(np.linalg.norm(unit - t, axis=1).mean() for t in TEMPLATES[shape])
    if error > 0.17:
        return None
    return {"letter": shape, "confidence": round(float(1 - error / 0.34), 3)}
