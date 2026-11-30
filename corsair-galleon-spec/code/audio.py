"""Original synthwave score (120 BPM, A minor) + synthesised SFX for the Corsair spec film; ducks under the voice.
Usage: python3 code/audio.py en   -> audio/stems/mix_raw_en.wav"""
import os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
sys.path.insert(0, os.path.dirname(__file__))
from timing import DURATION, EVENTS as EV, TEXT

LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000; N = int(DURATION * SR); T = np.arange(N) / SR
rng = np.random.default_rng(7)
midi = lambda m: 440 * 2 ** ((m - 69) / 12)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def lp(x, f): return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x, axis=0)
def hp(x, f): return sosfilt(butter(2, f, "high", fs=SR, output="sos"), x, axis=0)
def bp(x, a, b): return sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x, axis=0)
def place(buf, sig, t, g=1.0, pan=0.0):
    sig = np.asarray(sig)
    if sig.ndim == 1: sig = np.stack([sig * np.sqrt(.5 - pan / 2), sig * np.sqrt(.5 + pan / 2)], 1) * 1.414
    i = int(t * SR); j = min(N, i + len(sig))
    if 0 <= i < N: buf[i:j] += sig[:j - i] * g
def reverb(x, secs=1.6, mix=.2):
    n = int(secs * SR); tt = np.arange(n) / SR
    ir = lp(rng.standard_normal((n, 2)) * np.exp(-tt * 6.9 / secs)[:, None], 6000); ir /= np.sqrt((ir ** 2).sum(0))
    return x * (1 - mix) + np.stack([fftconvolve(x[:, c], ir[:, c])[:N] for c in range(2)], 1) * mix * 2.2
def saw(f, n, detune=0.0):
    t = np.arange(n) / SR; out = 0
    for d in (-detune, 0, detune): out = out + 2 * ((t * f * (1 + d)) % 1) - 1
    return out / 3

# ---------------- score ----------------
BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT
CH = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]   # Am F C G
BASS = [33, 29, 36, 31]
music = np.zeros((N, 2))
def section_gain(t):  # breakdown under "Now look where the numpad used to be"
    if 6.9 <= t < 9.15: return 0.35
    return 1.0
# pad from the first light
for b in range(int(DURATION / BAR) + 1):
    t0 = b * BAR
    if t0 > 19.5: break
    n = int(BAR * SR * 1.15); tt = np.arange(n) / SR
    s = sum(saw(midi(m + 12), n, .004) for m in CH[b % 4]) * np.minimum(1, tt / .4) * np.exp(-tt / 4)
    place(music, lp(s, 1400 if t0 < 14 else 2600), max(t0, 0.55), .05 if t0 > 0.5 else .03, pan=0)
# bass 8ths
t = 0.55
while t < 18.7:
    n = int(BEAT / 2 * .9 * SR); f = midi(BASS[int(t // BAR) % 4])
    s = lp(saw(f, n, .002), 600 + 300 * (t > 9.15)) * env(n, .003, .12)
    place(music, s, t, .16 * section_gain(t)); t += BEAT / 2
# drums from "Built to play"
t = 2.0
while t < 18.7:
    g = section_gain(t)
    if not (6.9 <= t < 9.15):
        kk = int(.3 * SR); kt = np.arange(kk) / SR
        place(music, np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-kt * 35)) / SR) * env(kk, .001, .12), t, .55 * g)
    b = int(round(t / BEAT))
    if b % 2 == 1 and t > 3.2:
        sn = bp(rng.standard_normal(int(.2 * SR)), 1200, 6000) * env(int(.2 * SR), .001, .05)
        place(music, sn, t, .18 * g)
    for h in range(4 if t > 3.2 else 2):
        hh = hp(rng.standard_normal(int(.04 * SR)), 8000) * env(int(.04 * SR), .0005, .01)
        place(music, hh, t + h * BEAT / (4 if t > 3.2 else 2), (.05 if h % 2 else .03) * g, pan=.3)
    t += BEAT
