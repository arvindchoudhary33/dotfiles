#!/usr/bin/env python3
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
POWER_OFF = "󰂲  Turn Bluetooth off"
PAIR_NEW = "󰐕  Pair a new device…"
CONNECT = "󰂱  Connect"
DISCONNECT = "󰂲  Disconnect"
FIX = "󰑓  Fix: reset pairing & reconnect"
FORGET = "󰆴  Forget device"


def btctl(*args, timeout=20):
    try:
        return subprocess.run(["bluetoothctl", *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 1, "", "timed out")


def last_line(*results):
    text = "\n".join(r.stdout + r.stderr for r in results).strip()
    return text.splitlines()[-1] if text else "no response"


def powered():
    return "Powered: yes" in btctl("show").stdout


def info(mac):
    fields = {}
    for line in btctl("info", mac).stdout.splitlines():
        key, _, value = line.strip().partition(": ")
        fields[key] = value
    return fields


def paired_devices():
    devices = []
    for line in btctl("devices", "Paired").stdout.splitlines():
        _, mac, name = line.split(" ", 2)
        fields = info(mac)
        devices.append({
            "mac": mac,
            "name": name,
            "connected": fields.get("Connected") == "yes",
            "trusted": fields.get("Trusted") == "yes",
            "icon": ICONS.get(fields.get("Icon", ""), "󰂯"),
        })
    return sorted(devices, key=lambda d: (not d["connected"], d["name"].lower()))


def connect(dev):
    notify("bt", "Bluetooth", f"Connecting to {dev['name']}…", "low")
    btctl("trust", dev["mac"])
    result = btctl("connect", dev["mac"])
    if "Connection successful" in result.stdout:
        notify("bt", "Bluetooth connected", dev["name"])
        return
    notify("bt", f"Could not connect to {dev['name']}",
           f"{last_line(result)}\nIf it is connected to another device, disconnect it there "
           "(or turn that device's Bluetooth off) and try again. Still stuck: use "
           "'Fix: reset pairing & reconnect'.", "critical")


def disconnect(dev):
    btctl("disconnect", dev["mac"])
    notify("bt", "Bluetooth disconnected", dev["name"])


def forget(dev):
    btctl("disconnect", dev["mac"])
    btctl("remove", dev["mac"])
    notify("bt", "Bluetooth device forgotten", dev["name"])


def fix(dev):
    mac = dev["mac"]
    notify("bt", f"Resetting {dev['name']}", "Put the device in PAIRING mode now (hold its pairing button).")
    btctl("disconnect", mac)
    btctl("remove", mac)
    scanner = subprocess.Popen(["bluetoothctl", "--timeout", "40", "scan", "on"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    found = False
    for _ in range(40):
        if mac in btctl("devices").stdout:
            found = True
            break
        time.sleep(1)
    scanner.terminate()
    if not found:
        notify("bt", f"{dev['name']} not found", "It did not show up. Is it in pairing mode? Try again.", "critical")
        return
    paired = btctl("--agent", "NoInputNoOutput", "pair", mac, timeout=30)
    btctl("trust", mac)
    result = btctl("connect", mac)
    if "Connection successful" in result.stdout:
        notify("bt", "Bluetooth re-paired and connected", dev["name"])
    else:
        notify("bt", f"Re-pairing {dev['name']} failed", last_line(paired, result), "critical")


def device_menu(dev):
    lines = [DISCONNECT if dev["connected"] else CONNECT, FIX, FORGET]
    state = "connected" if dev["connected"] else "not connected"
    trust = "" if dev["trusted"] else "  ·  not trusted yet (connect will fix)"
    choice = rofi(lines, dev["name"], message=f"{state}{trust}")
    action = {CONNECT: connect, DISCONNECT: disconnect, FIX: fix, FORGET: forget}.get(choice)
    if action:
        action(dev)


def main():
    if not powered():
        if rofi([POWER_ON], "Bluetooth", message="Bluetooth is off") == POWER_ON:
            btctl("power", "on")
        return

    devices = paired_devices()
    lines = [f"{d['icon']}  {'●' if d['connected'] else '○'}  {d['name']}" for d in devices]
    active = next((i for i, d in enumerate(devices) if d["connected"]), None)
    lines += [PAIR_NEW, POWER_OFF]

    choice = rofi(lines, "Bluetooth", active=active, message="● connected   ○ paired, not connected")
    if choice is None:
        return
    if choice == POWER_OFF:
        btctl("power", "off")
    elif choice == PAIR_NEW:
        subprocess.Popen(["blueman-manager"])
    else:
        device_menu(devices[lines.index(choice)])


lock = single_instance("bt-menu")
main()
