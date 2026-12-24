# Data card

The pictures that train and test our own AI. The recipe is in [`training/`](../training/README.md).

| Field | Value |
|---|---|
| Purpose | Train and test finding people and bags on seats |
| Where from | [Open Images V7](https://storage.googleapis.com/openimages/web/index.html) and [COCO 2017](https://cocodataset.org), photos that people put on Flickr |
| Licence | CC BY 2.0 (four COCO photos: "no known copyright restrictions"). Source and licence of every photo, and the author where the dataset gives one, are in `training/pictures.csv` |
| Who appears | Adults. Photos labelled with children were left out, and we looked through the rest by eye. A small child in the background of a crowd photo can still slip through; if you see one, delete its line. **No Skooly students, no Skooly data.** |
| Faces | Blurred before upload, both by the datasets' face boxes and by a face finder. No face recognition is trained |
| Size | 2,658 photos. With the harder copies: 3,118 pictures to train and 812 for the exam |
| Labels | `person` and `bag`. Boxes come from the two datasets. In the training part, a bigger AI (YOLOX-L) added boxes that were missing. The exam labels were not changed by an AI |
| Harder copies | Half hidden (a piece of a chair photo covers 50 to 65% of the person), turned on its side, and chairs with a pasted piece but no person |
| Split | Every exam photo and its copies are only in the exam. The AI never trains on them |
| Storage | One private Edge Impulse project. The photos are never committed here (`training/out/` is ignored) |
| Known gaps | No bus, no children, no blankets, few dark pictures. Our own photos at KAUST would help |

If the team adds its own photos: only adults who agreed in writing, faces blurred, nothing from a real school bus.
