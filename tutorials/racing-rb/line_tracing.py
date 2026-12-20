"""Rule-Based racing — follow the line with a color rule.

    python3 ~/physicar_ws/tutorials/racing-rb/line_tracing.py        (the Tutorials tab's Run button types this)

The rule: pixels close to the line color are "the line"; the car steers toward
their center. Settings (speed, color, crop, camera) live in settings.json next to
this file and apply LIVE while driving — change them in the Tutorials tab or edit the
file. Stop with Ctrl+C or the Stop button. The live view is in the MYAPP tab.
"""
import base64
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
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
# Stop (the Tutorials tab, another run taking over, the evaluation ending) sends SIGTERM —
# treat it exactly like Ctrl+C so the `finally:` below still stops the car.


def _stop(*_):
    raise KeyboardInterrupt


signal.signal(signal.SIGTERM, _stop)
SETTINGS = os.path.join(HERE, "settings.json")
BASE_URL = "http://localhost"          # the robot's Web API
CAMERA_W, CAMERA_H = 160, 120

# The rule: pixels near this color ARE the line (each channel may be off by
# its tolerance). Everything else is road. One of the two color spaces is
# used at a time — settings.json "space".
# Every tunable comes from settings.json (the Tutorials tab's gear edits that file and
# this script re-reads it live) — there is nothing to change in this file. The names
# below are filled by apply_settings(); see settings.json for the keys and values.
SPACE = None                 # "hsv" | "rgb" — which rule is used
LINE_HSV = HSV_TOL = None    # (H, S, V) target and tolerance
LINE_RGB = RGB_TOL = None    # (R, G, B) target and tolerance
SPEED = None                 # m/s while the line is visible
STEER_GAIN = None            # steering degrees per unit of line offset
CROP_TOP = None              # ignore this top fraction of the image (too far)
CROP_SIDES = None            # ignore this fraction on each side (clutter)
CAMERA_PAN = CAMERA_TILT = None   # camera angle (deg)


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
            time.sleep(0.2)
            continue
        img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
        if img is not None:
            return img
        time.sleep(0.1)
    raise SystemExit("camera unavailable — is the robot stack running?")


def drive(speed, steering):
    """speed in m/s, steering in degrees (+ = left). The API wants radians."""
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


def find_line(img):
    """Where is the line? Horizontal offset from image center, normalized
    to [-1, 1] (None if not visible), plus the mask the rule 'sees'."""
    if SPACE == "rgb":
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        lo = np.clip(np.array(LINE_RGB) - RGB_TOL, 0, 255)
        hi = np.clip(np.array(LINE_RGB) + RGB_TOL, 0, 255)
        mask = cv2.inRange(rgb, lo, hi)
    else:
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        lo = np.clip(np.array(LINE_HSV) - HSV_TOL, 0, 255)
        hi = np.clip(np.array(LINE_HSV) + HSV_TOL, 0, 255)
        mask = cv2.inRange(hsv, lo, hi)
        # hue is a circle (0 and 179 are neighbours): a range that runs past
        # one end continues from the other end
        h, t = LINE_HSV[0], HSV_TOL[0]
        if h - t < 0:
            mask |= cv2.inRange(hsv, (180 + h - t, int(lo[1]), int(lo[2])),
                                (179, int(hi[1]), int(hi[2])))
        elif h + t > 179:
            mask |= cv2.inRange(hsv, (0, int(lo[1]), int(lo[2])),
                                (h + t - 180, int(hi[1]), int(hi[2])))
    mask[:int(img.shape[0] * CROP_TOP)] = 0   # keep only the near road
    side = int(img.shape[1] * CROP_SIDES)
    if side:                                   # ...and away from the edges
        mask[:, :side] = 0
        mask[:, img.shape[1] - side:] = 0
    m = cv2.moments(mask)
    if m["m00"] < 500:                      # too few matching pixels
        return None, mask
    cx = m["m10"] / m["m00"]
    return (cx - img.shape[1] / 2) / (img.shape[1] / 2), mask


_settings_mtime = None


