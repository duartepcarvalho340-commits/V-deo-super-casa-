"""Narration (Kokoro af_heart), each phrase placed on its beat. Run from the project root."""
import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

PHRASES = [  # (start s, text)
    (0.30, "One keyboard."),
    (1.90, "Built to play,"),
    (3.25, "with smooth linear switches, and eight thousand hertz polling."),
    (7.00, "Now look where the numpad used to be."),
    (9.25, "Twelve LCD keys."),
    (10.75, "Two dials."),
    (11.60, "Go live,"),
    (12.35, "mute,"),
    (12.95, "switch scenes,"),
    (13.95, "without leaving the game."),
    (15.30, "Corsair Galleon 100 SD."),
    (17.35, "Every key, a command."),
]
VOICE, SPEED, DUR = "af_heart", 1.0, 21.0

if __name__ == "__main__":
    k = Kokoro("assets/voice/kokoro-v1.0.onnx", "assets/voice/voices-v1.0.bin")
    sr = 24000; track = np.zeros(int(DUR * sr), np.float32); timing = []; prev = 0
    for t0, text in PHRASES:
        s, sr = k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
        nz = np.nonzero(np.abs(s) > 0.01)[0]; s = s[max(0, nz[0] - 240): nz[-1] + 2400]
        i = int(t0 * sr); track[i:i + len(s)] += s[:len(track) - i]
        t1 = t0 + len(s) / sr
        timing.append({"t0": t0, "t1": round(t1, 3), "text": text})
        print(f"{t0:6.2f}-{t1:6.2f} {'OVERLAP' if t0 < prev else ''} {text}"); prev = t1
    sf.write("audio/voice_en.wav", track, sr)
    json.dump(timing, open("audio/voice_timing_en.json", "w"), indent=1)
