"""Retrain the A-Z (static) model.   pip install scikit-learn   then   python training/train_letters.py"""
import sys
from pathlib import Path

import numpy as np
from sklearn.neural_network import MLPClassifier

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from asl.letters import LetterModel, features, normalise  # noqa: E402

DATA = ROOT / "training" / "data"
rng = np.random.default_rng(0)


def session(name):
    d = np.load(DATA / f"{name}.npz")
    p = d["landmarks"][:, :, :2].astype(float)
    p[:, :, 0] *= 4 / 3  # webcam frames assumed 4:3
    return normalise(p, d["is_left_hand"]), d["letters"]


def second_signer():
    d = np.load(DATA / "second_signer.npz")
    keep = ~np.isin(d["letters"], ["J", "Z"])
    x = normalise(d["points"][keep].astype(float), np.zeros(keep.sum(), bool))
    y = d["letters"][keep]
    held = np.zeros(len(y), bool)  # last 30 % of each letter's recording is never trained on
    for c in set(y):
        i = np.where(y == c)[0]
        held[i[int(0.7 * len(i)):]] = True
    return x, y, held


def augment(x, y, copies=3):
    out = [x]
    for _ in range(copies):
        p = x.reshape(-1, 21, 2)
        t = rng.normal(0, 0.2, len(p))
        c, s = np.cos(t), np.sin(t)
        r = np.stack([np.stack([c, -s], 1), np.stack([s, c], 1)], 1)
        q = np.einsum("nij,nkj->nki", r, p)
        q = q * rng.uniform(0.85, 1.18, (len(p), 1, 2)) + rng.normal(0, 0.03, q.shape)
        q -= q[:, :1]
        out.append(q.reshape(len(p), -1))
    return np.vstack(out), np.tile(y, copies + 1)


def main():
    train = [session(n) for n in ("train1", "train2", "val1")]
    x2, y2, held = second_signer()
    x = np.vstack([a for a, _ in train] + [x2[~held]])
    y = np.concatenate([b for _, b in train] + [y2[~held]])
    x, y = augment(x, y)
    f = features(x)
    mu, sd = f.mean(0), f.std(0) + 1e-6
    weights = {"mu": mu, "sd": sd}
    for m in range(3):
        net = MLPClassifier((256, 128), alpha=1e-2, batch_size=256, max_iter=25, random_state=m)
        net.fit((f - mu) / sd, y)
        weights["labels"] = net.classes_.astype(str)
        for i, (w, b) in enumerate(zip(net.coefs_, net.intercepts_)):
            weights[f"m{m}_w{i}"], weights[f"m{m}_b{i}"] = w.astype("float32"), b.astype("float32")
        print(f"network {m + 1}/3 trained", flush=True)
    np.savez_compressed(ROOT / "models" / "letters.npz", **weights)
    evaluate()


def evaluate():
    model = LetterModel(ROOT / "models" / "letters.npz")
    labels = np.array(model.labels)
    xt, yt = session("test1")
    x2, y2, held = second_signer()
    for name, a, b in (("Main signer, separate test session", xt, yt),
                       ("Second signer, held-out frames", x2[held], y2[held])):
        pred = labels[model.probabilities(a).argmax(1)]
        print(f"{name}: {100 * (pred == b).mean():.1f}% of {len(b)} frames")


if __name__ == "__main__":
    evaluate() if "--eval" in sys.argv else main()
