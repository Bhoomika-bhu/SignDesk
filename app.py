"""SignDesk: sign-language help desk. Run with  python app.py  and open http://localhost:5000"""
import argparse
from pathlib import Path

import numpy as np
from flask import Flask, jsonify, request, send_from_directory

from asl import motion, sentence
from asl.letters import LetterModel
from asl.words import ALL_WORDS, RULE_WORDS, WordRecogniser

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=str(ROOT / "static"), static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
letters = LetterModel(ROOT / "models" / "letters.npz")
words = WordRecogniser(ROOT / "models")
PARTS = (("face", 0, 468), ("left", 468, 21), ("pose", 489, 33), ("right", 522, 21))


def to_clip(frames):
    clip = np.full((len(frames), 543, 3), np.nan, np.float32)
    for t, frame in enumerate(frames):
        for name, start, count in PARTS:
            if frame.get(name):
                clip[t, start:start + count] = np.asarray(frame[name], np.float32)[:count]
    return clip


@app.errorhandler(KeyError)
@app.errorhandler(ValueError)
@app.errorhandler(TypeError)
@app.errorhandler(IndexError)
@app.errorhandler(ZeroDivisionError)
def bad_request(error):
    return jsonify(error=f"Bad request: {error}"), 400


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/info")
def info():
    return jsonify(words=ALL_WORDS, experimental=RULE_WORDS + ["J", "Z"])


@app.post("/api/letter")
def letter():
    d = request.get_json()
    hand = np.asarray(d["hand"], float)
    if hand.shape[0] != 21:
        raise ValueError("a hand has 21 points")
    top = letters.predict(hand, bool(d["left"]), d["width"], d["height"])
    return jsonify(letter=top[0][0], confidence=top[0][1], top=top,
                   shape=motion.finger_shape(hand, d["width"], d["height"]))


@app.post("/api/motion")
def moving_letter():
    d = request.get_json()
    return jsonify(result=motion.classify(d["shape"], d["path"], float(d["palm"])))


@app.post("/api/word")
def word():
    d = request.get_json()
    frames = d["frames"]
    if not 1 <= len(frames) <= 300:
        raise ValueError("send between 1 and 300 frames")
    return jsonify(words.predict(to_clip(frames), float(d.get("width", 4)) / float(d.get("height", 3))))


@app.post("/api/sentence")
def make_sentence():
    return jsonify(sentence=sentence.build(request.get_json()["items"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    print(f"SignDesk is running. Open  http://localhost:{args.port}  in Chrome or Edge.")
    app.run(host="127.0.0.1", port=args.port, threaded=True)
