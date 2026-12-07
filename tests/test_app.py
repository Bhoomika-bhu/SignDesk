"""Offline checks (no camera):  python tests/test_app.py"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import app                                       # noqa: E402
from asl import motion, rules, sentence                   # noqa: E402
from asl.letters import LetterModel, normalise            # noqa: E402


def test_letter_model():
    d = np.load(ROOT / "training" / "data" / "test1.npz")
    p = d["landmarks"][::10, :, :2].astype(float)
    p[:, :, 0] *= 4 / 3
    model = LetterModel(ROOT / "models" / "letters.npz")
    pred = np.array(model.labels)[model.probabilities(normalise(p, d["is_left_hand"][::10])).argmax(1)]
    assert (pred == d["letters"][::10]).mean() > 0.95


def test_j_and_z_paths():
    t = np.linspace(0, 1, 10)[:, None]
    line = lambda a, b: np.array(a) + t * (np.array(b) - np.array(a))
    z = np.vstack([line((0, 0), (3, 0)), line((3, 0), (0, 3)), line((0, 3), (3, 3))])
    assert motion.classify("Z", z, 1.0)["letter"] == "Z"
    assert motion.classify("Z", line((0, 0), (3, 0)), 1.0) is None       # a plain swipe is not Z
    hook = [(np.cos(a) - 1, np.sin(a) + 2) for a in np.linspace(0, np.pi, 12)]
    assert motion.classify("J", np.vstack([line((0, 0), (0, 2)), hook]), 1.0)["letter"] == "J"
    assert motion.classify("J", line((0, 0), (0, 3)), 1.0) is None


def _hand(wrist, fingers_up, direction=(0.0, -1.0)):
    """Synthetic hand: 21 points, each finger either straight or curled."""
    d = np.array(direction)
    side = np.array([-d[1], d[0]])
    pts = np.zeros((21, 3))
    pts[0, :2] = wrist
    for f, base in enumerate((1, 5, 9, 13, 17)):
        reach = (0.6, 1.0, 1.4, 1.8) if (base == 1 or fingers_up) else (1.0, 1.3, 1.0, 0.8)
        for k, r in enumerate(reach):
            pts[base + k, :2] = np.array(wrist) + 0.08 * (r * d + (f - 2) * 0.2 * side)
    return pts


def test_help_stop_rules():
    clip = np.full((20, 543, 3), np.nan)
    for t in range(20):                       # HELP: fist on flat palm, both rise
        y = 0.8 - 0.01 * t
        clip[t, 468:489] = _hand((0.40, y), True, (1.0, 0.0))
        clip[t, 522:543] = _hand((0.48, y), False)
    assert rules.match(clip) == "HELP"
    for t in range(20):                       # STOP: flat hand comes down onto flat palm
        clip[t, 468:489] = _hand((0.40, 0.7), True, (1.0, 0.0))
        clip[t, 522:543] = _hand((0.46, min(0.68, 0.35 + 0.03 * t)), True, (0.2, -0.98))
    assert rules.match(clip) == "STOP"
    assert rules.match(np.full((20, 543, 3), np.nan)) is None


def test_sentences():
    sign = lambda *w: [{"kind": "sign", "text": x} for x in w]
    assert sentence.build(sign("HELLO", "WHERE", "WATER", "THANK YOU")) == "Hello! Where can I get water? Thank you."
    assert sentence.build(sign("PLEASE", "HELP")) == "Please help me."
    assert sentence.build(sign("NO", "THANK YOU")) == "No, thank you."
    assert sentence.build(sign("WHERE") + [{"kind": "spelled", "text": "ATM"}]) == "Where is ATM?"
    assert sentence.build([]) == ""


def test_api():
    c = app.test_client()
    assert c.get("/").status_code == 200
    assert len(c.get("/api/info").get_json()["words"]) == 12
    assert c.post("/api/word", json={"frames": [{}] * 10}).get_json()["word"] is None
    assert c.post("/api/letter", json={"hand": [[0, 0]], "left": False, "width": 4, "height": 3}).status_code == 400


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
    print("All checks passed.")
