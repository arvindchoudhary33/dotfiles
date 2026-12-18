#!/usr/bin/env python3
import array
import math
import subprocess

RATE = 16000
SECONDS = 2


def notify(title, body, urgency="normal"):
    subprocess.run(
        ["notify-send", "-u", urgency, "-h", "string:x-canonical-private-synchronous:mic-test", title, body],
        timeout=3,
    )


def main():
    muted = subprocess.run(["pactl", "get-source-mute", "@DEFAULT_SOURCE@"], capture_output=True, text=True).stdout
    if "yes" in muted:
        notify("Microphone muted", "Unmute it first, then test again.", "critical")
        return

    notify("Microphone test", f"Speak now — recording {SECONDS}s…", "low")
    proc = subprocess.Popen(
        ["parec", "-d", "@DEFAULT_SOURCE@", "--format=s16le", f"--rate={RATE}", "--channels=1"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    raw = proc.stdout.read(RATE * 2 * SECONDS)
    proc.kill()

    samples = array.array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    if not samples:
        notify("Microphone test failed", "No audio received from the default input.", "critical")
        return

    peak = max(abs(s) for s in samples) / 32768
    rms = math.sqrt(sum(s * s for s in samples) / len(samples)) / 32768
    db = 20 * math.log10(rms) if rms > 0 else -120
    source = subprocess.run(["pactl", "get-default-source"], capture_output=True, text=True).stdout.strip()

    if peak < 0.005:
        notify("Microphone: no signal", f"Peak {peak:.1%}. Silence, or the mic is dead / wrong input.\n{source}", "critical")
    else:
        notify("Microphone is working", f"Peak {peak:.0%} · level {db:.0f} dB\n{source}")


main()
