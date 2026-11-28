#!/usr/bin/env python3
"""Cuts the key, space, backspace and carriage sounds from a real typewriter.

    python3 tools/cut_sounds.py WWS_Typewriter.ogg     # writes app/sounds/

The source is "WWS Typewriter" on Wikimedia Commons: an Erika 5 from 1940,
recorded by Konrad Gutkowski for Work With Sounds, CC BY 4.0
(https://commons.wikimedia.org/wiki/File:WWS_Typewriter.ogg). The cuts below
are fixed times in that file, so running this again writes the same sounds.
Needs ffmpeg on the PATH to decode it; the plugin itself never runs this.

The bell and the goal chime stay synthesized (tools/make_sounds.py).
"""
import array
import os
import subprocess
import sys
import wave

RATE = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "app", "sounds")

# name: (start second, length in seconds, peak to scale to)
# Starts sit 3 ms before each hit. Keys are the cleanest single strikes;
# space is the soft, low thud between words; strike (backspace) is a
# lighter, duller key; return is the ratchet and the stop.
CUTS = {
    "key1":   (6.705, 0.12, 0.80),
    "key2":   (7.076, 0.12, 0.80),
    "key3":   (8.242, 0.12, 0.80),
    "key4":   (10.240, 0.12, 0.80),
    "key5":   (12.727, 0.12, 0.80),
    "key6":   (15.206, 0.12, 0.80),
    "key7":   (16.777, 0.12, 0.80),
    "space":  (6.126, 0.15, 0.60),
    "strike": (4.107, 0.12, 0.65),
    "return": (20.480, 1.30, 0.70),
}


def decode(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(RATE),
                          "-f", "s16le", "-"], check=True, capture_output=True).stdout
    return array.array("h", raw)


def cut(src, start, length, peak):
    a = int(start * RATE)
    xs = [s / 32768 for s in src[a:a + int(length * RATE)]]
    top = max(abs(x) for x in xs) or 1.0
    k = peak / top
    fin, fout = int(0.002 * RATE), int(min(0.04, length / 4) * RATE)
    n = len(xs)
    out = array.array("h")
    for i, x in enumerate(xs):
        g = k
        if i < fin:
            g *= i / fin
        if i >= n - fout:
            g *= (n - 1 - i) / fout
        out.append(max(-32767, min(32767, int(round(x * g * 32767)))))
    return out


def main(source, out_dir=OUT):
    src = decode(source)
    os.makedirs(out_dir, exist_ok=True)
    made = []
    for name, (start, length, peak) in CUTS.items():
        path = os.path.join(out_dir, name + ".wav")
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(cut(src, start, length, peak).tobytes())
        made.append(path)
    return made


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else OUT):
        print(os.path.relpath(p))
