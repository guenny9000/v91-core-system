"""Machine Learning racing — train the driving model from your labeled photos.

    python3 ~/physicar_ws/tutorials/racing-ml/train.py      (the Tutorials tab's Train button types this)

Photos come from racing/ml/data/{left,straight,right}/ (the Tutorials tab's
Labeling section). Every run trains a NEW model from scratch and saves it as
tutorials/racing-ml/models/<id>.onnx — inference.py drives
with it. Progress is written to racing/ml/training.json while this runs.
Stop with Ctrl+C: the model from the last finished epoch is kept.
"""
import hashlib
import json
import os
import signal
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
MODELS = HERE / "models"
SETTINGS = HERE / "settings.json"
PROGRESS = HERE / "training.json"
# Stop (the Tutorials tab) sends SIGTERM — same as Ctrl+C: the last finished epoch is kept


def _stop(*_):
    raise KeyboardInterrupt


signal.signal(signal.SIGTERM, _stop)

# The action table: class labels the model learns AND data/<key>/.
ACTIONS = {"left": {}, "straight": {}, "right": {}}   # the classes, in model-output order; speed/steering below
CAMERA_W, CAMERA_H = 160, 120   # model input resolution

EPOCHS = 10
BATCH_SIZE = 64
LEARNING_RATE = 0.001

_progress = {"phase": "loading libraries...", "photos": 0, "epochs": EPOCHS, "history": [], "model": None}


def progress(**kv):
    """training.json — the Tutorials tab charts it while this runs."""
    _progress.update(kv)
    PROGRESS.write_text(json.dumps(_progress, indent=2) + "\n")


# The Racing tab's settings are stamped INTO the model's actions (speed, steering), and the
# photo minimum comes from the same file — every tunable lives in settings.json, not here.
try:
    _cfg = json.loads(SETTINGS.read_text())
    for _a in ACTIONS.values():
        _a["speed"] = float(_cfg["speed"])
    ACTIONS["left"]["steering"], ACTIONS["straight"]["steering"] = abs(float(_cfg["left"])), 0.0
    ACTIONS["right"]["steering"] = -abs(float(_cfg["right"]))
    MIN_PHOTOS = int(_cfg["min_photos"])   # below this the model just memorizes — refuse to train
except (OSError, ValueError, KeyError, TypeError) as _e:
    raise SystemExit(f"settings.json could not be read ({_e}) — open the Tutorials tab, it restores the file")

# Stamp the loading phase BEFORE the heavy imports so a cold start (torch alone
# is ~1 GB from disk) is not silence.
MODELS.mkdir(exist_ok=True)
progress(phase="loading libraries...")
print("loading libraries...", flush=True)

import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402
import torch                                  # noqa: E402
import torch.nn as nn                         # noqa: E402
import torch.nn.functional as F               # noqa: E402
from torch.utils.data import DataLoader, Dataset   # noqa: E402


class PhysicarNet(nn.Module):
    """Small CNN: camera image in -> action probabilities out.
    Normalization lives inside the network, so a raw image goes in."""

    def __init__(self):
        super().__init__()
        self.cnn = nn.Sequential(
            nn.Conv2d(3, 32, 8, 4), nn.ReLU(),
            nn.Conv2d(32, 64, 4, 2), nn.ReLU(),
            nn.Conv2d(64, 64, 3, 1), nn.ReLU(), nn.Flatten())
        with torch.no_grad():
            n = self.cnn(torch.zeros(1, 3, CAMERA_H, CAMERA_W)).shape[1]
        self.head = nn.Sequential(
            nn.Linear(n, 256), nn.ReLU(),
            nn.Linear(256, len(ACTIONS)))

    def forward(self, camera):
        x = camera / 255.0 * 2.0 - 1.0                    # 0-255 -> -1..1
        return torch.softmax(self.head(self.cnn(x)), dim=1)


class DrivingData(Dataset):
    def __init__(self, augment=False):
        self.augment = augment
        self.samples = []                       # (photo path, class index)
        for i, key in enumerate(ACTIONS):
            for f in sorted((DATA / key).glob("*.jpg")):
                self.samples.append((f, i))
        if not self.samples:
            raise SystemExit("racing/ml/data/ is empty — collect photos in the Tutorials tab's Labeling section first")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, i):
        path, label = self.samples[i]
        img = cv2.imread(str(path))
        img = cv2.resize(img, (CAMERA_W, CAMERA_H), interpolation=cv2.INTER_AREA)
        if self.augment:    # random brightness/contrast, label stays the same
            img = cv2.convertScaleAbs(img, alpha=np.random.uniform(0.8, 1.2),
                                      beta=np.random.uniform(-30, 30))
        camera = torch.from_numpy(img.transpose(2, 0, 1).astype(np.float32))
        return camera, label


def save_model(net, history, photos):
    """models/<id>.onnx — the deployable model, nothing else (inference.py reads only ONNX,
    the panel lists the files). The id is the file's content hash."""
    net.eval()
    tmp = MODELS / ".export.onnx"
    torch.onnx.export(net, (torch.zeros(1, 3, CAMERA_H, CAMERA_W),), str(tmp),
                      input_names=["camera"], output_names=["actions"],
                      opset_version=17, dynamo=False)
    mid = hashlib.sha256(tmp.read_bytes()).hexdigest()[:8]
    tmp.replace(MODELS / f"{mid}.onnx")
    return mid


def main():
    data = DrivingData(augment=True)      # random lighting so it generalizes
    if len(data) < MIN_PHOTOS:
        raise SystemExit(f"only {len(data)} photos — too few to train well; "
                         f"collect at least {MIN_PHOTOS} in the Labeling section")
    train_dl = DataLoader(data, BATCH_SIZE, shuffle=True)
    print(f"training on {len(data)} photos / {len(ACTIONS)} actions")
    progress(phase="training", photos=len(data))

    net = PhysicarNet()
    opt = torch.optim.Adam(net.parameters(), lr=LEARNING_RATE)
    history = []
    try:
        for epoch in range(EPOCHS):
            net.train()
            correct = total = 0
            for camera, y in train_dl:
                out = net(camera)
                loss = F.nll_loss(out.clamp_min(1e-8).log(), y)
                opt.zero_grad(); loss.backward(); opt.step()
                # accuracy: how many of this batch the net already gets right
                correct += (out.argmax(1) == y).sum().item()
                total += len(y)
            print(f"epoch {epoch + 1:2d}/{EPOCHS}  accuracy {correct / total:.3f}")
            history.append({"epoch": epoch + 1, "accuracy": correct / total})
            progress(history=history)
    except KeyboardInterrupt:
        print("\nstopped")
    if not history:
        progress(phase="stopped")
        return
    mid = save_model(net, history, len(data))
    # the new model is the one Inference drives with from now on: settings.json "model" (the panel follows the file)
    try:
        _c = json.loads(SETTINGS.read_text()); _c["model"] = mid
        SETTINGS.write_text(json.dumps(_c, indent=2) + "\n")
    except (OSError, ValueError) as e:
        print(f"settings.json not updated ({e}) — pick the model in the Tutorials tab")
    progress(phase="done", model=mid)
    print(f"saved -> racing/ml/models/{mid}.onnx  (accuracy {history[-1]['accuracy']:.3f})")


if __name__ == "__main__":
    main()