# arpeggio (16ths) in the deck section and the resolve
k = 0; t = 9.15
while t < 18.7:
    ch = CH[int(t // BAR) % 4]; m = ch[[0, 1, 2, 1][k % 4]] + 24
    n = int(.18 * SR); s = lp(saw(midi(m), n, .003), 3500) * env(n, .002, .06)
    place(music, s, t, .045, pan=.5 * np.sin(k * .7)); t += BEAT / 4; k += 1
# final chord on the end card
n = int((DURATION - EV["dc_press"]) * SR); tt = np.arange(n) / SR
chord = sum(saw(midi(m), n, .005) for m in (45, 57, 60, 64, 69, 72))
place(music, lp(chord, 2200) * np.minimum(1, tt / .03) * np.exp(-tt / 1.4) * .06, EV["dc_press"])
music = reverb(music, 1.6, .18)

# ---------------- SFX ----------------
sfx = np.zeros((N, 2))
def thock(pitch=1.0, bright=1.0):
    n = int(.12 * SR); tt = np.arange(n) / SR
    body = np.sin(2 * np.pi * 165 * pitch * tt) * np.exp(-tt / .022)
    click = bp(rng.standard_normal(n), 1800, 7000) * np.exp(-tt / .004) * bright
    bottom = np.sin(2 * np.pi * 90 * pitch * tt) * np.exp(-tt / .04) * .5
    return body * .8 + click * .9 + bottom
def blip(f, d=.08):
    n = int(.4 * SR); tt = np.arange(n) / SR; return np.sin(2 * np.pi * f * tt) * env(n, .001, d)
def whoosh(dur=.5, f0=300, f1=4000):
    n = int(dur * SR); x = rng.standard_normal(n); out = np.zeros(n); seg = int(.01 * SR)
    for i in range(0, n, seg):
        f = f0 * (f1 / f0) ** (i / n); out[i:i + seg] = bp(x[max(0, i - 2048):i + seg], f * .7, min(f * 1.4, 20000))[-len(x[i:i + seg]):]
    return out * np.sin(np.pi * np.linspace(0, 1, n)) ** 2
def boom(d=1.2):
    n = int(d * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-tt * 8)) / SR) * env(n, .002, d / 3)
def shimmer(d=1.0, base=76):
    n = int(d * SR); tt = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * midi(base + o) * tt) for o in (0, 7, 12, 19)) * np.minimum(1, tt / .2) * np.exp(-tt / (d / 3)) / 4
# intro
place(sfx, whoosh(.45, 3000, 300), EV["esc_drop"], .22)
place(sfx, thock(.9, 1.2), EV["esc_press"], .9); place(sfx, boom(1.4), EV["esc_press"], .55); place(sfx, shimmer(1.4, 81), EV["esc_press"] + .05, .08)
for i in range(22):  # keys popping in with the ripple
    tt = EV["esc_press"] + .08 + (i / 22) ** 1.3 * 0.95
    place(sfx, thock(1.4 + .4 * rng.random(), .6), tt, .12 * (1 - i / 30), pan=-.6 + 1.2 * i / 22)
# PLAY
for i, tk in enumerate(EV["play_keys"]):
    place(sfx, thock(1.0 + .05 * i), tk, .75, pan=-.2 + .13 * i); place(sfx, whoosh(.3, 800, 5000), tk + .02, .07)
place(sfx, whoosh(.5, 400, 3000), 3.15, .12)
# switch
place(sfx, whoosh(.55, 300, 2500), EV["dive"], .18)
n = int(.2 * SR); tt = np.arange(n) / SR; place(sfx, np.sin(2 * np.pi * np.cumsum(500 + 900 * tt / .2) / SR) * env(n, .002, .05), EV["cap_lift"], .2)
place(sfx, blip(1320, .06), EV["chip_linear"], .14); place(sfx, thock(1.1, .4), EV["chip_linear"], .35)
place(sfx, blip(1760, .06), EV["chip_lube"], .12)
tk = EV["hz_start"]; i = 0
while tk < EV["hz_end"] + .3:  # accelerating switch actuations
    place(sfx, thock(1.25, .5), tk, .16, pan=.2 * np.sin(i)); rate = 4 + 26 * (tk - EV["hz_start"]) / 1.1; tk += 1 / min(30, rate); i += 1
