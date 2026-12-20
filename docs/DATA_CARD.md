# Data card

| Field | Value |
|---|---|
| Purpose | Fine-tune and validate person detection in a mock bus cabin |
| Who appears | Consenting adult team members and child-size mannequins or plush toys. **No real children.** |
| Consent | Written consent from every adult pictured, kept offline by the team (not in this repo) |
| Capture | UNO Q USB camera at the demo mounting position; lamp on, lamp off, partial occlusion, bags |
| Size | ______ images, ______ boxes (target: 150-300 images for a hackathon fine-tune) |
| Labels | `person` only, boxes drawn in Edge Impulse |
| Split | Train / validation / test by session, not by frame, so near-duplicate frames do not leak |
| Storage | Edge Impulse project (private). Upload only after the human approval in `CLAUDE.md`. Raw images never committed here (CI blocks it). |
| Licence | Team-owned images. Any public dataset used must be licence-checked and listed here. |
| Faces | Not needed for the task; blur or crop if a face is incidental |
| Retention | Delete the raw set from laptops after the event unless the team agrees otherwise |
