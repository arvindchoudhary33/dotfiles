#!/usr/bin/env python3
import subprocess
from pathlib import Path

from popup import rofi, single_instance

LOCK = "󰌾  Lock"
SUSPEND = "󰤄  Suspend"
LOGOUT = "󰍃  Log out"
REBOOT = "󰜉  Reboot"
SHUTDOWN = "󰐥  Shut down"
YES = "󰄬  Yes, do it"
NO = "󰜺  Cancel"

COMMANDS = {
    LOCK: [str(Path.home() / ".local/bin/lock-screen")],
    SUSPEND: ["systemctl", "suspend"],
    LOGOUT: ["swaymsg", "exit"],
    REBOOT: ["systemctl", "reboot"],
    SHUTDOWN: ["systemctl", "poweroff"],
}
NEEDS_CONFIRM = {LOGOUT, REBOOT, SHUTDOWN}

lock = single_instance("power-menu")
choice = rofi(list(COMMANDS), "Power")
if choice in COMMANDS:
    label = choice.split("  ", 1)[1]
    if choice not in NEEDS_CONFIRM or rofi([YES, NO], f"{label}?") == YES:
        subprocess.Popen(COMMANDS[choice], start_new_session=True)
