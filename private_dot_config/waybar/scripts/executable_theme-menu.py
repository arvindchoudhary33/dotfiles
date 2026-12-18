#!/usr/bin/env python3
import configparser
import subprocess
from pathlib import Path

from popup import notify, rofi, single_instance, theme

THEME_DIR = Path.home() / ".config/theme"


def palette(path):
    parser = configparser.ConfigParser()
    parser.read(path)
    return {key: value.strip().lower() for key, value in parser["colors"].items()}


def is_current(name, current):
    colors = palette(THEME_DIR / f"{name}.ini")
    return all(colors[key] == current[key].lower() for key in ("bg", "fg", "iris", "foam"))


current = theme()
names = sorted(p.stem for p in THEME_DIR.glob("*.ini"))
lines = [f"{'●' if is_current(n, current) else '○'}  {n}" for n in names]
active = next((i for i, line in enumerate(lines) if line.startswith("●")), None)

lock = single_instance("theme-menu")
choice = rofi(lines, "Theme", active=active, message="bar, borders, notifications, prompt, tmux")
if choice:
    name = choice.split("  ", 1)[1]
    subprocess.Popen([str(Path.home() / ".local/bin/apply-theme"), name], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    notify("theme", "Theme applied", name, "low")
