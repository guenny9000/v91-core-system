"""MyApp — a small web app of your own, shown in the robot's MY APP panel.

    python3 ~/physicar_ws/tutorials/myapp/app.py        (the Tutorials tab's ▶ button types this)

Every robot app is these three things:
  1. a web server on port 5000 — whatever listens there is shown at /myapp/ (the App's
     MY APP panel, the robot's own screen);
  2. a page (index.html, next to this file) that reads the robot LIVE — one server-sent
     stream from the robot's Web API, straight from the browser;
  3. a button that makes the robot DO something — the page asks this server, this server
     asks the robot's Web API (POST /speed).
Copy this folder into one of your own (for example ~/physicar_ws/myapp/) and make it yours.
"""
import os

import requests
from flask import Flask, jsonify, request, send_from_directory

ROBOT = "http://localhost"          # the robot's Web API — the same address on the simulator and the robot
HERE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=None)


@app.get("/")
def index():
    """The page. nginx strips /myapp/, so the page sees itself at / and links relatively."""
    return send_from_directory(HERE, "index.html")


@app.post("/nudge")
def nudge():
    """The page's button: drive forward for half a second (speed in m/s, duration in s)."""
    body = request.get_json(silent=True) or {}
    speed = max(-0.5, min(0.5, float(body.get("speed", 0.3))))
    r = requests.post(ROBOT + "/speed", json={"value": speed, "duration": 0.5}, timeout=2)
    return jsonify(ok=r.ok, speed=speed)


@app.get("/battery")
def battery():
    """Using the Web API from Python: ask the robot, hand the answer to the page."""
    return jsonify(requests.get(ROBOT + "/battery", timeout=2).json())


if __name__ == "__main__":
    app.run(port=5000)   # port 5000 = the MY APP panel
