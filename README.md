# SignDesk: AI sign language to text help desk

A reception-counter app for hotels, hospitals and banks. A Deaf or hard-of-hearing visitor signs to the webcam,
the app turns the signs into English text, and staff reply with large on-screen text.

## Run it

You need **Python 3.10 to 3.13**, a webcam, and Chrome or Edge. Internet is needed only the first time (setup downloads Python packages and about 40 MB of tracking files).

* **Windows:** unzip, then double-click `run.bat`. (When installing Python, tick "Add python.exe to PATH".)
* **macOS / Linux:** `bash run.sh`

Open http://localhost:5000, click **Start camera** and allow access. Close the black window to stop.

## What it recognises

| Signs | Method | Status |
|---|---|---|
| A-Z except J, Z (24) | model trained for this project | main feature |
| J, Z | fingertip path rules | experimental |
| HELLO, GOODBYE, THANK YOU, PLEASE, YES, NO, WATER, WHERE, GO | pretrained model (third party) | main feature |
| HELP, COME, STOP | two-hand / finger movement rules | experimental |

## How to sign

* Sit so your **face, shoulders and hands** are visible, with light in front of you.
* **Word signs:** raise hands, make one sign, lower hands out of view. Or hold the Space key while signing.
* **Spelling:** hold each letter about a second. Lower your hand to finish the word. For a double letter, shift the hand sideways and hold again.
* **J / Z:** make the I shape (J) or point with the index finger (Z), draw immediately, then stop.
* **HELP:** fist, thumb up, on your flat palm; lift both. **STOP:** flat hand chops down on the other flat palm. **COME:** both index fingers up, pull toward you.
* Left-handed? Change "Signing hand" (this affects spelling).

## How it works

    Browser: webcam -> MediaPipe landmarks -> (localhost) -> Python/Flask: models and rules -> text
                                                             sentence builder, staff replies

| Folder | Contents |
|---|---|
| `app.py` | backend API |
| `asl/` | letters, words, movement rules, sentence builder |
| `static/` | frontend (MediaPipe files are downloaded into `static/vendor/` at first run; after that it works offline) |
| `models/` | trained models |
| `training/` | A-Z training script and data |
| `tests/` | `python tests/test_app.py` |

## Measured results (and what they do not show)

**A-Z model** (per video frame):

* Main signer, a separate recording session not used in training: **99.5%**.
* Second signer, held-out frames from recordings whose other frames were used in training: **75.1%**.
* A person absent from training did much worse in an earlier experiment (about 50%). Expect your accuracy to be well below 99%.

Retrain: `pip install scikit-learn`, then `python training/train_letters.py`.

**Word model:** its author reports **70.9%** top-1 on unseen signers across 250 signs. We only use nine of them.
We did not train it. On recorded clips of other people it got HELLO, GOODBYE, THANK YOU, PLEASE, WHERE, WATER and YES right.
This was a handful of clips, not an accuracy measurement.

**Not verified:** NO, GO and HELP on any real clip; J and Z only on computer-made movements; the STOP and COME rules
were tuned on the single clip each that they pass; nothing was tested on a physical webcam.

## Limitations

* A fixed set of 38 signs, one at a time. It is **not** an ASL translator: no ASL grammar or facial expression.
* Sentences come from a rule table.
* A demonstration, not for medical, legal or financial decisions; use a qualified interpreter for those.
* One desk, one visitor at a time.

## Credits

See `licenses/THIRD_PARTY.md`.
