#!/usr/bin/env python3
import subprocess

from popup import notify, rofi, single_instance

lock = single_instance("clip-menu")
rows = subprocess.run(["cliphist", "list"], capture_output=True, text=True).stdout.splitlines()
entries = {}
for row in rows:
    preview = row.partition("\t")[2].strip() or "(blank)"
    entries.setdefault(preview, row)

if not entries:
    notify("clip", "Clipboard history", "Nothing copied yet.", "low")
else:
    choice = rofi(list(entries), "Clipboard", message="click or Enter to copy")
    if choice in entries:
        decoded = subprocess.run(["cliphist", "decode"], input=(entries[choice] + "\n").encode(),
                                 capture_output=True).stdout
        subprocess.run(["wl-copy"], input=decoded, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
