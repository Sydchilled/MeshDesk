"""Turn a message into a Morse code sound file."""

import math
import struct
import wave

CODE = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,?/=",
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- "
    ".-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----. "
    ".-.-.- --..-- ..--.. -..-. -...-".split()))
RATE = 8000


def elements(text):
    """List of (tone_on, units) using standard Morse spacing."""
    out = []
    for word in text.upper().split():
        letters = [CODE[c] for c in word if c in CODE]
        for i, letter in enumerate(letters):
            for j, mark in enumerate(letter):
                out.append((True, 1 if mark == "." else 3))
                if j < len(letter) - 1:
                    out.append((False, 1))
            if i < len(letters) - 1:
                out.append((False, 3))
        if letters:
            out.append((False, 7))
    return out


def write_wav(path, text, wpm=18, tone=650):
    unit = 1.2 / wpm
    ramp = int(RATE * 0.005)  # soft edges, so no key clicks
    samples = bytearray()
    for on, units in elements(text):
        count = int(RATE * unit * units)
        for i in range(count):
            level = min(1.0, i / ramp, (count - i) / ramp) if on else 0.0
            samples += struct.pack("<h", int(12000 * level * math.sin(2 * math.pi * tone * i / RATE)))
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(bytes(samples))
