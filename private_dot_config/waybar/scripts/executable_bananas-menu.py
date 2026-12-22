#!/usr/bin/env python3
import json
import os
import socket
import subprocess
from pathlib import Path

from popup import notify, rofi, single_instance

SOCKET = Path(os.environ["XDG_RUNTIME_DIR"]) / "buildbananas" / "bananad.sock"
BANANA = "🍌"


def projects():
    with socket.socket(socket.AF_UNIX) as bananad:
        bananad.settimeout(10)
        bananad.connect(str(SOCKET))
        bananad.sendall(b'{"jsonrpc":"2.0","id":1,"method":"projects.list"}\n')
        return json.loads(bananad.makefile().readline())["result"]


def needing(project):
    counts = project["counts"] or {}
    return counts.get("waiting", 0) + counts.get("failed", 0)


def label(project):
    counts = project["counts"]
    if counts is None:
        return f"{BANANA}  {project['name']}  ·  {project['error']}"
    said = [f"{counts[name]} {name}" for name in ("waiting", "failed", "running") if counts[name]]
    return f"{BANANA}  {project['name']}" + (f"  ·  {', '.join(said)}" if said else "")


single_instance("bananas-menu")
try:
    entries = sorted(projects(), key=lambda project: (-needing(project), project["name"]))
except OSError as error:
    notify("bananas", "buildbananas", f"bananad is not running: {error}", "critical")
    raise SystemExit(1)
if not entries:
    notify("bananas", "buildbananas", "No projects yet: run buildbananas in a repo once.", "low")
    raise SystemExit(0)

chosen = rofi([label(project) for project in entries], "Project", width=520)
if chosen is not None:
    path = next(project["path"] for project in entries if label(project) == chosen)
    subprocess.Popen(
        ["kitty", "--single-instance", "--directory", path, "buildbananas"],
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
