# models/

`model.eim` is our own AI, trained in Edge Impulse (project 1200227) and built for the Arduino UNO Q.
It finds two things: `person` and `bag`. How it was tested: [`docs/MODEL_CARD.md`](../docs/MODEL_CARD.md).
What it learned from: [`docs/DATA_CARD.md`](../docs/DATA_CARD.md).

The app does not read this file. It is here because the hackathon asks for model files in the repo. The board gets
the same AI through App Lab: Object Detection brick → AI models. Until you choose it there, the app uses the
ready AI of App Lab (YoloX Nano).

The code around the AI inside the file is the Edge Impulse SDK (BSD 3-Clause Clear) and TensorFlow Lite (Apache 2.0).
