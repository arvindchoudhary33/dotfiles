#!/usr/bin/env python3
import re
from pathlib import Path

from popup import rofi, single_instance

CONFIG = Path.home() / ".config/sway/config"

KEY_NAMES = {"Mod1": "Alt", "Mod4": "Super", "Return": "Enter", "Escape": "Esc", "grave": "`", "period": ".",
             "slash": "/", "space": "Space", "Left": "←", "Right": "→", "Up": "↑", "Down": "↓"}

EXEC_LABELS = [
    ("stream-menu.py", "Streaming launcher (YouTube, Netflix, Meet…)"),
    ("clip-menu.py", "Clipboard history"),
    ("capture-menu.py", "Screenshot / record menu (press again to stop)"),
    ("power-menu.py", "Power menu"),
    ("theme-menu.py", "Theme switcher"),
    ("keys-menu.py", "This keybinding list"),
    ("dropdown-terminal", "Dropdown terminal"),
    ("lock-screen", "Lock screen"),
    ("toggle-night-mode", "Toggle night light"),
    ("vicinae toggle", "App launcher"),
    ("screenshot region", "Screenshot: region"),
    ("screenshot", "Screenshot: screen"),
    ("kitty", "Terminal"),
    ("systemctl suspend", "Suspend"),
    ("swaynag", "Exit sway (asks first)"),
    ("5%+", "Volume up"),
    ("5%-", "Volume down"),
    ("set-mute", "Mute speakers"),
    ("+10%", "Brightness up"),
    ("10%-", "Brightness down"),
]
COMMAND_LABELS = {
    "kill": "Close window",
    "fullscreen toggle": "Fullscreen",
    "floating toggle": "Toggle floating",
    "focus parent": "Focus parent",
    "layout stacking": "Stacking layout",
    "layout tabbed": "Tabbed layout",
    "layout toggle split": "Toggle split layout",
    "split h": "Split horizontally",
    "split v": "Split vertically",
    "workspace back_and_forth": "Previous workspace",
    "move workspace to output left": "Move workspace to other monitor",
    "reload": "Reload sway config",
    'mode "resize"': "Resize mode (h/j/k/l, Enter to leave)",
}
RANGE = "1–10"


def label(command):
    if command.startswith("exec "):
        return next((text for part, text in EXEC_LABELS if part in command), command)
    if command in COMMAND_LABELS:
        return COMMAND_LABELS[command]
    if re.fullmatch(r"focus (left|right|up|down)", command):
        return command.capitalize()
    if re.fullmatch(r"move (left|right|up|down)", command):
        return f"Move window {command.split()[1]}"
    if re.fullmatch(r"workspace \d+", command):
        return f"Go to workspace {RANGE}"
    if re.fullmatch(r"move container to workspace \d+", command):
        return f"Move window to workspace {RANGE}"
    return command


def key_text(raw, variables):
    for name, value in variables.items():
        raw = raw.replace(name, value)
    return "+".join(KEY_NAMES.get(part, part) for part in raw.split("+"))


def read_bindings():
    variables, bindings, depth = {}, {}, 0
    for line in CONFIG.read_text().splitlines():
        line = line.strip()
        if line.startswith("set $"):
            _, name, value = line.split(None, 2)
            variables[name] = value
        elif line.endswith("{"):
            depth += 1
        elif line == "}":
            depth -= 1
        elif depth == 0 and (match := re.match(r"bindsym\s+(?:--\S+\s+)*(\S+)\s+(.+)", line)):
            text = label(match.group(2).strip())
            keys = bindings.setdefault(text, [])
            if RANGE in text:
                keys[:] = keys or [key_text(match.group(1), variables)[:-1] + "1…0"]
            else:
                keys.append(key_text(match.group(1), variables))
    return bindings


lock = single_instance("keys-menu")
rows = [f"{' / '.join(keys):<32}{text}" for text, keys in read_bindings().items()]
rofi(rows, "Keys", message="type to filter · Esc to close · Alt = Alt key, Super = Windows key", width=860, max_lines=18)
