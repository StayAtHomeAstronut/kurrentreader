########################################
# CURSIVE READER - PRETRAINED KURRENT MODEL (no training)
########################################
"""
Reader for German Kurrent handwriting, built on the model that the author of
Zenodo dataset 17252677 published: https://github.com/MGJamJam/htr_german_kurrent_model
It runs on the kraken engine. Used by the app (ui.py); also usable from a terminal:

    python windowsmodel.py test --limit 25       quick check on 25 dataset files
    python windowsmodel.py test --split ValidationSet
    python windowsmodel.py read page.jpg         transcribe pages or line images
"""

import argparse
import csv
import glob
import importlib.util
import os
import sys
import types
import unicodedata
from unittest.mock import MagicMock

from PIL import Image

from appdata import resource_path, user_data_dir

########################################
# 0. CONFIGURATION
########################################

_default_dataset = (r"C:\coding\cursivereader\kurrent_dataset" if os.name == "nt"
                    else "/mnt/c/coding/cursivereader/kurrent_dataset")
DATASET_DIR = os.environ.get("CURSIVE_DATASET", _default_dataset)

# The author's models, converted from CoreML to safetensors so they load on Windows
MODEL_PATH = resource_path("models", "kurrent.safetensors")
SEGMENT_PATH = resource_path("models", "segment.safetensors")

RESULTS_DIR = os.path.join(user_data_dir(), "results")


########################################
# 1. WINDOWS SUPPORT
########################################

def stub_coremltools():
    """
    kraken imports coremltools at start-up but only uses it for .mlmodel files.
    We load .safetensors, so empty placeholders are enough when it is missing.
    """
    if "coremltools" in sys.modules or importlib.util.find_spec("coremltools"):
        return
    for name in ["coremltools", "coremltools.models", "coremltools.models.neural_network",
                 "coremltools.proto"]:
        module = types.ModuleType(name)
        module.__path__ = []
        module.__getattr__ = lambda attr: MagicMock()
        sys.modules[name] = module


def load_model(task_class, path):
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Model file missing: {path}")
    stub_coremltools()
    from kraken.models.loaders import load_safetensors
    return task_class(load_safetensors(path))


########################################
# 2. READER (used by ui.py)
########################################

def clean_text(text):
    # NFC: the model writes umlauts as letter + combining dots
    return " ".join(unicodedata.normalize("NFC", text).split())


def flatten(img):
    """RGB on a white background."""
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        white = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(white, img)
    return img.convert("RGB")


class KurrentReader:
    def __init__(self):
        stub_coremltools()
        from kraken.configs import RecognitionInferenceConfig
        from kraken.tasks import RecognitionTaskModel

        self.model = load_model(RecognitionTaskModel, MODEL_PATH)
        self.config = RecognitionInferenceConfig(accelerator="cpu", num_line_workers=0)
        self._segmenter = None

    def recognize(self, img, segmentation):
        """Transcribe every line of a segmentation. Returns list of str."""
        records = self.model.predict(img, segmentation, self.config)
        return [clean_text(r.prediction) for r in records]

    def read_xml(self, xml_path):
        """Dataset format: PageXML with line outlines. Returns [(truth, prediction)]."""
        from kraken.lib.xml import XMLPage

        segmentation = XMLPage(xml_path, filetype="page").to_container()
        with Image.open(segmentation.imagename) as img:
            predictions = self.recognize(img, segmentation)
        return [(clean_text(line.text or ""), pred)
                for line, pred in zip(segmentation.lines, predictions)]

    def segment(self, img, path=None):
        """
        Find the text lines of an image.
        Returns a list of (image, segmentation) pairs, one per line.
        """
        import dataclasses

        # A dataset line (or Transkribus export) with its XML next to it
        if path:
            xml_path = os.path.splitext(path)[0] + ".xml"
            if os.path.isfile(xml_path):
                from kraken.lib.xml import XMLPage
                seg = XMLPage(xml_path, filetype="page").to_container()
                full = Image.open(seg.imagename)
                return [(full, dataclasses.replace(seg, lines=[line], line_orders=[]))
                        for line in seg.lines]

        img = flatten(img)
        if img.width >= 4 * img.height:  # already a single cropped line
            return [(img, self._whole_image_line(img))]

        from kraken.configs import SegmentationInferenceConfig
        from kraken.tasks import SegmentationTaskModel

        if self._segmenter is None:
            self._segmenter = load_model(SegmentationTaskModel, SEGMENT_PATH)
        seg = self._segmenter.predict(img, SegmentationInferenceConfig(accelerator="cpu"))
        return [(img, dataclasses.replace(seg, lines=[line], line_orders=[]))
                for line in seg.lines]

    @staticmethod
    def _whole_image_line(img):
        from kraken.containers import BaselineLine, Segmentation

        w, h = img.width - 1, img.height - 1
        y = int(h * 0.65)  # approximate position of the writing line
        line = BaselineLine(id="line", baseline=[(0, y), (w, y)],
                            boundary=[(0, 0), (w, 0), (w, h), (0, h), (0, 0)])
        return Segmentation(type="baselines", imagename="line", text_direction="horizontal-lr",
                            script_detection=False, lines=[line])


