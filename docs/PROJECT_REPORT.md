# Mini project: AI Sign Language to Text Converter for Help Desks

## Problem
Deaf and hard-of-hearing visitors often cannot communicate quickly with reception staff who do not know sign language.

## Objective
Convert a defined set of ASL signs (26 letters, 12 words) into English text at a reception counter, and let staff reply in text.

## What makes it different
Sign-to-text projects already exist. This one is designed around a service counter: venue presets (hotel, hospital, bank),
sentences built from signs, a two-way conversation panel, "New visitor" reset, and no video leaving the browser.

## Method
1. MediaPipe finds hand, face and body points in the browser.
2. Letters: points are normalised (position, size, rotation) and classified by three small neural networks that we trained.
3. Words: a pretrained sequence model (third party) classifies nine signs.
4. J, Z, HELP, COME, STOP: geometric movement rules.
5. A rule table turns the sign list into a sentence.

## Results and limitations
See "Measured results" and "Limitations" in README.md. Quote them as written.

## Future work
Collect data from more signers (with consent), replace the movement rules with trained models, get feedback from Deaf users,
add Indian Sign Language, and support two-way voice.

## Slide outline
1. Title  2. Problem  3. Idea: sign-enabled help desk  4. Architecture  5. Signs covered and methods
6. Live demo  7. Results  8. Limitations  9. Future work  10. Credits

## Likely viva questions
* **Did you train the models?** The letter model, yes (on public landmark data). The word model is pretrained by others; we integrated it. Five signs use rules.
* **Why landmarks instead of images?** Less sensitive to background and lighting, and the models stay small.
* **Why can't it translate full ASL?** ASL has its own grammar and a large vocabulary, and uses face and space.
