#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

from popup import notify, rofi, single_instance

TEST = "󰓃  Test microphone level"
MIXER = "󰒓  Open mixer…"
ICONS = {"bluetooth": "󰂱", "usb": "󰕓", "builtin": "󰍬"}


def pactl(*args):
    out = subprocess.run(["pactl", "--format=json", *args], capture_output=True, text=True, timeout=3)
    return json.loads(out.stdout)


def kind(source):
    bus = source["properties"].get("device.bus", "")
    if source["name"].startswith("bluez_") or bus == "bluetooth":
        return "bluetooth"
    return "usb" if bus == "usb" else "builtin"


def volume(source):
    values = [int(v["value_percent"].rstrip("%")) for v in source["volume"].values()]
    return values[0] if values else 0


def select(source):
    subprocess.run(["pactl", "set-default-source", source["name"]])
    for stream in pactl("list", "source-outputs"):
        subprocess.run(["pactl", "move-source-output", str(stream["index"]), source["name"]])
    notify("mic", "Microphone changed", source["description"])


def main():
    default = subprocess.run(["pactl", "get-default-source"], capture_output=True, text=True).stdout.strip()
    sources = [s for s in pactl("list", "sources") if s["properties"].get("device.class") != "monitor"]

    lines, active = [], None
    for i, s in enumerate(sources):
        mark = "✓" if s["name"] == default else " "
        muted = "  󰍭 muted" if s["mute"] else ""
        lines.append(f"{ICONS[kind(s)]} {mark} {volume(s):>3}%{muted}  {s['description']}")
        if s["name"] == default:
            active = i
    current = next((s for s in sources if s["name"] == default), None)
    toggle = "󰍭  Unmute microphone" if current and current["mute"] else "󰍭  Mute microphone"
    lines += [toggle, TEST, MIXER]

    choice = rofi(lines, "Microphone", active=active,
                  message="✓ current · headset mics only show on the call profile")
    if choice is None:
        return
    if choice == toggle:
        subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"])
    elif choice == TEST:
        subprocess.Popen([str(Path(__file__).parent / "mic-test.py")])
    elif choice == MIXER:
        subprocess.Popen(["pavucontrol", "--tab=4"])
    else:
        selected = lines.index(choice)
        if sources[selected]["name"] != default:
            select(sources[selected])
        subprocess.run(["pkill", "-RTMIN+11", "-x", "waybar"])


lock = single_instance("mic-menu")
main()
