"""Machine Learning racing — drive with the model you trained.

    python3 ~/physicar_ws/tutorials/racing-ml/inference.py        (the Tutorials tab's Run button types this)

Every frame the camera image goes through the model (racing/ml/models/<id>.onnx,
the newest one unless settings.json names a "model") and the most probable
action — left / straight / right — drives the car. Settings apply LIVE from
settings.json. Stop with Ctrl+C or the Stop button. Live view: the MYAPP tab.
"""
import glob
import json
import math
import os
import signal
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np
import onnxruntime as ort
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
# Stop (the Tutorials tab, another run taking over, the evaluation ending) sends SIGTERM —
# treat it exactly like Ctrl+C so the `finally:` below still stops the car.


def _stop(*_):
    raise KeyboardInterrupt


signal.signal(signal.SIGTERM, _stop)
SETTINGS = os.path.join(HERE, "settings.json")
MODELS_DIR = os.path.join(HERE, "models")   # every trained model, named by its content hash
BASE_URL = "http://localhost"               # the robot's Web API

# The action table — the three classes the model is trained with (train.py), in this
# order. Their speed and steering come from settings.json (apply_settings) — every
# tunable lives there, nothing to change in this file.
ACTIONS = {"left": {}, "straight": {}, "right": {}}
CAMERA_W, CAMERA_H = 160, 120   # model input resolution
CAMERA_PAN = CAMERA_TILT = None   # camera angle (deg) — same as labeling; from settings.json

# How the action is picked from the network's probabilities (settings.json "mode"):
#   greedy     - the most probable action
#   stochastic - sample by probability (explores, less repetitive)
#   mean       - probability-weighted speed/steering (smooth, continuous)
MODE = None
MODEL = None    # model id from settings.json; "" = the newest model


def camera(width, height):
    """Latest camera frame as a BGR image, resized by the server.
    Retries the brief windows without a valid frame (camera warming up,
    server restarting) — one dropped frame must not kill the drive."""
    for _ in range(30):
        try:
            jpg = requests.get(f"{BASE_URL}/camera",
                               params={"width": width, "height": height},
                               timeout=2).content
        except requests.RequestException:
            time.sleep(0.2)     # a busy machine can stall the API briefly
            continue
        img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
        if img is not None:
            return img
        time.sleep(0.1)
    raise SystemExit("camera unavailable — is the robot stack running?")


def drive(speed, steering):
    """speed in m/s, steering in degrees (+ = left). The API wants radians.
    A transient API stall must not kill the loop — skip the beat instead."""
    try:
        requests.post(f"{BASE_URL}/speed", json={"value": float(speed)}, timeout=2)
        requests.post(f"{BASE_URL}/steering",
                      json={"value": math.radians(steering)}, timeout=2)
    except requests.RequestException:
        pass


def look(pan, tilt):
    """Point the camera (degrees)."""
    try:
        requests.post(f"{BASE_URL}/camera/pan",
                      json={"value": math.radians(pan)}, timeout=2)
        requests.post(f"{BASE_URL}/camera/tilt",
                      json={"value": math.radians(tilt)}, timeout=2)
    except requests.RequestException:
        pass


def load_model(mid=""):
    """The model to drive with: the requested id if it exists, else the
    newest file in models/."""
    path = os.path.join(MODELS_DIR, mid + ".onnx") if mid else ""
    if not (mid and os.path.exists(path)):
        got = sorted(glob.glob(os.path.join(MODELS_DIR, "*.onnx")), key=os.path.getmtime)
        if not got:
            raise SystemExit("no model in racing/ml/models/ — train one first (racing/ml/train.py)")
        path = got[-1]
        mid = os.path.basename(path)[:-5]
    session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    print(f"model {mid} loaded")
    return mid, session


_settings_mtime = None


def apply_settings():
    """settings.json → ACTIONS / MODE / camera / MODEL. Called every frame; re-reads
    only when the file changed, so edits apply live — including a model switch while
    driving. Every value comes from the file — a missing key is an error."""
    global _settings_mtime, MODE, MODEL, CAMERA_PAN, CAMERA_TILT
    try:
        m = os.path.getmtime(SETTINGS)
        if m == _settings_mtime:
            return
        _settings_mtime = m
        with open(SETTINGS) as f:
            cfg = json.load(f)
        v = {"speed": float(cfg["speed"]), "left": abs(float(cfg["left"])), "right": abs(float(cfg["right"])),
             "mode": cfg["mode"] if cfg["mode"] in ("greedy", "stochastic", "mean") else "greedy", "model": str(cfg["model"] or ""),
             "pan": float(cfg["pan"]), "tilt": float(cfg["tilt"])}
    except (OSError, ValueError, KeyError, TypeError) as e:
        if MODE is None:   # the first read has nothing to fall back to
            raise SystemExit(f"settings.json could not be read ({e}) — open the Tutorials tab, it restores the file")
        print(f"settings.json ignored ({e}) — keeping the previous values")
        return
    for a in ACTIONS.values():
        a["speed"] = v["speed"]
    ACTIONS["left"]["steering"], ACTIONS["straight"]["steering"], ACTIONS["right"]["steering"] = v["left"], 0.0, -v["right"]
    MODE, MODEL = v["mode"], v["model"]
    if (v["pan"], v["tilt"]) != (CAMERA_PAN, CAMERA_TILT):
        CAMERA_PAN, CAMERA_TILT = v["pan"], v["tilt"]
        look(CAMERA_PAN, CAMERA_TILT)
    print(f"settings applied: {MODE}, speed {ACTIONS['straight']['speed']}")


