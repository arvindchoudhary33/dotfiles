#!/usr/bin/env python3
import re
import subprocess

from popup import notify, rofi, single_instance

ICONS = ["󰤟", "󰤢", "󰤥", "󰤨"]
EDITOR = "󰒓  Saved networks & advanced settings…"


def nmcli(*args):
    return subprocess.run(["nmcli", *args], capture_output=True, text=True)


def split_terse(line):
    return [p.replace("\\:", ":") for p in re.split(r"(?<!\\):", line)]


def scan():
    rows = {}
    for line in nmcli("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "no").stdout.splitlines():
        in_use, ssid, signal, security = split_terse(line)
        if not ssid.strip():
            continue
        row = {"ssid": ssid, "signal": int(signal or 0), "security": security.strip(), "active": in_use.strip() == "*"}
        old = rows.get(ssid)
        if old is None or row["active"] or (not old["active"] and row["signal"] > old["signal"]):
            rows[ssid] = row
    return sorted(rows.values(), key=lambda r: (not r["active"], -r["signal"]))


def saved_profiles():
    return {split_terse(l)[0] for l in nmcli("-t", "-f", "NAME", "connection", "show").stdout.splitlines()}


def connect(net):
    ssid = net["ssid"]
    if ssid in saved_profiles():
        result = nmcli("connection", "up", "id", ssid)
    elif not net["security"] or net["security"] == "--":
        result = nmcli("dev", "wifi", "connect", ssid)
    else:
        password = rofi([], f"Password for {ssid}", password=True)
        if not password:
            return
        result = nmcli("dev", "wifi", "connect", ssid, "password", password)
    if result.returncode == 0:
        notify("wifi", "Wi-Fi connected", ssid)
    else:
        notify("wifi", "Wi-Fi connection failed", (result.stderr or result.stdout).strip(), "critical")


def main():
    enabled = nmcli("radio", "wifi").stdout.strip() == "enabled"
    if not enabled:
        choice = rofi(["󰖩  Turn Wi-Fi on", EDITOR], "Wi-Fi", message="Wi-Fi is off")
        if choice and choice.startswith("󰖩"):
            nmcli("radio", "wifi", "on")
        elif choice == EDITOR:
            subprocess.Popen(["nm-connection-editor"])
        return

    subprocess.Popen(["nmcli", "dev", "wifi", "rescan"], stderr=subprocess.DEVNULL)
    networks = scan()
    saved = saved_profiles()

    lines, index_active = [], None
    for i, n in enumerate(networks):
        icon = ICONS[min(n["signal"] // 25, 3)]
        lock = "󰌾" if n["security"] and n["security"] != "--" else "  "
        mark = "  ✓" if n["active"] else ("  ★" if n["ssid"] in saved else "")
        lines.append(f"{icon}  {lock} {n['ssid']}{mark}")
        if n["active"]:
            index_active = i
    lines += ["󰑓  Rescan", "󰖪  Turn Wi-Fi off", EDITOR]

    choice = rofi(lines, "Wi-Fi", active=index_active, message="★ saved   ✓ connected")
    if choice is None:
        return
    if choice.endswith("Rescan"):
        nmcli("dev", "wifi", "rescan")
        main()
    elif choice.startswith("󰖪"):
        nmcli("radio", "wifi", "off")
    elif choice == EDITOR:
        subprocess.Popen(["nm-connection-editor"])
    else:
        selected = lines.index(choice)
        if selected < len(networks) and not networks[selected]["active"]:
            connect(networks[selected])


lock = single_instance("wifi-menu")
main()
