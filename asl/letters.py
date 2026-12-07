"""Static fingerspelling (24 letters, all except J and Z) from 21 hand landmarks. Pure numpy."""
import numpy as np

PAIRS = np.triu_indices(21, 1)


def normalise(points, left):
    """points: (N, 21, 2) in pixel-proportional units -> (N, 42), wrist-centred, palm-length scaled, right-hand form."""
    p = points - points[:, :1]
    p = p / (np.linalg.norm(p[:, 9], axis=1)[:, None, None] + 1e-6)
    p[left, :, 0] *= -1
    return p.reshape(len(p), -1)


def features(flat):
    """Rotation-normalised shape + orientation + raw shape + all point-to-point distances."""
    p = flat.reshape(-1, 21, 2)
    angle = np.arctan2(p[:, 9, 0], -p[:, 9, 1])
    c, s = np.cos(-angle), np.sin(-angle)
    rot = np.stack([np.stack([c, -s], 1), np.stack([s, c], 1)], 1)
    turned = np.einsum("nij,nkj->nki", rot, p).reshape(len(p), -1)
    dist = np.linalg.norm(p[:, PAIRS[0]] - p[:, PAIRS[1]], axis=2)
    return np.hstack([turned, np.sin(angle)[:, None], np.cos(angle)[:, None], flat, dist])


class LetterModel:
    def __init__(self, path):
        w = np.load(path)
        self.mu, self.sd = w["mu"], w["sd"]
        self.labels = [str(x) for x in w["labels"]]
        self.nets = [[(w[f"m{m}_w{i}"], w[f"m{m}_b{i}"]) for i in range(3)] for m in range(3)]

    def probabilities(self, flat):
        x = (features(flat) - self.mu) / self.sd
        total = 0
        for layers in self.nets:
            h = x
            for weight, bias in layers[:-1]:
                h = np.maximum(h @ weight + bias, 0)
            z = h @ layers[-1][0] + layers[-1][1]
            e = np.exp(z - z.max(1, keepdims=True))
            total = total + e / e.sum(1, keepdims=True)
        return total / len(self.nets)

    def predict(self, hand, left, width, height):
        """hand: (21, 2+) MediaPipe normalised coords from an un-mirrored frame."""
        p = np.array(hand, float)[None, :, :2]
        p[:, :, 0] *= width / height
        probs = self.probabilities(normalise(p, np.array([left])))[0]
        order = probs.argsort()[::-1][:3]
        return [(self.labels[i], float(probs[i])) for i in order]
