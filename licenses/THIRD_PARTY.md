# Third-party work used in this project

| What | Used for | Source | Licence |
|---|---|---|---|
| Word model, `asl/islr_preprocess.py` | 9 word signs | https://github.com/kavneerm/firstfive (trained on Google's Kaggle `asl-signs` data) | MIT |
| Landmark recordings `train1/train2/val1/test1.npz` | training and testing A-Z | https://github.com/shubhamupatel/asl-alphabet-recognizer | MIT |
| `second_signer.npz` (converted from `keypoint.csv`) | training and testing A-Z | https://github.com/Muhib-Mehdi/ASL-Recognition-System | MIT |
| MediaPipe Holistic, Hands, drawing utils (`static/vendor/`) | tracking in the browser | npm packages `@mediapipe/*` by Google | Apache-2.0 |

The Kaggle competition data behind the word model has its own rules. Check them before any commercial use.