# ── housekeeping: one course drives at a time, and it takes port 5000 for its live view ──
def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def _other_runs():
    """Pids of every other course drive — line_tracing.py / inference.py (however it was started —
    full path, relative path, or from inside its folder)."""
    racing_dir = os.path.join(os.path.dirname(HERE), "racing-")   # the sibling racing-* course folders
    me, parent, pids = os.getpid(), os.getppid(), []
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) in (me, parent):
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                args = [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
            cwd = os.readlink(f"/proc/{pid}/cwd")
        except OSError:
            continue
        if not args or "python" not in os.path.basename(args[0]):
            continue
        if any(a.endswith(("line_tracing.py", "inference.py")) and os.path.realpath(os.path.join(cwd, a)).startswith(racing_dir)
               for a in args[1:]):
            pids.append(int(pid))
    return pids


def _fuser(args):
    """`fuser` on port 5000; its exit code (0 = something uses the port)."""
    try:
        return subprocess.run(f"fuser {args} 5000/tcp", shell=True, capture_output=True, timeout=5).returncode
    except subprocess.TimeoutExpired:
        return 1


def take_over():
    """Stop any other course drive (two drivers would fight over the car), then take
    port 5000 for this script's live view: whatever listens there is ended — asked
    first, killed if it stays. Nothing else is touched, and nothing is started again
    when the drive ends."""
    others = _other_runs()
    for p in others:
        try:
            os.kill(p, signal.SIGTERM)       # polite: their finally: stops the car
        except ProcessLookupError:
            pass
    for _ in range(30):
        if not any(_alive(p) for p in others):
            break
        time.sleep(0.1)
    for p in others:
        if _alive(p):
            os.kill(p, signal.SIGKILL)
    for sig in ("TERM", "KILL"):
        if _fuser("-s") != 0:
            break
        _fuser(f"-k -{sig}")
        for _ in range(20):
            if _fuser("-s") != 0:
                break
            time.sleep(0.1)


# The MYAPP live view: while driving, this script serves myapp.html (the page next to
# this file — what the MYAPP tab shows while the course runs) AND its own event stream
# on :5000 — no web framework needed.
_MYAPP_HTML = os.path.join(HERE, "myapp.html")

_live = {"seq": 0, "data": {}}


def report_view(**kv):
    _live["data"] = kv
    _live["seq"] += 1


class _View(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/events"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            last = -1
            try:
                while True:
                    if _live["seq"] != last:
                        last = _live["seq"]
                        self.wfile.write(b"data: "
                                         + json.dumps(_live["data"]).encode()
                                         + b"\n\n")
                        self.wfile.flush()
                    time.sleep(1 / 30)
            except (BrokenPipeError, ConnectionResetError):
                return
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("X-PhysiCar-View", "course")   # the panel tells this page from MyApp's
            self.end_headers()
            with open(_MYAPP_HTML, "rb") as f:
                self.wfile.write(f.read())

    def log_message(self, *args):
        pass


def _serve_view():
    try:
        ThreadingHTTPServer(("127.0.0.1", 5000), _View).serve_forever()
    except OSError:
        print("port 5000 busy — MYAPP view off")


take_over()
apply_settings()          # also aims the camera (the model's fixed viewpoint, from settings.json)
model_id, sess = load_model(MODEL)
labels = list(ACTIONS)
threading.Thread(target=_serve_view, daemon=True).start()
print(f"driving ({MODE}) — press Stop (Ctrl+C) to end")

try:
    while True:
        t0 = time.time()
        apply_settings()
        if MODEL and MODEL != model_id:         # model switched in the Tutorials tab: the load takes ~50 ms,
                                                # the car coasts on its last command meanwhile
            try:
                model_id, sess = load_model(MODEL)
            except SystemExit as e:             # keep driving the model we have
                print(f"model switch failed: {e}")
        speeds = np.array([ACTIONS[k]["speed"] for k in labels])
        steers = np.array([ACTIONS[k]["steering"] for k in labels])

        img = camera(CAMERA_W, CAMERA_H)
        x = img.transpose(2, 0, 1)[None].astype(np.float32)
        probs = sess.run(None, {"camera": x})[0][0]
        if MODE == "mean":
            # probability-weighted average -> smooth continuous control
            speed, steering = float(probs @ speeds), float(probs @ steers)
            label = labels[int(probs.argmax())]
        elif MODE == "stochastic":
            label = labels[int(np.random.choice(len(labels), p=probs / probs.sum()))]
            speed, steering = ACTIONS[label]["speed"], ACTIONS[label]["steering"]
        else:   # greedy
            label = labels[int(probs.argmax())]
            speed, steering = ACTIONS[label]["speed"], ACTIONS[label]["steering"]
        drive(speed, steering)

        # feed the live view on :5000
        report_view(probs=probs.tolist(), action=labels.index(label),
                    labels=labels, speed=speed, steering=steering, model=model_id)

        print(f"action [{label}]  conf {probs.max():.2f}")
        time.sleep(max(0.0, 1 / 15 - (time.time() - t0)))
except KeyboardInterrupt:
    pass
finally:
    drive(0, 0)
    print("stopped")
