#!/usr/bin/env python3
import json
import subprocess

from popup import notify, rofi, single_instance

MIXER = "󰒓  Open mixer…"
ICONS = {"bluetooth": "󰂱", "usb": "󰕓", "hdmi": "󰡁", "builtin": "󰓃"}


def pactl(*args):
    out = subprocess.run(["pactl", "--format=json", *args], capture_output=True, text=True, timeout=3)
    return json.loads(out.stdout)


def kind(sink):
    bus = sink["properties"].get("device.bus", "")
    if sink["name"].startswith("bluez_") or bus == "bluetooth":
        return "bluetooth"
    if bus == "usb":
        return "usb"
    return "hdmi" if "hdmi" in sink["name"].lower() else "builtin"


def volume(sink):
    values = [int(v["value_percent"].rstrip("%")) for v in sink["volume"].values()]
    return values[0] if values else 0


def select(sink):
    subprocess.run(["pactl", "set-default-sink", sink["name"]])
    for stream in pactl("list", "sink-inputs"):
        subprocess.run(["pactl", "move-sink-input", str(stream["index"]), sink["name"]])
    notify("output", "Output changed", sink["description"])


def main():
    default = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True).stdout.strip()
    sinks = pactl("list", "sinks")

    lines, active = [], None
    for i, s in enumerate(sinks):
        mark = "✓" if s["name"] == default else " "
        muted = "  󰝟 muted" if s["mute"] else ""
        lines.append(f"{ICONS[kind(s)]} {mark} {volume(s):>3}%{muted}  {s['description']}")
        if s["name"] == default:
            active = i
    current = next((s for s in sinks if s["name"] == default), None)
    toggle = "󰝟  Unmute output" if current and current["mute"] else "󰝟  Mute output"
    lines += [toggle, MIXER]

    choice = rofi(lines, "Output", active=active, message="✓ current · playing audio moves with the switch")
    if choice is None:
        return
    if choice == toggle:
        subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"])
    elif choice == MIXER:
        subprocess.Popen(["pavucontrol"])
    else:
        selected = lines.index(choice)
        if sinks[selected]["name"] != default:
            select(sinks[selected])


lock = single_instance("output-menu")
main()