def apply_settings():
    """settings.json → the names above. Called every frame; re-reads only when the
    file changed, so edits (Racing tab or editor) apply live. Every value comes from
    the file — a missing key is an error, not a hidden default."""
    global _settings_mtime, SPACE, LINE_HSV, HSV_TOL, LINE_RGB, RGB_TOL
    global SPEED, STEER_GAIN, CROP_TOP, CROP_SIDES, CAMERA_PAN, CAMERA_TILT
    try:
        m = os.path.getmtime(SETTINGS)
        if m == _settings_mtime:
            return
        _settings_mtime = m
        with open(SETTINGS) as f:
            cfg = json.load(f)
        v = {
            "space": "rgb" if cfg["space"] == "rgb" else "hsv",
            "hsv": (int(cfg["hue"]), int(cfg["sat"]), int(cfg["val"])),
            "hsv_tol": (int(cfg["hue_tol"]), int(cfg["sat_tol"]), int(cfg["val_tol"])),
            "rgb": (int(cfg["red"]), int(cfg["green"]), int(cfg["blue"])),
            "rgb_tol": (int(cfg["red_tol"]), int(cfg["green_tol"]), int(cfg["blue_tol"])),
            "speed": float(cfg["speed"]), "gain": float(cfg["gain"]),
            "crop": float(cfg["crop"]), "crop_sides": float(cfg["crop_sides"]),
            "pan": float(cfg["pan"]), "tilt": float(cfg["tilt"]),
        }
    except (OSError, ValueError, KeyError, TypeError) as e:
        if SPEED is None:   # the first read has nothing to fall back to
            raise SystemExit(f"settings.json could not be read ({e}) — open the Tutorials tab, it restores the file")
        print(f"settings.json ignored ({e}) — keeping the previous values")
        return
    SPACE, LINE_HSV, HSV_TOL, LINE_RGB, RGB_TOL = v["space"], v["hsv"], v["hsv_tol"], v["rgb"], v["rgb_tol"]
    SPEED, STEER_GAIN, CROP_TOP, CROP_SIDES = v["speed"], v["gain"], v["crop"], v["crop_sides"]
    if (v["pan"], v["tilt"]) != (CAMERA_PAN, CAMERA_TILT):
        CAMERA_PAN, CAMERA_TILT = v["pan"], v["tilt"]
        look(CAMERA_PAN, CAMERA_TILT)
    color = LINE_RGB if SPACE == "rgb" else LINE_HSV
    tol = RGB_TOL if SPACE == "rgb" else HSV_TOL
    print(f"settings applied: speed {SPEED}, gain {STEER_GAIN}, {SPACE} {color} tol {tol}")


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
apply_settings()          # also aims the camera (pan/tilt from settings.json)
threading.Thread(target=_serve_view, daemon=True).start()
print("following the line — press Stop (Ctrl+C) to end")

steering = 0.0
frame = 0
try:
    while True:
        t0 = time.time()
        apply_settings()
        img = camera(CAMERA_W, CAMERA_H)
        offset, mask = find_line(img)

        if offset is None:
            # line lost: turn hard toward the side it was last seen on
            steering = 20.0 if steering >= 0 else -20.0
            drive(SPEED, steering)
            print("line lost — searching")
        else:
            steering = max(-20.0, min(20.0, -offset * STEER_GAIN))
            drive(SPEED, steering)
            print(f"offset {offset:+.2f}  steering {steering:+.1f}")

        # feed the live view (every 3rd frame: the mask drawn over the
        # dimmed camera image, so it is clear what the rule picked)
        report = {"found": offset is not None,
                  "offset": offset if offset is not None else 0.0,
                  "steering": steering,
                  "speed": SPEED,
                  "crop": CROP_TOP,
                  "crop_sides": CROP_SIDES}
        if frame % 3 == 0:
            view = cv2.addWeighted(cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR), 0.7,
                                   img, 0.4, 0)
            report["mask"] = base64.b64encode(
                cv2.imencode(".jpg", view)[1]).decode()
        report_view(**report)

        frame += 1
        time.sleep(max(0.0, 1 / 15 - (time.time() - t0)))
except KeyboardInterrupt:
    pass
finally:
    drive(0, 0)
    print("stopped")
