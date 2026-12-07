"""Recognise one isolated word sign from a clip of MediaPipe Holistic landmarks.

  * Nine words: pretrained model models/words.tflite (MIT, trained on 250 Google ISLR signs)
  * HELP, COME, STOP: hand-movement rules in rules.py (experimental)
"""
import json
import threading
from pathlib import Path

import numpy as np
from ai_edge_litert.interpreter import Interpreter

from . import rules
from .islr_preprocess import prepare_input

MODEL_WORDS = {"hello": "HELLO", "bye": "GOODBYE", "thankyou": "THANK YOU", "please": "PLEASE", "yes": "YES",
               "no": "NO", "water": "WATER", "where": "WHERE", "go": "GO"}
RULE_WORDS = ["HELP", "COME", "STOP"]
ALL_WORDS = ["HELLO", "GOODBYE", "THANK YOU", "PLEASE", "YES", "NO", "HELP", "WATER", "WHERE", "COME", "GO", "STOP"]
LHAND, RHAND = 468, 522


class WordRecogniser:
    def __init__(self, folder):
        folder = Path(folder)
        self.index = json.loads((folder / "word_labels.json").read_text())
        self.net = Interpreter(model_path=str(folder / "words.tflite"))
        self.net.allocate_tensors()
        self.inp = self.net.get_input_details()[0]
        self.out = self.net.get_output_details()[0]["index"]
        self.lock = threading.Lock()

    def probabilities(self, clip):
        """-> {word: probability among all 250 signs the model knows}."""
        x = prepare_input(clip, self.inp["shape"][1])
        if x is None:
            return {}
        with self.lock:
            self.net.set_tensor(self.inp["index"], x)
            self.net.invoke()
            z = self.net.get_tensor(self.out)[0]
        p = np.exp(z - z.max())
        p /= p.sum()
        return {ours: float(p[self.index[theirs]]) for theirs, ours in MODEL_WORDS.items()}

    def predict(self, clip, aspect=4 / 3):
        """clip: (T, 543, 3) float array with NaN where nothing was detected."""
        hands = ~np.isnan(clip[:, LHAND, 0]) | ~np.isnan(clip[:, RHAND, 0])
        if len(clip) < 6 or hands.sum() < 4:
            return _answer(None, 0.0, [], "No clear hand movement seen")
        return decide(self.probabilities(clip), rules.match(clip, aspect))


def _answer(word, confidence, alternatives, reason="", method=None):
    return {"word": word, "confidence": round(confidence, 3), "alternatives": alternatives,
            "reason": reason, "method": method}


def decide(scores, rule_word):
    """Order of trust: a confident model, then a movement rule, then a clear but weaker model guess.
    The thresholds were chosen by hand."""
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    alternatives = [{"word": w, "confidence": round(p, 3)} for w, p in ranked[:3]]
    best, p = ranked[0] if ranked else (None, 0.0)
    if p >= 0.45:
        return _answer(best, p, alternatives, method="model")
    if rule_word:
        return _answer(rule_word, 0.0, alternatives, method="rule")
    if p >= 0.2 and p >= 0.7 * sum(scores.values()):
        return _answer(best, p, alternatives, method="model")
    return _answer(None, 0.0, alternatives, "Not sure. Tap a suggestion or sign again")