########################################
# 3. METRICS
########################################

def edit_distance(a, b):
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (x != y)))
        previous = current
    return previous[-1]


def find_split(split):
    for sub in ["data_extracted", ""]:
        folder = os.path.join(DATASET_DIR, sub, "data", "lines", split)
        if os.path.isdir(folder):
            return folder
    raise SystemExit(f"Could not find {split} under {DATASET_DIR}. "
                     "Extract the dataset (traintest.py does this) or set CURSIVE_DATASET.")


def evaluate(folder, limit=None):
    files = sorted(glob.glob(os.path.join(folder, "*.xml")))[:limit]
    if not files:
        raise SystemExit(f"No XML files in {folder}")

    reader = KurrentReader()
    rows = []
    for n, path in enumerate(files, 1):
        rows += [(os.path.basename(path), gt, pred) for gt, pred in reader.read_xml(path) if gt]
        if n % 25 == 0 or n == len(files):
            print(f"[TEST] {n}/{len(files)}", end="\r", flush=True)

    chars = sum(len(gt) for _, gt, _ in rows)
    words = sum(len(gt.split()) for _, gt, _ in rows)
    cer = sum(edit_distance(gt, p) for _, gt, p in rows) / max(1, chars)
    wer = sum(edit_distance(gt.split(), p.split()) for _, gt, p in rows) / max(1, words)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(RESULTS_DIR, os.path.basename(os.path.normpath(folder)) + ".csv")
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "ground_truth", "prediction"])
        writer.writerows(rows)

    print(f"\nLines: {len(rows)}\nCER:   {cer:.4f}\nWER:   {wer:.4f}\nPredictions: {out_path}")
    for _, gt, pred in rows[:3]:
        print(f"  GT:   {gt}\n  PRED: {pred}")


########################################
# 4. MAIN
########################################

def main():
    parser = argparse.ArgumentParser(description="Pretrained Kurrent reader")
    parser.add_argument("command", nargs="?", default="test", choices=["test", "read"])
    parser.add_argument("images", nargs="*", help="images for 'read'")
    parser.add_argument("--split", default="TestSet",
                        choices=["TrainingSet", "ValidationSet", "TestSet"])
    parser.add_argument("--folder", help="score any folder of line PNG + PageXML files")
    parser.add_argument("--limit", type=int, help="only score the first N files")
    args = parser.parse_args()

    if args.command == "test":
        evaluate(args.folder or find_split(args.split), args.limit)
        return

    if not args.images:
        parser.error("give at least one image")
    reader = KurrentReader()
    for path in args.images:
        print(f"== {path}")
        with Image.open(path) as img:
            for line_img, seg in reader.segment(img, path):
                print("\n".join(reader.recognize(line_img, seg)))


if __name__ == "__main__":
    main()
