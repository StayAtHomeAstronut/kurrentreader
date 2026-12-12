"""
Collects the words of your dataset's transcriptions into assets/training_words.txt,
so the installed app can check spelling without the 7.8 GB dataset.
Run by build.bat. Reads the labels.csv files that traintest.py creates.
"""
import csv
import glob
import os
import re
import sys

dataset = os.environ.get("CURSIVE_DATASET", r"C:\coding\cursivereader\kurrent_dataset")
if len(sys.argv) > 1:
    dataset = sys.argv[1]

files = []
for split in ["TrainingSet", "ValidationSet"]:
    files += glob.glob(os.path.join(dataset, "**", "lines", split, "labels.csv"), recursive=True)

words = set()
for path in files:
    with open(path, encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) > 1:
                words.update(re.findall(r"[^\W\d_](?:[^\W\d_]|[\u0300-\u036f])*", row[1]))

os.makedirs("assets", exist_ok=True)
with open(os.path.join("assets", "training_words.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(words)))

if files:
    print(f"Word list: {len(words)} words from {len(files)} files")
else:
    print(f"WARNING: no labels.csv found under {dataset}.")
    print("The app will still work; spell checking just won't know the dataset's words.")
