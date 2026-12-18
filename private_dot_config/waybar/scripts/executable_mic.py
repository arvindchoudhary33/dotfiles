#!/usr/bin/env python3
import json
import subprocess


def pactl(*args):
    out = subprocess.run(["pactl", "--format=json", *args], capture_output=True, text=True, timeout=3)
    return json.loads(out.stdout)


def bus_label(source):
    bus = source["properties"].get("device.bus", "")
    if source["name"].startswith("bluez_") or bus == "bluetooth":
        return "bluetooth", "Bluetooth"
    if bus == "usb":
        return "usb", "USB"
    return "builtin", "Built-in"


def emit(text, css, tooltip):
    print(json.dumps({"text": text, "class": css, "tooltip": tooltip}))


def main():
    try:
        default = subprocess.run(["pactl", "get-default-source"], capture_output=True, text=True, timeout=3).stdout.strip()
        inputs = [s for s in pactl("list", "sources") if s["properties"].get("device.class") != "monitor"]
        streams = pactl("list", "source-outputs")
    except Exception:
        emit("󰍭 error", "none", "Could not query PipeWire/PulseAudio")
        return

    current = next((s for s in inputs if s["name"] == default), None)
    if current is None:
        emit("󰍭 no mic", "none", "No input device available")
        return

    kind, label = bus_label(current)
    volumes = [v["value_percent"].rstrip("%") for v in current["volume"].values()]
    volume = int(volumes[0]) if volumes else 0
    users = sorted({s["properties"].get("application.name", "unknown") for s in streams})

    lines = [
        current["description"],
        f"{label}  ·  volume {volume}%  ·  {'MUTED' if current['mute'] else 'live'}",
        f"In use by: {', '.join(users)}" if users else "Not in use by any app",
    ]

    other_bt = [s for s in inputs if bus_label(s)[0] == "bluetooth" and s["name"] != default]
    if other_bt:
        lines.append(f"Available: {', '.join(s['description'] for s in other_bt)} (not selected)")
    lines.append("click: choose input & test · middle: mute · right: mixer")

    icon = "󰍭" if current["mute"] else "󰍬"
    css = "muted" if current["mute"] else ("inuse " if users else "") + kind
    emit(icon, css.strip(), "\n".join(lines))


main()
