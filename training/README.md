# Train our own AI

The app works with the ready AI. This folder makes our own one and checks if it is really better.
You do not need any of this on the hackathon day.

| File | What it does |
|---|---|
| `pictures.csv` | The list of pictures: where each one comes from, its licence and who took it |
| `labels.json` | Where the people, bags and faces are in each picture |
| `make_pictures.py` | Downloads the pictures, blurs the faces, makes harder copies (half hidden, on its side) |
| `edge_impulse.py` | Sends the pictures to our Edge Impulse project, trains there, brings the finished AI back |
| `compare.py` | The exam: both AIs look at the same pictures, which they have never seen |

```bash
pip install numpy opencv-python onnxruntime
python training/make_pictures.py
python training/edge_impulse.py upload
python training/edge_impulse.py train
python training/edge_impulse.py build                 # models/model.eim, for the UNO Q
python training/compare.py                            # the score of the ready AI
```

To give our own AI the exam you need a Linux computer (or Claude Code on the web):

```bash
python training/edge_impulse.py build --target runner-linux-x86_64 --file training/out/laptop.eim
python training/edge_impulse.py exam --file training/out/laptop.eim
python training/compare.py --answers training/out/our_ai.json
```

**The key.** Put the project key in the environment variable `EI_API_KEY`. Never write it in a file.

**The rule, fixed before training.** Ours replaces the ready AI only if it finds at least as many people in the
normal pictures, gives no more false alarms, and finds more of the half-hidden people. If not, the ready AI stays.

**Computing time.** The free plan gives the project a limited number of minutes. `train` and `build` print
how many are left.

**What the exam cannot tell.** The pictures are photos from the internet with adults on sofas, chairs and beds. They
are not from a school bus. The half-hidden pictures are made by the computer: a piece of a chair photo is pasted over
the person. So the scores compare the two AIs, but they do not promise a result in a real bus.
