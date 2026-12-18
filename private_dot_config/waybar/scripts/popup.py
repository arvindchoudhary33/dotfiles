import fcntl
import os
import re
import subprocess
import sys
from pathlib import Path

THEME_CSS = Path.home() / ".config/theme/.current/waybar.css"


def theme():
    return dict(re.findall(r"@define-color\s+(\w+)\s+(#[0-9a-fA-F]{6})", THEME_CSS.read_text()))


def rofi_theme(width=580, lines=12):
    c = theme()
    return f"""
    * {{ background-color: transparent; text-color: {c['fg']}; font: "JetBrainsMono Nerd Font 13"; }}
    window {{ background-color: {c['bg']}; location: southeast; anchor: southeast; x-offset: -8px; y-offset: -44px; width: {width}px;
             border: 2px; border-color: {c['overlay']}; border-radius: 12px; padding: 6px; }}
    mainbox {{ spacing: 6px; }}
    inputbar {{ background-color: {c['surface']}; border-radius: 8px; padding: 8px 12px; children: [prompt, entry]; }}
    prompt {{ background-color: transparent; text-color: {c['iris']}; margin: 0 8px 0 0; }}
    entry {{ background-color: transparent; text-color: {c['fg']}; placeholder-color: {c['muted']}; }}
    listview {{ lines: {lines}; fixed-height: false; scrollbar: false; spacing: 2px; }}
    element {{ padding: 7px 12px; border-radius: 8px; }}
    element normal.normal, element alternate.normal {{ background-color: transparent; text-color: {c['fg']}; }}
    element normal.active, element alternate.active {{ background-color: transparent; text-color: {c['foam']}; }}
    element selected.normal, element selected.active {{ background-color: {c['iris']}; text-color: {c['bg']}; }}
    element-text {{ background-color: transparent; text-color: inherit; }}
    element-icon {{ background-color: transparent; }}
    message {{ background-color: {c['surface']}; border-radius: 8px; padding: 8px 12px; }}
    textbox {{ background-color: transparent; text-color: {c['muted']}; }}
    """


def rofi(lines, prompt, password=False, active=None, message=None, width=580, max_lines=12):
    cmd = ["rofi", "-no-config", "-dmenu", "-i", "-p", prompt, "-theme-str", rofi_theme(width, max_lines), "-no-custom",
           "-hover-select", "-me-select-entry", "", "-me-accept-entry", "MousePrimary"]
    if password:
        cmd = [x for x in cmd if x != "-no-custom"] + ["-password"]
    if active is not None:
        cmd += ["-a", str(active), "-selected-row", str(active)]
    if message:
        cmd += ["-mesg", message]
    out = subprocess.run(cmd, input="\n".join(lines), capture_output=True, text=True)
    return out.stdout.rstrip("\n") if out.returncode == 0 else None


def notify(tag, title, body, urgency="normal"):
    subprocess.run(["notify-send", "-u", urgency, "-h", f"string:x-canonical-private-synchronous:{tag}", title, body])


def single_instance(name):
    lock = open(Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / f"{name}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        subprocess.run(["pkill", "-x", "rofi"])
        sys.exit(0)
    return lock
