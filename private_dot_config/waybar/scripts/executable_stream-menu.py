#!/usr/bin/env python3
import subprocess

from popup import rofi, single_instance

SITES = {
    "󰗃  YouTube": "https://www.youtube.com",
    "󰝆  Netflix": "https://www.netflix.com",
    "󰟴  Hotstar": "https://www.hotstar.com",
    "󰠩  Prime Video": "https://www.primevideo.com",
    "󰍬  Google Meet": "https://meet.google.com",
}
HINT = "Sharing with audio: Present → A tab → tick 'Share tab audio' if offered"

lock = single_instance("stream-menu")
choice = rofi(list(SITES), "Open", message=HINT)
if choice in SITES:
    subprocess.Popen(["firefox", "--new-window", SITES[choice]],
                     start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