n = int(1.2 * SR); tt = np.arange(n) / SR
riser = np.sin(2 * np.pi * np.cumsum(300 + 1800 * (tt / 1.2) ** 2) / SR) * np.minimum(1, tt / .2) * np.exp(-np.maximum(0, tt - 1.0) * 20)
place(sfx, riser, EV["hz_start"], .05); place(sfx, blip(2093, .2), EV["hz_end"], .1)
place(sfx, thock(.95, 1.1), EV["cap_back"], .7)
# numpad -> deck
place(sfx, whoosh(.8, 200, 3000), EV["pan"], .2)
for i in range(17): place(sfx, whoosh(.08, 2500, 6000) + .3 * blip(2400 + 40 * i, .008)[:int(.08 * SR)], EV["flip"] + i * .03 + .15, .1, pan=-.4 + .05 * i)
place(sfx, whoosh(.65, 500, 7000), EV["morph"], .16); place(sfx, shimmer(.9, 72), EV["morph"] + .1, .07)
place(sfx, boom(.6), EV["morph_end"], .3); place(sfx, thock(.8, .6), EV["morph_end"], .3)
for i, m in enumerate([69, 72, 74, 76, 79, 81, 84, 86, 88, 91, 93, 96]):
    place(sfx, blip(midi(m), .07), EV["lcd_on"] + i * .07, .09, pan=-.4 + .07 * i)
for j in range(16):  # dial detents
    for d in range(2): place(sfx, hp(rng.standard_normal(int(.01 * SR)), 3000) * env(int(.01 * SR), .0003, .002), EV["dials"] + d * .08 + j * .045, .22, pan=-.3 + .6 * d)
# actions
place(sfx, thock(1.0), EV["live"], .6); place(sfx, blip(880, .12), EV["live"] + .05, .12); place(sfx, blip(1320, .2), EV["live"] + .15, .12)
place(sfx, thock(1.0), EV["mute"], .6)
n = int(.25 * SR); tt = np.arange(n) / SR; place(sfx, np.sin(2 * np.pi * np.cumsum(700 - 400 * tt / .25) / SR) * env(n, .002, .07), EV["mute"] + .04, .16)
place(sfx, thock(1.0), EV["scene"], .6); place(sfx, whoosh(.4, 1500, 300), EV["scene"] + .04, .18)
for i in range(10): place(sfx, thock(1.05 + .05 * (i % 3), .9), EV["game_keys"] + i * .13, .45, pan=-.3)
# resolve
place(sfx, whoosh(1.2, 150, 4500), EV["pullback"], .24)
place(sfx, shimmer(2.0, 69), 14.5, .06)
place(sfx, boom(1.6), EV["wordmark"], .6); place(sfx, shimmer(1.6, 81), EV["wordmark"], .09)
place(sfx, blip(1760, .1), EV["model"], .07)
tag = TEXT[LANG]["tagline"]
for i, ch in enumerate(tag):
    tk = EV["tagline"] + (EV["tagline_end"] - EV["tagline"]) * i / max(1, len(tag) - 1)
    place(sfx, thock(1.1 + .15 * rng.random(), .8) if ch != " " else thock(.8, .5), tk, .3, pan=-.3 + .6 * i / len(tag))
place(sfx, whoosh(.45, 400, 5000), EV["to_endcard"], .22)
place(sfx, thock(.85, 1.2), EV["dc_press"], .8); place(sfx, boom(1.0), EV["dc_press"], .3)
sfx = reverb(sfx, .9, .12)

# ---------------- mix ----------------
v, vsr = sf.read(f"{ROOT}/audio/voice_{LANG}.wav"); v = resample_poly(v, SR, vsr)[:N]; v = np.pad(v, (0, N - len(v)))
e = lp(np.abs(v), 6)[:, None]; e = e / (e.max() + 1e-9)
duck = 1 - .5 * np.clip(e * 3, 0, 1)
voice = np.stack([v, v], 1) * 1.15
mix = music * duck + sfx * (1 - .25 * np.clip(e * 3, 0, 1)) + voice
fade = np.clip((DURATION - T) / .5, 0, 1)[:, None]; mix *= fade
os.makedirs(f"{ROOT}/audio/stems", exist_ok=True)
pk = max(1e-9, np.abs(mix).max())
for name, x in (("music", music * duck), ("sfx", sfx), ("voice", voice), (f"mix_raw_{LANG}", mix)):
    sf.write(f"{ROOT}/audio/stems/{name}.wav", (x / pk * .7).astype(np.float32), SR)
print("ok")
