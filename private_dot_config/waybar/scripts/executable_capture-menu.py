#!/usr/bin/env python3
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

from popup import notify, rofi, single_instance

SCREENSHOT = str(Path.home() / ".local/bin/screenshot")
OUT_DIR = Path.home() / "Videos" / "Recordings"
SHOT_REGION = "󰆞  Screenshot: region"
SHOT_SCREEN = "󰍹  Screenshot: screen"
REC_SCREEN = "󰑊  Record: screen"
REC_REGION = "󰩭  Record: region"
NO_AUDIO = "󰖁  No audio"
SYSTEM_AUDIO = "󰓃  System sound"
MIC_AUDIO = "󰍬  Microphone"

RECORD_AND_NOTIFY = (
    'if wf-recorder "$@"; then notify-send -i video-x-generic "Recording saved" "$OUT"; '
    'else notify-send -u critical "Recording failed" "wf-recorder exited with an error"; fi; '
    "pkill -RTMIN+12 -x waybar"
)


def pactl(*args):
    return subprocess.run(["pactl", *args], capture_output=True, text=True).stdout.strip()


def focused_output():
    outputs = json.loads(subprocess.run(["swaymsg", "-t", "get_outputs"], capture_output=True, text=True).stdout)
    return next(o["name"] for o in outputs if o["focused"])


def region():
    return subprocess.run(["slurp"], capture_output=True, text=True).stdout.strip()


def start_recording(area_args, audio_source):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{datetime.now():%Y-%m-%d_%H-%M-%S}.mp4"
    args = [*area_args, "-f", str(out)]
    if audio_source:
        args.append(f"--audio={audio_source}")
    subprocess.Popen(["sh", "-c", RECORD_AND_NOTIFY, "wf-recorder", *args], env={**os.environ, "OUT": str(out)},
                     start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["sleep", "0.5"])
    subprocess.run(["pkill", "-RTMIN+12", "-x", "waybar"])


def record(want_region):
    audio = rofi([NO_AUDIO, SYSTEM_AUDIO, MIC_AUDIO], "Audio")
    if audio is None:
        return
    source = {SYSTEM_AUDIO: pactl("get-default-sink") + ".monitor", MIC_AUDIO: pactl("get-default-source")}.get(audio)
    if want_region:
        geometry = region()
        if not geometry:
            return
        area = ["-g", geometry]
    else:
        area = ["-o", focused_output()]
    start_recording(area, source)


if subprocess.run(["pgrep", "-x", "wf-recorder"], capture_output=True).returncode == 0:
    subprocess.run(["pkill", "-INT", "-x", "wf-recorder"])
    raise SystemExit

lock = single_instance("capture-menu")
choice = rofi([SHOT_REGION, SHOT_SCREEN, REC_SCREEN, REC_REGION], "Capture",
              message="press the same key while recording to stop")
if choice == SHOT_REGION:
    subprocess.Popen([SCREENSHOT, "region"], start_new_session=True)
elif choice == SHOT_SCREEN:
    subprocess.Popen([SCREENSHOT], start_new_session=True)
elif choice in (REC_SCREEN, REC_REGION):
    record(choice == REC_REGION)
