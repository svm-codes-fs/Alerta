"""Downloads a small sample of the Driver Drowsiness Dataset (DDD) into dataset_sample/ for viewing.

The experiment models (models/baseline, augmented, lr0001) were trained on the full DDD
(see prepare_data.py and EXPERIMENTS.md); this is only a few hundred images to look at,
fetched through the Hugging Face rows API instead of the 2.7 GB download.

    python make_dataset_sample.py            # 150 faces per class + their eye crops
"""
import os
import sys

DEPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.deps')
if os.path.isdir(DEPS):
    sys.path.insert(0, DEPS)

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import requests  # noqa: E402

API = 'https://datasets-server.huggingface.co/rows'
DATASET = 'akahana/Driver-Drowsiness-Dataset'   # public mirror of kaggle.com/datasets/ismailnasri20/driver-drowsiness-dataset-ddd
OUT = 'dataset_sample'
PER_CLASS = 150
FACE_DIR = {0: 'Drowsy', 1: 'Non Drowsy'}
EYE_DIR = {0: 'Closed', 1: 'Open'}             # same label mapping as prepare_data.py


def main():
    leye = cv2.CascadeClassifier('haar cascade files/haarcascade_lefteye_2splits.xml')
    reye = cv2.CascadeClassifier('haar cascade files/haarcascade_righteye_2splits.xml')
    for d in list(FACE_DIR.values()):
        os.makedirs(os.path.join(OUT, 'faces', d), exist_ok=True)
    for d in list(EYE_DIR.values()):
        os.makedirs(os.path.join(OUT, 'eye_crops_24x24', d), exist_ok=True)

    total = requests.get(API, params={'dataset': DATASET, 'config': 'default', 'split': 'test',
                                      'offset': 0, 'length': 1}, timeout=60).json()['num_rows_total']
    counts = {0: 0, 1: 0}
    eyes = {0: 0, 1: 0}
    # pages spread over the whole test split, so the sample covers many drivers
    for offset in np.linspace(0, total - 20, 40).astype(int):
        if min(counts.values()) >= PER_CLASS:
            break
        rows = requests.get(API, params={'dataset': DATASET, 'config': 'default', 'split': 'test',
                                         'offset': int(offset), 'length': 20}, timeout=60).json()['rows']
        for r in rows:
            label, idx = r['row']['label'], r['row_idx']
            if counts[label] >= PER_CLASS:
                continue
            data = requests.get(r['row']['image']['src'], timeout=60).content
            img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                continue
            cv2.imwrite(os.path.join(OUT, 'faces', FACE_DIR[label], f'ddd_test_{idx:05d}.jpg'), img)
            counts[label] += 1
            # eye crops exactly like prepare_data.py: first box of each eye cascade -> 24x24 gray
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            for side, casc in (('L', leye), ('R', reye)):
                boxes = casc.detectMultiScale(gray)
                if len(boxes):
                    x, y, w, h = boxes[0]
                    cv2.imwrite(os.path.join(OUT, 'eye_crops_24x24', EYE_DIR[label], f'ddd_test_{idx:05d}_{side}.png'),
                                cv2.resize(gray[y:y + h, x:x + w], (24, 24)))
                    eyes[label] += 1
        print('faces', {FACE_DIR[k]: v for k, v in counts.items()}, 'eye crops', {EYE_DIR[k]: v for k, v in eyes.items()})


if __name__ == '__main__':
    main()
