# Dataset sample — Driver Drowsiness Dataset (DDD)

A small sample for viewing (300 faces, 590 eye crops) of the dataset used in the experiments.
Re-create it any time with `python make_dataset_sample.py`.

| Folder | Contents |
|---|---|
| `faces/Drowsy/` | 150 face images labelled Drowsy (227×227 colour) |
| `faces/Non Drowsy/` | 150 face images labelled Non Drowsy |
| `eye_crops_24x24/Closed/` | 299 eye crops from the Drowsy faces |
| `eye_crops_24x24/Open/` | 291 eye crops from the Non Drowsy faces |

## Source
- **Driver Drowsiness Dataset (DDD)**, Ismail Nasri — [Kaggle](https://www.kaggle.com/datasets/ismailnasri20/driver-drowsiness-dataset-ddd)
  (public mirror used for download: [akahana/Driver-Drowsiness-Dataset](https://huggingface.co/datasets/akahana/Driver-Drowsiness-Dataset)).
- 41,791 face images cropped from videos of the Real-Life Drowsiness Dataset; 2 classes, 227×227 RGB.
- Paper to cite: *Detection and Prediction of Driver Drowsiness for the Prevention of Road Accidents Using Deep
  Neural Networks Techniques*, https://doi.org/10.1007/978-981-33-6893-4_6
- The images in this sample come from the dataset's test split.

## Which models used this data
| Model | Trained on |
|---|---|
| `models/baseline.keras`, `augmented.keras`, `lr0001.keras` | **This dataset (full DDD)**: 59,671 eye crops from 19 drivers, tested on 5 unseen drivers — see [EXPERIMENTS.md](../EXPERIMENTS.md) |
| `models/cnnCat2.h5` (used by the live detector and dashboard) | **Not this dataset.** The original author's own ~7,000 webcam eye images, which were never published |

## How the eye crops are made
The same way as `prepare_data.py` and the live detector: the project's Haar eye cascades find each eye in the
face, the crop is converted to grayscale and resized to 24×24 (the CNN's input size). Eyes from Drowsy faces are
labelled `Closed`, eyes from Non Drowsy faces `Open`.

**Known limitations visible in the sample** (and present in the full training data):
- *Label noise* — DDD labels the whole face; a drowsy driver's eyes are not closed in every frame.
- *Detector errors* — the Haar eye cascade sometimes crops a nose, mouth or eyebrow instead of an eye.

These are the main reasons the DDD-trained models reach only ~50 % on unseen drivers.
