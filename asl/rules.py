"""HELP, COME and STOP, recognised by hand-movement rules (EXPERIMENTAL, no trained model).

HELP: a fist (thumb up) resting on a flat palm, both hands rise together.
STOP: one flat hand chops down onto the other flat palm.
COME: index finger(s) up, then beckon: curl, or (two hands) pull both down toward the body.

All distances are measured in palm lengths so they do not depend on distance from the camera.
The thresholds are plain numbers below; change them if your signing is missed or over-detected."""
import numpy as np

HANDS = (468, 522)  # left, right in the 543-point layout


def _hand(points, aspect):
    if np.isnan(points[0, 0]):
        return None
    p = np.nan_to_num(points * np.array([aspect, 1.0, aspect]))
    ext = [np.linalg.norm(p[t] - p[0]) / max(np.linalg.norm(p[t - 2] - p[0]), 1e-6) for t in (8, 12, 16, 20)]
    axis = p[9, :2] - p[0, :2]
    return {"centre": p[[0, 5, 9, 13, 17], :2].mean(0), "tip": p[8, :2], "palm": np.linalg.norm(p[9] - p[0]),
            "ext": ext, "open": sum(e > 1.12 for e in ext), "flatness": abs(axis[0]) / (np.linalg.norm(axis) + 1e-6)}


def _index_only(h):
    return h["ext"][0] > 1.15 and all(e < 1.05 for e in h["ext"][1:])


def _pairs(frames, a, b):
    return [(t, f[a], f[b]) for t, f in enumerate(frames) if f[a] and f[b]]


def _help(frames, palm):
    for a, b in ((0, 1), (1, 0)):  # a = fist, b = flat palm
        near = [(x, y) for _, x, y in _pairs(frames, a, b)
                if np.linalg.norm(x["centre"] - y["centre"]) < 1.8 * palm]
        if len(near) < 5:
            continue
        fist = np.mean([x["open"] <= 1 for x, _ in near])
        flat = np.mean([y["open"] >= 3 and y["flatness"] > 0.6 for _, y in near])
        if fist < 0.7 or flat < 0.6:
            continue
        rise = []
        for k in (0, 1):
            ys = np.array([pair[k]["centre"][1] for pair in near])
            rise.append((ys[:3].mean() - ys.min()) / palm)
        if min(rise) > 0.5:
            return True
    return False


def _stop(frames, palm):
    for a, b in ((0, 1), (1, 0)):  # a = chopping hand, b = base palm
        both = _pairs(frames, a, b)
        if len(both) < 4:
            continue
        base = np.median([y["centre"] for _, _, y in both], axis=0)
        base_open = np.mean([y["open"] >= 3 for _, _, y in both])
        track = [(t, f[a]) for t, f in enumerate(frames) if f[a]]
        high = [t for t, x in track if base[1] - x["centre"][1] > 1.5 * palm and x["open"] >= 3]
        if base_open < 0.6 or len(high) < 3:
            continue
        landed = [x for t, x in track if t > high[0] and np.linalg.norm(x["centre"] - base) < 1.5 * palm]
        if len(landed) >= 4 and np.mean([x["open"] >= 3 for x in landed]) > 0.5:
            return True
    return False


def _come(frames, palm):
    two_hands = 0
    for side in (0, 1):
        track = [f[side] for f in frames if f[side]]
        start = [i for i, h in enumerate(track) if _index_only(h)]
        if len(start) < 5:
            continue
        after = track[start[2]:]
        curls = sum(1 for p, q in zip(after, after[1:]) if p["ext"][0] >= 1.12 > q["ext"][0])
        still = np.ptp([h["centre"][0] for h in after]) < 2.0 * palm
        if curls >= 2 and still:  # repeated beckoning with one hand
            return True
        top = min(track[i]["tip"][1] for i in start)
        if max(h["tip"][1] for h in track[start[-1]:]) - top > 1.5 * palm:
            two_hands += 1
    return two_hands == 2


def match(clip, aspect=4 / 3):
    """clip: (T, 543, 3) -> 'HELP', 'STOP', 'COME' or None."""
    frames = [[_hand(frame[s:s + 21], aspect) for s in HANDS] for frame in clip]
    palms = [h["palm"] for f in frames for h in f if h]
    if len(clip) < 8 or not palms:
        return None
    palm = float(np.median(palms))
    for word, rule in (("HELP", _help), ("STOP", _stop), ("COME", _come)):
        if rule(frames, palm):
            return word
    return None
