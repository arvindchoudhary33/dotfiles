#!/usr/bin/env python3
import re
import subprocess
import time

from popup import notify, rofi, single_instance

ICONS = {
    "audio-headset": "󰋎",
    "audio-headphones": "󰋋",
    "audio-card": "󰓃",
    "input-keyboard": "󰌌",
    "input-mouse": "󰍽",
    "input-gaming": "󰊴",
    "phone": "󰏲",
}
POWER_ON = "󰂯  Turn Bluetooth on"
RECOVER = "󰑓  Recover adapter"
SCAN = "󰍉  Scan for new devices…"
RESCAN = "󰑓  Scan again"
CONNECT = "󰂱  Connect"
DISCONNECT = "󰂲  Disconnect"
FIX = "󰑓  Fix: reset pairing & reconnect"
FORGET = "󰆴  Forget device"
SCAN_SECONDS = 8
SCAN_LIMIT = 120


def btctl(*args, timeout=20):
    try:
        return subprocess.run(["bluetoothctl", *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 1, "", "timed out")


def last_line(*results):
    text = "\n".join(r.stdout + r.stderr for r in results).strip()
    return text.splitlines()[-1] if text else "no response"


def controller_present():
    out = btctl("show").stdout
    return "Controller" in out and "No default controller" not in out


def blocked():
    out = subprocess.run(["rfkill", "list", "bluetooth"], capture_output=True, text=True).stdout
    return "Soft blocked: yes" in out


def powered():
    return "Powered: yes" in btctl("show").stdout


def info(mac):
    fields = {}
    for line in btctl("info", mac).stdout.splitlines():
        key, _, value = line.strip().partition(": ")
        fields[key] = value
    return fields


def device_lines(*filters):
    for line in btctl("devices", *filters).stdout.splitlines():
        parts = line.split(" ", 2)
        if len(parts) == 3 and parts[0] == "Device":
            yield parts[1], parts[2]


def paired_devices():
    devices = []
    for mac, name in device_lines("Paired"):
        fields = info(mac)
        devices.append({
            "mac": mac,
            "name": name,
            "connected": fields.get("Connected") == "yes",
            "trusted": fields.get("Trusted") == "yes",
            "icon": ICONS.get(fields.get("Icon", ""), "󰂯"),
        })
    return sorted(devices, key=lambda d: (not d["connected"], d["name"].lower()))


def nearby_devices():
    paired = {mac for mac, _ in device_lines("Paired")}
    found = []
    for mac, name in device_lines():
        if mac in paired or name == mac.replace(":", "-"):
            continue
        fields = info(mac)
        match = re.search(r"\((-?\d+)\)", fields.get("RSSI", ""))
        found.append({
            "mac": mac,
            "name": name,
            "icon": ICONS.get(fields.get("Icon", ""), "󰂯"),
            "rssi": int(match.group(1)) if match else None,
        })
    return sorted(found, key=lambda d: d["rssi"] if d["rssi"] is not None else -999, reverse=True)


def start_scan():
    return subprocess.Popen(["bluetoothctl", "--timeout", str(SCAN_LIMIT), "scan", "on"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def recover():
    notify("bt", "Bluetooth", "Recovering the adapter…", "low")
    subprocess.run(["rfkill", "unblock", "bluetooth"])
    for _ in range(15):
        if controller_present():
            btctl("power", "on")
            notify("bt", "Bluetooth recovered", "The adapter is back on.")
            return
        time.sleep(1)
    notify("bt", "Adapter did not come back",
           "Reboot, or try again in a moment. Avoid turning Bluetooth off — this adapter can hang when powered down.",
           "critical")


def connect(dev):
    notify("bt", "Bluetooth", f"Connecting to {dev['name']}…", "low")
    btctl("trust", dev["mac"])
    result = btctl("connect", dev["mac"])
    if "Connection successful" in result.stdout:
        notify("bt", "Bluetooth connected", dev["name"])
        return True
    notify("bt", f"Could not connect to {dev['name']}",
           f"{last_line(result)}\nIf it is connected to another device, disconnect it there "
           "(or turn that device's Bluetooth off) and try again. Still stuck: use "
           "'Fix: reset pairing & reconnect'.", "critical")
    return False


def disconnect(dev):
    btctl("disconnect", dev["mac"])
    notify("bt", "Bluetooth disconnected", dev["name"])


def forget(dev):
    btctl("disconnect", dev["mac"])
    btctl("remove", dev["mac"])
    notify("bt", "Bluetooth device forgotten", dev["name"])


def pair(dev):
    notify("bt", f"Pairing {dev['name']}…", "Keep it in pairing mode.", "low")
    paired = btctl("--agent", "NoInputNoOutput", "pair", dev["mac"], timeout=30)
    if "Pairing successful" not in paired.stdout:
        notify("bt", f"Pairing {dev['name']} failed",
               f"{last_line(paired)}\nIs it in pairing mode and close by?", "critical")
        return
    connect(dev)


def fix(dev):
    mac = dev["mac"]
    notify("bt", f"Resetting {dev['name']}", "Put the device in PAIRING mode now (hold its pairing button).")
    btctl("disconnect", mac)
    btctl("remove", mac)
    scanner = start_scan()
    try:
        for _ in range(40):
            if any(found == mac for found, _ in device_lines()):
                pair(dev)
                return
            time.sleep(1)
        notify("bt", f"{dev['name']} not found", "It did not show up. Is it in pairing mode? Try again.", "critical")
    finally:
        scanner.terminate()


def scan_menu():
    scanner = start_scan()
    try:
        notify("bt", "Scanning…", "Put the device in pairing mode.", "low")
        time.sleep(SCAN_SECONDS)
        while True:
            if scanner.poll() is not None:
                scanner = start_scan()
            found = nearby_devices()
            lines = [f"{d['icon']}  {d['name']}" + (f"  ({d['rssi']} dBm)" if d["rssi"] is not None else "")
                     for d in found] + [RESCAN]
            message = "strongest signal first" if found else "No new devices found — is it in pairing mode?"
            choice = rofi(lines, "Nearby", message=message)
            if choice is None:
                return
            if choice == RESCAN:
                notify("bt", "Scanning…", "Looking for devices again.", "low")
                time.sleep(SCAN_SECONDS)
                continue
            pair(found[lines.index(choice)])
            return
    finally:
        scanner.terminate()


def device_menu(dev):
    lines = [DISCONNECT if dev["connected"] else CONNECT, FIX, FORGET]
    state = "connected" if dev["connected"] else "not connected"
    trust = "" if dev["trusted"] else "  ·  not trusted yet (connect will fix)"
    choice = rofi(lines, dev["name"], message=f"{state}{trust}")
    action = {CONNECT: connect, DISCONNECT: disconnect, FIX: fix, FORGET: forget}.get(choice)
    if action:
        action(dev)


def main():
    if not controller_present() or blocked():
        message = "Bluetooth adapter is missing or blocked"
        if rofi([RECOVER], "Bluetooth", message=message) == RECOVER:
            recover()
        return
    if not powered():
        if rofi([POWER_ON], "Bluetooth", message="Bluetooth is off") == POWER_ON:
            btctl("power", "on")
        return

    devices = paired_devices()
    lines = [f"{d['icon']}  {'●' if d['connected'] else '○'}  {d['name']}" for d in devices] + [SCAN]
    active = next((i for i, d in enumerate(devices) if d["connected"]), None)

    choice = rofi(lines, "Bluetooth", active=active, message="● connected   ○ paired, not connected")
    if choice is None:
        return
    if choice == SCAN:
        scan_menu()
    else:
        device_menu(devices[lines.index(choice)])


lock = single_instance("bt-menu")
main()
