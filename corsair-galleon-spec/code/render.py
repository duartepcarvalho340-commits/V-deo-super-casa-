"""Corsair GALLEON 100 SD spec film renderer (independent concept, not affiliated with Corsair).

Concept: "Every key, a command." A 2.5D keyboard drawn with Skia. A single Esc key builds the board,
letters fly out of the keys to form words, the numpad flips and morphs into the built-in Stream Deck.
Usage:
  python3 code/render.py --orient L --lang en --out exports/x.mp4
  python3 code/render.py --orient V --scale .5 --out previews/s.png --still 1 4 8
"""
import argparse, colorsys, math, os, subprocess, sys
import numpy as np, skia
sys.path.insert(0, os.path.dirname(__file__))
from timing import FPS, DURATION, EVENTS as EV, TEXT, NAME, HANDLE, AVATAR_INITIALS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = "/usr/share/fonts/opentype/inter"
FONT = {"disp": skia.Typeface.MakeFromFile(f"{FD}/InterDisplay-Bold.otf"),
        "black": skia.Typeface.MakeFromFile(f"{FD}/InterDisplay-Black.otf") or skia.Typeface.MakeFromFile(f"{FD}/InterDisplay-Bold.otf"),
        "semi": skia.Typeface.MakeFromFile(f"{FD}/Inter-SemiBold.otf"),
        "med": skia.Typeface.MakeFromFile(f"{FD}/Inter-Medium.otf"),
        "bold": skia.Typeface.MakeFromFile(f"{FD}/Inter-Bold.otf")}

def hexc(h, a=1.0):
    h = h.lstrip("#"); return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(max(0, min(1, a)) * 255))
def rgbc(r, g, b, a=1.0): return skia.Color(int(clamp(r) * 255), int(clamp(g) * 255), int(clamp(b) * 255), int(clamp(a) * 255))
BG, PLATE, PLATE_SIDE, CAP, CAP_SIDE, LEG = "#050607", "#16171B", "#0A0B0D", "#1E2025", "#0D0E10", "#EEF1F5"
SUB, CYAN, RED, WHITE = "#8A9099", "#35E2FF", "#FF3B4E", "#FFFFFF"

# ---------------- maths ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
lerp = lambda a, b, t: a + (b - a) * t
def sstep(a, b, x): t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp(t); return t ** 3
def ease_io(t): t = clamp(t); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def back_out(t, c=1.7): t = clamp(t); return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def monotone(keys):
    xs = np.array([k[0] for k in keys], float); ys = np.array([k[1] for k in keys], float); n = len(xs)
    d = np.diff(ys) / np.diff(xs); m = np.zeros(n)
    for i in range(1, n - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2
    for i in range(n - 1):
        if d[i] == 0: m[i] = m[i + 1] = 0; continue
        a, b = m[i] / d[i], m[i + 1] / d[i]; h = a * a + b * b
        if h > 9: s = 3 / math.sqrt(h); m[i], m[i + 1] = s * a * d[i], s * b * d[i]
    def f(x):
        if x <= xs[0]: return ys[0]
        if x >= xs[-1]: return ys[-1]
        i = int(np.searchsorted(xs, x) - 1); h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
        return ((2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * h * m[i + 1])
    return f
def press_curve(t, t0, down=.035, up=.16):
    if t < t0 or t > t0 + down + up: return 0.0
    return ease_out((t - t0) / down) if t < t0 + down else 1 - ease_io((t - t0 - down) / up)

# ---------------- keyboard model (units -> world px) ----------------
U = 80.0; KW, KH = 22.75, 6.25
def W_(x): return (x - KW / 2) * U
def H_(y): return (y - KH / 2) * U
KEYS = []  # dict(id,label,x,y,w,h,group)
def add(kid, label, x, y, w=1.0, h=1.0, group="main"):
    KEYS.append(dict(id=kid, label=label, x=x, y=y, w=w, h=h, group=group))
def row(y, items, x=0.0, group="main"):
    for it in items:
        if it is None: continue
        if isinstance(it, (int, float)): x += it; continue
        kid, label, w = (it + (1.0,))[:3] if len(it) == 2 else it
        add(kid, label, x, y, w, 1.0, group); x += w
row(0, [("ESC", "Esc"), 1.0] + [(f"F{i}", f"F{i}") for i in range(1, 5)] + [.5] + [(f"F{i}", f"F{i}") for i in range(5, 9)] + [.5]
    + [(f"F{i}", f"F{i}") for i in range(9, 13)] + [.25, ("PRT", "PrtSc"), ("SCR", "ScrLk"), ("PAU", "Pause")])
row(1.25, [("`", "`")] + [(str(i % 10), str(i % 10)) for i in range(1, 11)] + [("-", "-"), ("=", "="), ("BKSP", "Backspace", 2.0), .25,
          ("INS", "Ins"), ("HOME", "Home"), ("PGUP", "PgUp")])
row(2.25, [("TAB", "Tab", 1.5)] + [(c, c) for c in "QWERTYUIOP"] + [("[", "["), ("]", "]"), ("\\", "\\", 1.5), .25,
          ("DEL", "Del"), ("END", "End"), ("PGDN", "PgDn")])
row(3.25, [("CAPS", "Caps", 1.75)] + [(c, c) for c in "ASDFGHJKL"] + [(";", ";"), ("'", "'"), ("ENTER", "Enter", 2.25)])
row(4.25, [("LSHIFT", "Shift", 2.25)] + [(c, c) for c in "ZXCVBNM"] + [(",", ","), (".", "."), ("/", "/"), ("RSHIFT", "Shift", 2.75), 1.25, ("UP", "↑")])
row(5.25, [("LCTRL", "Ctrl", 1.25), ("WIN", "Win", 1.25), ("LALT", "Alt", 1.25), ("SPACE", "", 6.25), ("RALT", "Alt", 1.25),
           ("FN", "Fn", 1.25), ("MENU", "Menu", 1.25), ("RCTRL", "Ctrl", 1.25), .25, ("LEFT", "←"), ("DOWN", "↓"), ("RIGHT", "→")])
NX = 18.5
for kid, lab, x, y, w, h in [("NUMLK", "Num", 0, 1.25, 1, 1), ("N/", "/", 1, 1.25, 1, 1), ("N*", "*", 2, 1.25, 1, 1), ("N-", "-", 3, 1.25, 1, 1),
                             ("N7", "7", 0, 2.25, 1, 1), ("N8", "8", 1, 2.25, 1, 1), ("N9", "9", 2, 2.25, 1, 1), ("N+", "+", 3, 2.25, 1, 2),
                             ("N4", "4", 0, 3.25, 1, 1), ("N5", "5", 1, 3.25, 1, 1), ("N6", "6", 2, 3.25, 1, 1),
                             ("N1", "1", 0, 4.25, 1, 1), ("N2", "2", 1, 4.25, 1, 1), ("N3", "3", 2, 4.25, 1, 1), ("NENT", "Ent", 3, 4.25, 1, 2),
                             ("N0", "0", 0, 5.25, 2, 1), ("N.", ".", 2, 5.25, 1, 1)]:
    add(kid, lab, NX + x, y, w, h, "num")
KEY = {k["id"]: k for k in KEYS}
for k in KEYS:
    k["cx"], k["cy"] = W_(k["x"] + k["w"] / 2), H_(k["y"] + k["h"] / 2)
    k["pw"], k["ph"] = k["w"] * U - 7, k["h"] * U - 7
NUM = [k for k in KEYS if k["group"] == "num"]
MAINK = [k for k in KEYS if k["group"] == "main"]

# Stream Deck: 3 x 4 LCD keys + 2 dials, where the numpad used to be
LCD = []
for r in range(4):
    for c_ in range(3):
        LCD.append(dict(cx=W_(NX + 0.08 + c_ * 1.32 + 0.6), cy=H_(1.3 + r * 1.25 + 0.55), pw=1.14 * U, ph=1.06 * U))
DIALS = [dict(cx=W_(NX + 1.0), cy=H_(0.5), r=0.44 * U), dict(cx=W_(NX + 3.0), cy=H_(0.5), r=0.44 * U)]
ICONS = ["live", "mic", "scene", "cam", "music", "clip", "light", "chat", "rec", "shot", "timer", "vol"]
ICOL = ["#FF3B4E", "#35E2FF", "#9B6BFF", "#FFB020", "#36E08A", "#FF6AD5", "#FFE14D", "#4D9BFF", "#FF5A36", "#7CF2E1", "#C7A2FF", "#6AF06A"]
DECK_PANEL = (W_(NX - 0.04), H_(1.18), W_(NX + 4.04), H_(6.28))
# numpad -> deck morph targets: 12 keys to LCD slots, 2 to dials, 3 vanish
NUM_ORDER = ["NUMLK", "N/", "N*", "N7", "N8", "N9", "N4", "N5", "N6", "N1", "N2", "N3", "N-", "N+", "NENT", "N0", "N."]
MORPH = {}
for i, kid in enumerate(NUM_ORDER):
    if i < 12: MORPH[kid] = ("lcd", i)
    elif i < 14: MORPH[kid] = ("dial", i - 12)
    else: MORPH[kid] = ("gone", 0)
def key_for_char(ch):
    ch = ch.upper()
    if ch == " ": return "SPACE"
    return ch if ch in KEY else None

# ---------------- layouts / cameras ----------------
ESC = (KEY["ESC"]["cx"], KEY["ESC"]["cy"])
Y_KEY = KEY["Y"]
def layout(o):
    if o == "L":
        cam = [  # t, cx, cy, z, iso, rot(deg at iso=1), screen y offset
            (0.0, ESC[0], ESC[1], 2.7, .12, 0, 0), (0.55, ESC[0], ESC[1], 2.45, .12, 0, 0),
            (1.6, 0, 10, 0.98, .3, 0, 20), (1.85, 0, 10, 0.96, .3, 0, 20),
            (2.1, -110, -40, 1.26, .32, 0, 130), (3.25, -110, -40, 1.3, .32, 0, 130),
            (3.75, Y_KEY["cx"] + 160, Y_KEY["cy"], 3.4, .42, 0, 0), (6.45, Y_KEY["cx"] + 160, Y_KEY["cy"], 3.55, .42, 0, 0),
            (7.0, Y_KEY["cx"] + 100, Y_KEY["cy"], 2.6, .3, 0, 0), (7.75, 700, 15, 1.95, .22, 0, 0),
            (9.2, 700, 10, 2.0, .22, 0, 0), (11.35, 700, 10, 2.08, .22, 0, 0),
            (11.75, 330, -230, 1.0, .2, 0, 0), (13.9, 345, -230, 1.04, .2, 0, 0),
            (15.2, 10, 40, 0.78, 1.0, -15, 50), (18.7, 10, 40, 0.82, 1.0, -15, 50), (21.0, 10, 40, 0.83, 1.0, -15, 50)]
        return dict(cam=cam, play_pos=(960, 175), play_size=250, sw_chip=(1060, 330), hz=(1460, 560), hz_size=170,
                    card=(250, -500, 760, 428), word=(960, 150), word_size=96, model=(960, 238), tag=(960, 965), tag_size=78,
                    live_chip=None, endcard_s=1.0)
    cam = [(0.0, ESC[0], ESC[1], 2.5, .12, 0, 0), (0.55, ESC[0], ESC[1], 2.3, .12, 0, 0),
           (1.6, 0, 10, 0.55, .3, 0, 0), (1.85, 0, 10, 0.55, .3, 0, 0),
           (2.1, -175, -20, 0.86, .32, 0, 230), (3.25, -175, -20, 0.88, .32, 0, 230),
           (3.75, Y_KEY["cx"], Y_KEY["cy"] + 60, 3.2, .42, 0, -120), (6.45, Y_KEY["cx"], Y_KEY["cy"] + 60, 3.35, .42, 0, -120),
           (7.0, Y_KEY["cx"] + 80, Y_KEY["cy"], 2.4, .3, 0, 0), (7.75, 730, 10, 2.55, .22, 0, 40),
           (9.2, 730, 0, 2.7, .22, 0, 40), (11.35, 730, 0, 2.8, .22, 0, 40),
           (11.75, 730, -150, 1.45, .2, 0, 0), (13.9, 730, -150, 1.5, .2, 0, 0),
           (15.2, -10, 30, 0.6, 1.0, -48, 10), (18.7, -10, 30, 0.63, 1.0, -48, 10), (21.0, -10, 30, 0.64, 1.0, -48, 10)]
    return dict(cam=cam, play_pos=(540, 560), play_size=225, sw_chip=(540, 1080), hz=(540, 1420), hz_size=170,
                card=(730, -560, 640, 360), word=(540, 330), word_size=88, model=(540, 415), tag=(540, 1580), tag_size=70,
                live_chip=None, endcard_s=1.15)

# ---------------- drawing helpers ----------------
def paint(color, **kw):
    p = skia.Paint(AntiAlias=True, Color=color)
    if "stroke" in kw:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(kw["stroke"]); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if kw.get("blur", 0) > 0: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, kw["blur"]))
    if "shader" in kw: p.setShader(kw["shader"])
    return p
def text(c, s, x, y, size, color, font="disp", align="c", spacing=0.0):
    f = skia.Font(FONT[font], size)
    if spacing:
        ws = [f.measureText(ch) for ch in s]; total = sum(ws) + spacing * size * (len(s) - 1)
        xx = x - {"c": total / 2, "l": 0, "r": total}[align]
        for ch, w in zip(s, ws): c.drawString(ch, xx, y + size * 0.36, f, paint(color)); xx += w + spacing * size
        return total
    w = f.measureText(s); dx = {"c": -w / 2, "l": 0, "r": -w}[align]
    c.drawString(s, x + dx, y + size * 0.36, f, paint(color)); return w
def text_w(s, size, font="disp"): return skia.Font(FONT[font], size).measureText(s)
def rr(x, y, w, h, r): return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - w / 2, y - h / 2, w, h), r, r)
def hue(h, s=1.0, v=1.0): return colorsys.hsv_to_rgb(h % 1.0, s, v)
def pill(c, x, y, s, size, fg, bg, border=None, font="bold", dot=None, a=1.0):
    w = text_w(s, size, font) + size * 1.6 + (size * 0.9 if dot else 0); h = size * 2.0
    c.saveLayerAlpha(None, int(clamp(a) * 255))
    c.drawRRect(rr(x, y, w, h, h / 2), paint(bg))
    if border: c.drawRRect(rr(x, y, w - 2, h - 2, h / 2), paint(border, stroke=2))
    tx = x
    if dot: c.drawCircle(x - w / 2 + size * 1.05, y, size * 0.32, paint(dot)); tx += size * 0.45
    text(c, s, tx, y, size, fg, font); c.restore(); return w

# ---------------- camera ----------------
class Cam:
    def __init__(self, keys):
        self.f = [monotone([(k[0], k[i]) for k in keys]) for i in range(1, 7)]
    def at(self, t): return [f(t) for f in self.f]

def apply_world(c, W, H, cam):
    cx, cy, z, iso, rot, yo = cam
    c.translate(W / 2, H / 2 + yo); c.scale(z, z * (1 - 0.4 * iso)); c.rotate(rot * iso); c.translate(-cx, -cy)
def project(W, H, cam, x, y):
    cx, cy, z, iso, rot, yo = cam; a = math.radians(rot * iso)
    dx, dy = x - cx, y - cy; rx, ry = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
    return W / 2 + rx * z, H / 2 + yo + ry * z * (1 - 0.4 * iso)
def depth_px(cam, h): return h * cam[2] * (0.35 + 0.65 * cam[3])

# ---------------- per-key state ----------------
class State:
    def __init__(self, lang):
        self.lang = lang; T = TEXT[lang]; self.presses = {}  # id -> [t]
        def P(kid, t):
            if kid: self.presses.setdefault(kid, []).append(t)
        P("ESC", EV["esc_press"])
        for ch, t in zip(T["play"], EV["play_keys"]): P(key_for_char(ch), t)
        P("Y" if lang == "en" else "R", EV["cap_back"])
        # typing the tagline
        tag = T["tagline"]; n = len(tag); self.tag_times = []
        for i, ch in enumerate(tag):
            t = lerp(EV["tagline"], EV["tagline_end"], i / max(1, n - 1)); self.tag_times.append(t); P(key_for_char(ch), t)
        for i, kid in enumerate(["W", "A", "W", "D", "SPACE", "W", "A", "S", "D", "W"]):
            P(kid, EV["game_keys"] + i * 0.13)
        self.deck_press = {0: [EV["live"]], 1: [EV["mute"]], 2: [EV["scene"]]}
        self.dive_key = "Y" if lang == "en" else "R"
    def press(self, kid, t): return max([press_curve(t, t0) for t0 in self.presses.get(kid, [])] + [0.0])
    def flash(self, kid, t):
        v = 0.0
        for t0 in self.presses.get(kid, []):
            if t >= t0: v = max(v, math.exp(-(t - t0) * 5.0))
        return v

def key_light(k, t, st):
    """RGB backlight colour (r,g,b) and intensity for a key at time t."""
    x, y = k["cx"], k["cy"]
    # intro ripple from Esc
    d = math.hypot(x - ESC[0], y - ESC[1]); tr = EV["esc_press"] + d / 2100
    rip = math.exp(-((t - tr) / 0.09) ** 2) if t > EV["esc_press"] else 0
    base = 0.22 * sstep(tr, tr + 0.4, t)
    col = (0.55, 0.85, 1.0)
    # rainbow wave in the resolve
    rb = sstep(14.4, 15.4, t) * (1 - sstep(18.55, 18.8, t))
    if rb > 0:
        h = (x * 0.00042 - y * 0.0002 - t * 0.33)
        rc = hue(h, 0.85, 1.0); col = tuple(lerp(a, b, rb) for a, b in zip(col, rc)); base = lerp(base, 0.55, rb)
    f = st.flash(k["id"], t)
    inten = base + 0.9 * rip + 0.8 * f
    if rip > 0.05: col = tuple(lerp(a, 1.0, rip * 0.6) for a in col)
    return col, clamp(inten, 0, 1.4)

def key_visible(k, t):
    d = math.hypot(k["cx"] - ESC[0], k["cy"] - ESC[1]); tr = EV["esc_press"] + d / 2100
    if k["id"] == "ESC": return clamp((t - EV["esc_drop"]) / 0.25)
    return back_out((t - tr + 0.05) / 0.32)

# ---------------- drawing the board ----------------
def draw_glow(c, W, H, cam, t, st):
    """All backlight glows in one blurred layer under the keys."""
    z = cam[2]
    lp = skia.Paint(); lp.setImageFilter(skia.ImageFilters.Blur(11 * z, 11 * z))
    c.saveLayer(None, lp); c.save(); apply_world(c, W, H, cam)
    for k in KEYS:
        if k["group"] == "num" and t > EV["flip"] + 0.9: continue
        vis = key_visible(k, t)
        if vis <= 0.01: continue
        col, inten = key_light(k, t, st)
        if inten < 0.02: continue
        c.drawRRect(rr(k["cx"], k["cy"] + 6, k["pw"] + 22, k["ph"] + 22, 16), paint(rgbc(*col, clamp(inten * vis * 1.3))))
    if t > EV["lcd_on"] - 0.2:
        for i, s in enumerate(LCD):
            a = sstep(EV["lcd_on"] + i * 0.07, EV["lcd_on"] + i * 0.07 + 0.25, t) * (1 - 0.6 * sstep(18.5, 18.8, t))
            if a > 0: c.drawRRect(rr(s["cx"], s["cy"], s["pw"] + 14, s["ph"] + 14, 14), paint(hexc(ICOL[i], 0.55 * a)))
    c.restore(); c.restore()

def draw_plate(c, W, H, cam, t):
    a = sstep(0.5, 1.2, t)
    if a <= 0: return
    x0, y0, x1, y1 = W_(-0.45), H_(-0.5), W_(KW + 0.45), H_(KH + 0.45)
    r = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x0, y0, x1, y1), 34, 34)
    dp = depth_px(cam, 34)
    c.saveLayerAlpha(None, int(a * 255))
    # soft shadow on the "desk"
    c.save(); c.translate(0, dp + 30 * cam[2]); apply_world(c, W, H, cam)
    c.drawRRect(r, paint(hexc("#000000", .7), blur=40)); c.restore()
    for i in range(6, 0, -1):
        c.save(); c.translate(0, dp * i / 6); apply_world(c, W, H, cam); c.drawRRect(r, paint(hexc(PLATE_SIDE))); c.restore()
    # RGB underglow edge in the resolve
    ug = sstep(14.6, 15.6, t) * (1 - sstep(18.55, 18.8, t))
    if ug > 0:
        c.save(); c.translate(0, dp); apply_world(c, W, H, cam)
        sh = skia.GradientShader.MakeSweep(0, 0, [rgbc(*hue(i / 6 - t * .3)) for i in range(7)])
        c.drawRRect(r, paint(hexc(WHITE, ug * .9), stroke=7, blur=6, shader=sh)); c.restore()
    c.save(); apply_world(c, W, H, cam)
    c.drawRRect(r, paint(hexc(PLATE)))
    c.drawRRect(r, paint(hexc("#2B2E34"), stroke=3))
    # deck glass panel (appears with the morph)
    dpn = sstep(EV["morph"] - 0.1, EV["morph_end"], t)
    if dpn > 0:
        gx0, gy0, gx1, gy1 = DECK_PANEL
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(gx0, gy0, gx1, gy1), 14, 14), paint(hexc("#07080A", dpn)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(gx0, gy0, gx1, gy1), 14, 14), paint(hexc("#3A3F48", dpn), stroke=2))
    c.restore(); c.restore()

def draw_keycap(c, W, H, cam, cx, cy, pw, ph, rad, press, lift, alpha, top_col, side_col, legend=None, leg_col=LEG,
                leg_size=22, flipx=1.0, face_fn=None, light=None):
    if alpha <= 0.01 or pw < 1: return
    dp = depth_px(cam, 15); travel = dp * 0.6 * press
    c.saveLayerAlpha(None, int(clamp(alpha) * 255))
    r = rr(cx, cy, pw * flipx, ph, min(rad, pw * flipx / 2))
    n = 4
    for i in range(n, -1, -1):
        c.save(); c.translate(0, -lift + travel + (dp - travel) * i / n - dp); apply_world(c, W, H, cam)
        if i == n: c.drawRRect(r, paint(hexc(side_col)))
        else: c.drawRRect(r, paint(hexc(side_col)))
        c.restore()
    c.save(); c.translate(0, -lift + travel - dp); apply_world(c, W, H, cam)
    sh = skia.GradientShader.MakeLinear([skia.Point(cx, cy - ph / 2), skia.Point(cx, cy + ph / 2)],
                                        [top_col if isinstance(top_col, int) else hexc(top_col), hexc("#141519") if face_fn is None else hexc("#000000", 0)])
    c.drawRRect(r, paint(top_col if isinstance(top_col, int) else hexc(top_col)))
    if face_fn is None: c.drawRRect(r, paint(hexc("#000000", .25), shader=sh))
    inner = rr(cx, cy - 2, pw * flipx - 10, ph - 12, max(2, min(rad - 3, (pw * flipx - 10) / 2)))
    c.drawRRect(inner, paint(hexc("#FFFFFF", .045), stroke=1.5))
    if light is not None:
        c.drawRRect(r, paint(rgbc(*light[0], .12 * light[1]), stroke=3))
    if face_fn is not None and flipx > 0.05:
        c.save(); c.translate(cx, cy); c.scale(flipx, 1); c.translate(-cx, -cy); face_fn(c); c.restore()
    elif legend and flipx > 0.3:
        c.save(); c.translate(cx, cy); c.scale(flipx, 1)
        lc = leg_col
        if light is not None and light[1] > 0.2:
            col = light[0]; m = clamp((light[1] - 0.2) * 1.1)
            lc = rgbc(lerp(0.93, col[0], m), lerp(0.95, col[1], m), lerp(0.97, col[2], m))
        size = leg_size if len(legend) <= 2 else leg_size * 0.62
        text(c, legend, 0, -1, size, lc if isinstance(lc, int) else hexc(lc), "semi")
        c.restore()
    c.restore(); c.restore()

def draw_icon(c, kind, x, y, s, col, on=1.0, state=0.0):
    """Simple LCD icons drawn with primitives; s ~ icon half-size."""
    C = hexc(col, on); Wt = hexc(WHITE, on); st = s * 0.16
    if kind == "live":
        if state > 0.5:
            c.drawRRect(rr(x, y, s * 2.0, s * 1.1, s * 0.25), paint(hexc(RED, on)))
            text(c, "LIVE", x, y, s * 0.62, hexc(WHITE, on), "black")
        else:
            c.drawCircle(x, y, s * 0.28, paint(C))
            for rad in (0.6, 0.95):
                p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(x - s * rad, y - s * rad, x + s * rad, y + s * rad), -40, 80); c.drawPath(p, paint(C, stroke=st))
                p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(x - s * rad, y - s * rad, x + s * rad, y + s * rad), 140, 80); c.drawPath(p, paint(C, stroke=st))
    elif kind == "mic":
        cc = hexc(RED, on) if state > 0.5 else C
        c.drawRRect(rr(x, y - s * 0.2, s * 0.55, s * 0.95, s * 0.28), paint(cc))
        p = skia.Path(); p.addArc(skia.Rect.MakeLTRB(x - s * 0.5, y - s * 0.6, x + s * 0.5, y + s * 0.45), 0, 180); c.drawPath(p, paint(cc, stroke=st))
        c.drawLine(x, y + s * 0.45, x, y + s * 0.75, paint(cc, stroke=st))
        if state > 0: c.drawLine(x - s * 0.75, y - s * 0.75, x - s * 0.75 + s * 1.5 * clamp(state), y - s * 0.75 + s * 1.5 * clamp(state), paint(hexc(WHITE, on), stroke=st * 1.2))
    elif kind == "scene":
        o = s * 0.18 * (1 - 2 * clamp(state)) if state > 0 else s * 0.18
        c.drawRRect(rr(x - o, y - o, s * 1.1, s * 0.8, s * 0.12), paint(hexc(col, on * 0.45)))
        c.drawRRect(rr(x + o, y + o, s * 1.1, s * 0.8, s * 0.12), paint(C))
    elif kind == "cam":
        c.drawRRect(rr(x - s * 0.15, y, s * 1.1, s * 0.8, s * 0.15), paint(C))
        p = skia.Path(); p.moveTo(x + s * 0.45, y); p.lineTo(x + s * 0.85, y - s * 0.35); p.lineTo(x + s * 0.85, y + s * 0.35); p.close(); c.drawPath(p, paint(C))
    elif kind == "music":
        c.drawCircle(x - s * 0.35, y + s * 0.45, s * 0.25, paint(C)); c.drawCircle(x + s * 0.45, y + s * 0.3, s * 0.25, paint(C))
        c.drawLine(x - s * 0.13, y + s * 0.45, x - s * 0.13, y - s * 0.6, paint(C, stroke=st)); c.drawLine(x + s * 0.67, y + s * 0.3, x + s * 0.67, y - s * 0.75, paint(C, stroke=st))
        c.drawLine(x - s * 0.13, y - s * 0.6, x + s * 0.67, y - s * 0.75, paint(C, stroke=st * 1.6))
    elif kind == "clip":
        c.drawCircle(x - s * 0.35, y + s * 0.5, s * 0.22, paint(C, stroke=st)); c.drawCircle(x + s * 0.35, y + s * 0.5, s * 0.22, paint(C, stroke=st))
        c.drawLine(x - s * 0.2, y + s * 0.32, x + s * 0.45, y - s * 0.7, paint(C, stroke=st)); c.drawLine(x + s * 0.2, y + s * 0.32, x - s * 0.45, y - s * 0.7, paint(C, stroke=st))
    elif kind == "light":
        c.drawCircle(x, y - s * 0.2, s * 0.48, paint(C)); c.drawRRect(rr(x, y + s * 0.48, s * 0.42, s * 0.3, s * 0.06), paint(Wt))
    elif kind == "chat":
        c.drawRRect(rr(x, y - s * 0.1, s * 1.5, s * 1.0, s * 0.3), paint(C))
        p = skia.Path(); p.moveTo(x - s * 0.4, y + s * 0.3); p.lineTo(x - s * 0.55, y + s * 0.75); p.lineTo(x - s * 0.05, y + s * 0.35); p.close(); c.drawPath(p, paint(C))
        for i in (-1, 0, 1): c.drawCircle(x + i * s * 0.35, y - s * 0.1, s * 0.09, paint(hexc("#0A0A0A", on)))
    elif kind == "rec":
        c.drawCircle(x, y, s * 0.7, paint(C, stroke=st)); c.drawCircle(x, y, s * 0.42, paint(C))
    elif kind == "shot":
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            c.drawLine(x + sx * s * 0.75, y + sy * s * 0.6, x + sx * s * 0.4, y + sy * s * 0.6, paint(C, stroke=st))
            c.drawLine(x + sx * s * 0.75, y + sy * s * 0.6, x + sx * s * 0.75, y + sy * s * 0.25, paint(C, stroke=st))
        c.drawCircle(x, y, s * 0.2, paint(C))
    elif kind == "timer":
        c.drawCircle(x, y + s * 0.08, s * 0.65, paint(C, stroke=st)); c.drawLine(x, y + s * 0.08, x + s * 0.3, y - s * 0.2, paint(C, stroke=st))
        c.drawLine(x - s * 0.2, y - s * 0.8, x + s * 0.2, y - s * 0.8, paint(C, stroke=st))
    elif kind == "vol":
        p = skia.Path(); p.moveTo(x - s * 0.7, y - s * 0.25); p.lineTo(x - s * 0.4, y - s * 0.25); p.lineTo(x, y - s * 0.6); p.lineTo(x, y + s * 0.6)
        p.lineTo(x - s * 0.4, y + s * 0.25); p.lineTo(x - s * 0.7, y + s * 0.25); p.close(); c.drawPath(p, paint(C))
        for rad in (0.35, 0.65):
            q = skia.Path(); q.addArc(skia.Rect.MakeLTRB(x - s * rad + s * 0.1, y - s * rad, x + s * rad + s * 0.1, y + s * rad), -45, 90); c.drawPath(q, paint(C, stroke=st))

def lcd_face(i, t, st, on):
    s = LCD[i]
    def f(c):
        x, y = s["cx"], s["cy"]
        state = 0.0
        if i == 0: state = 1.0 if t > EV["live"] + 0.05 else 0.0
        if i == 1: state = clamp((t - EV["mute"] - 0.04) / 0.15) if t > EV["mute"] else 0.0
        if i == 2 and t > EV["scene"]: state = clamp((t - EV["scene"]) / 0.3)
        bg = skia.GradientShader.MakeLinear([skia.Point(x, y - s["ph"] / 2), skia.Point(x, y + s["ph"] / 2)],
                                            [hexc(ICOL[i], .30 * on), hexc("#0B0C10", on)])
        c.drawRRect(rr(x, y, s["pw"] - 8, s["ph"] - 8, 10), paint(hexc("#000000"), shader=bg))
        if i == 0 and state > 0.5:
            pulse = 0.5 + 0.5 * math.sin((t - EV["live"]) * 9)
            c.drawRRect(rr(x, y, s["pw"] - 8, s["ph"] - 8, 10), paint(hexc(RED, (.25 + .25 * pulse) * on)))
        draw_icon(c, ICONS[i], x, y, 25, ICOL[i], on, state)
    return f

def draw_dial(c, W, H, cam, d, idx, t, a):
    if a <= 0.01: return
    dp = depth_px(cam, 26); r = d["r"]
    ang = 0.0
    if t > EV["dials"]: ang += 140 * ease_io((t - EV["dials"] - idx * 0.08) / 0.7) * (1 if idx == 0 else -1)
    if idx == 1 and t > EV["mute"] + 0.6: ang -= 0
    c.saveLayerAlpha(None, int(a * 255))
    for i in range(6, -1, -1):
        c.save(); c.translate(0, -dp + dp * i / 6); apply_world(c, W, H, cam)
        c.drawCircle(d["cx"], d["cy"], r, paint(hexc("#0C0D10" if i else "#24262B"))); c.restore()
    c.save(); c.translate(0, -dp); apply_world(c, W, H, cam)
    sh = skia.GradientShader.MakeRadial(skia.Point(d["cx"] - r * .3, d["cy"] - r * .4), r * 1.4, [hexc("#3A3D44"), hexc("#16171A")])
    c.drawCircle(d["cx"], d["cy"], r, paint(hexc("#000000"), shader=sh))
    for k in range(36):  # knurling
        aa = math.radians(k * 10 + ang)
        c.drawLine(d["cx"] + math.cos(aa) * r * .82, d["cy"] + math.sin(aa) * r * .82, d["cx"] + math.cos(aa) * r * .97, d["cy"] + math.sin(aa) * r * .97,
                   paint(hexc("#5A5E66", .7), stroke=1.6))
    aa = math.radians(ang - 90)
    c.drawCircle(d["cx"] + math.cos(aa) * r * .55, d["cy"] + math.sin(aa) * r * .55, r * .08, paint(hexc(WHITE)))
    # LED ring (level)
    lvl = 0.35 + 0.45 * ease_io((t - EV["dials"] - idx * 0.08) / 0.7) * (1 if idx == 0 else 0.6)
    on = sstep(EV["lcd_on"], EV["lcd_on"] + 0.4, t)
    if on > 0:
        p = skia.Path(); R = r * 1.22; p.addArc(skia.Rect.MakeLTRB(d["cx"] - R, d["cy"] - R, d["cx"] + R, d["cy"] + R), 135, 270 * lvl)
        c.drawPath(p, paint(hexc(CYAN if idx == 0 else "#FFB020", on), stroke=5))
        q = skia.Path(); q.addArc(skia.Rect.MakeLTRB(d["cx"] - R, d["cy"] - R, d["cx"] + R, d["cy"] + R), 135, 270)
        c.drawPath(q, paint(hexc("#FFFFFF", .08 * on), stroke=5))
    c.restore(); c.restore()

def draw_board(c, W, H, cam, t, st):
    draw_glow(c, W, H, cam, t, st)
    draw_plate(c, W, H, cam, t)
    items = []
    dive = st.dive_key
    for k in KEYS:
        if k["group"] == "num" and t > EV["morph"]: continue
        vis = key_visible(k, t)
        if vis <= 0.01: continue
        _, sy = project(W, H, cam, k["cx"], k["cy"]); items.append((sy, "key", k))
    if t > EV["morph"] - 0.05:
        for kid in NUM_ORDER:
            k = KEY[kid]; _, sy = project(W, H, cam, k["cx"], k["cy"]); items.append((sy, "morph", k))
    for i, d in enumerate(DIALS):
        _, sy = project(W, H, cam, d["cx"], d["cy"]); items.append((sy, "dial", (i, d)))
    items.sort(key=lambda x: x[0])
    for _, kind, obj in items:
        if kind == "key":
            k = obj; vis = key_visible(k, t); light = key_light(k, t, st)
            press = st.press(k["id"], t); lift = 0.0; alpha = clamp(vis)
            if k["id"] == "ESC" and t < EV["esc_press"]:
                drop = ease_in((t - EV["esc_drop"]) / 0.35); lift = (1 - drop) * 260 * cam[2]
            if k["id"] == dive:
                up = ease_io((t - EV["cap_lift"]) / 0.4) * (1 - ease_in((t - EV["cap_back"] + 0.25) / 0.25))
                lift = up * 70 * cam[2]; alpha *= 1 - 0.97 * up
                if up > 0.02: draw_switch(c, W, H, cam, k, t, up)
            flipx = 1.0
            if k["group"] == "num" and t > EV["flip"]:
                i = NUM_ORDER.index(k["id"]); p = clamp((t - EV["flip"] - i * 0.03) / 0.3)
                flipx = abs(math.cos(p * math.pi))
                if p > 0.5:
                    draw_keycap(c, W, H, cam, k["cx"], k["cy"], k["pw"], k["ph"], 12, 0, 0, 1, hexc("#101217"), "#08090B",
                                flipx=flipx, face_fn=morph_face(k, t, 0.0, st)); continue
            draw_keycap(c, W, H, cam, k["cx"], k["cy"], k["pw"], k["ph"], 12, press, lift, alpha, CAP, CAP_SIDE,
                        legend=k["label"], flipx=flipx, light=light)
        elif kind == "morph":
            k = obj; tgt, j = MORPH[k["id"]]; m = ease_io((t - EV["morph"] - NUM_ORDER.index(k["id"]) * 0.012) / 0.55)
            if tgt == "lcd":
                s = LCD[j]; cx, cy = lerp(k["cx"], s["cx"], m), lerp(k["cy"], s["cy"], m)
                pw, ph = lerp(k["pw"], s["pw"], m), lerp(k["ph"], s["ph"], m)
                dk = st.deck_press.get(j, []); pr = max([press_curve(t, t0, .04, .2) for t0 in dk] + [0])
                on = 0.35 + 0.65 * sstep(EV["lcd_on"] + j * 0.07, EV["lcd_on"] + j * 0.07 + 0.25, t)
                if m >= 1: face = lcd_face(j, t, st, on)
                else: face = morph_face(k, t, m, st)
                draw_keycap(c, W, H, cam, cx, cy, pw, ph, 12, pr, 0, 1, hexc("#0B0C0F"), "#060608", face_fn=face)
            elif tgt == "dial":
                d = DIALS[j]; cx, cy = lerp(k["cx"], d["cx"], m), lerp(k["cy"], d["cy"], m)
                pw, ph = lerp(k["pw"], d["r"] * 2, m), lerp(k["ph"], d["r"] * 2, m)
                if m < 1: draw_keycap(c, W, H, cam, cx, cy, pw, ph, lerp(12, d["r"], m), 0, 0, 1 - sstep(.85, 1, m), hexc("#16171B"), "#08090B",
                                      face_fn=morph_face(k, t, m, st))
            else:
                sc = 1 - ease_in(m)
                if sc > 0.02: draw_keycap(c, W, H, cam, k["cx"], k["cy"] + m * 40, k["pw"] * sc, k["ph"] * sc, 12 * sc, 0, 0, sc, hexc("#101217"), "#08090B",
                                          face_fn=morph_face(k, t, m, st))
        else:
            i, d = obj; a = sstep(EV["morph_end"] - 0.15, EV["morph_end"] + 0.05, t)
            draw_dial(c, W, H, cam, d, i, t, a)

def morph_face(k, t, m, st):
    i = NUM_ORDER.index(k["id"]); col = ICOL[i % 12]
    def f(c):
        g = 0.5 + 0.5 * m
        c.drawRRect(rr(k["cx"], k["cy"], k["pw"] - 10, k["ph"] - 10, 9), paint(hexc(col, 0.35 * g)))
        c.drawRRect(rr(k["cx"], k["cy"], k["pw"] - 10, k["ph"] - 10, 9), paint(hexc(col, 0.8), stroke=2))
    return f

def draw_switch(c, W, H, cam, k, t, up):
    """MLX-style linear switch revealed under the lifted keycap (top view in mild iso)."""
    a = clamp(up * 1.3); dp = depth_px(cam, 12)
    hz = sstep(EV["hz_start"], EV["hz_start"] + 0.2, t) * (1 - sstep(EV["cap_back"] - 0.35, EV["cap_back"] - 0.2, t))
    rate = lerp(4, 22, clamp((t - EV["hz_start"]) / 1.1))
    bob = (0.5 + 0.5 * math.sin((t - EV["hz_start"]) * rate * 2 * math.pi)) * hz if hz > 0 else 0
    bob += press_curve(t, EV["chip_linear"], .1, .3) * 0.8
    cx, cy = k["cx"], k["cy"]; s = 0.86 * U
    c.saveLayerAlpha(None, int(a * 255))
    for i in range(5, -1, -1):
        c.save(); c.translate(0, -dp * i / 5); apply_world(c, W, H, cam)
        c.drawRRect(rr(cx, cy, s, s, 8), paint(hexc("#1A1C21"))); c.restore()
    c.save(); c.translate(0, -dp); apply_world(c, W, H, cam)
    c.drawRRect(rr(cx, cy, s, s, 8), paint(hexc("#2A2D33")))
    c.drawRRect(rr(cx, cy, s * 0.78, s * 0.78, 6), paint(hexc("#BFD9E6", .30)))  # clear top housing
    c.drawRRect(rr(cx, cy, s * 0.78, s * 0.78, 6), paint(hexc("#E8F6FF", .55), stroke=1.5))
    c.drawCircle(cx, cy - s * 0.3, 4, paint(hexc(CYAN, .9)))  # LED window
    c.restore()
    # stem (moves with bob)
    st_dp = dp * (1.6 - 1.2 * bob)
    for i in range(4, -1, -1):
        c.save(); c.translate(0, -st_dp * i / 4 - dp); apply_world(c, W, H, cam)
        col = hexc("#1E8FA6") if i else hexc(CYAN)
        c.drawRRect(rr(cx, cy, s * 0.38, s * 0.1, 3), paint(col)); c.drawRRect(rr(cx, cy, s * 0.1, s * 0.38, 3), paint(col)); c.restore()
    c.save(); c.translate(0, -st_dp - dp); apply_world(c, W, H, cam)
    c.drawCircle(cx, cy, s * 0.42, paint(hexc(CYAN, .25 + .5 * bob), blur=12)); c.restore()
    c.restore()

# ---------------- overlays (screen space) ----------------
def draw_play_word(c, W, H, cam, t, st, L):
    T = TEXT[st.lang]; word = T["play"]; times = EV["play_keys"] + [EV["play_keys"][-1] + 0.16]
    out = sstep(3.15, 3.5, t)
    if t < times[0] or out >= 1: return
    size = L["play_size"]; px, py = L["play_pos"]
    widths = [text_w(ch, size, "black") for ch in word]; gap = size * 0.06
    total = sum(widths) + gap * (len(word) - 1); x = px - total / 2
    for i, ch in enumerate(word):
        t0 = times[min(i, len(times) - 1)]
        if t < t0: x += widths[i] + gap; continue
        kid = key_for_char(ch); k = KEY[kid]
        sx, sy = project(W, H, cam, k["cx"], k["cy"]); sy -= depth_px(cam, 15)
        u = ease_out((t - t0) / 0.32); tx, ty = x + widths[i] / 2, py
        cx_, cy_ = lerp(sx, tx, u), lerp(sy, ty, u) - math.sin(u * math.pi) * 80
        sc = lerp(0.12, 1.0, u)
        c.save(); c.translate(cx_, cy_ - out * 40); c.scale(sc, sc)
        c.saveLayerAlpha(None, int((1 - out) * 255))
        if u < 1: c.drawCircle(0, 0, size * 0.4, paint(hexc(CYAN, .25 * (1 - u)), blur=30))
        text(c, ch, 0, 0, size, hexc(WHITE), "black")
        c.restore(); c.restore()
        x += widths[i] + gap

def draw_spot(c, W, H, cam, t, st):
    a = sstep(EV["cap_lift"], EV["cap_lift"] + 0.4, t) * (1 - sstep(6.3, 6.7, t))
    if a <= 0: return
    k = KEY[st.dive_key]; sx, sy = project(W, H, cam, k["cx"], k["cy"]); r = U * cam[2]
    g = skia.GradientShader.MakeRadial(skia.Point(sx, sy - depth_px(cam, 15)), r * 2.8,
                                       [hexc("#000000", 0), hexc("#000000", 0), hexc("#000000", .9 * a)], [0, .25, .72])
    c.drawRect(skia.Rect.MakeWH(W, H), paint(hexc("#000000"), shader=g))

def draw_switch_info(c, W, H, cam, t, st, L):
    T = TEXT[st.lang]
    a_out = 1 - sstep(6.35, 6.6, t)
    if t < EV["chip_linear"] or a_out <= 0: return
    x, y = L["sw_chip"]
    a1 = ease_out((t - EV["chip_linear"]) / 0.3); a2 = ease_out((t - EV["chip_lube"]) / 0.3)
    pill(c, x + (1 - a1) * 30, y, T["chip1"], 30, hexc(WHITE), hexc("#11161B", .92), border=hexc(CYAN, .6), dot=hexc(CYAN), a=a1 * a_out)
    if t > EV["chip_lube"]: pill(c, x + (1 - a2) * 30, y + 82, T["chip2"], 30, hexc(WHITE), hexc("#11161B", .92), border=hexc("#3A3F48"), a=a2 * a_out)
    if t > EV["hz_start"] - 0.1:
        hx, hy = L["hz"]; a = ease_out((t - EV["hz_start"] + 0.1) / 0.3) * a_out
        v = int(round(8000 * ease_out((t - EV["hz_start"]) / (EV["hz_end"] - EV["hz_start"])) / 10) * 10) if t > EV["hz_start"] else 0
        c.saveLayerAlpha(None, int(a * 255))
        sz = L["hz_size"]; s = f"{v:,}"
        w = text_w("8,000", sz, "black")
        text(c, s, hx + w / 2, hy, sz, hexc(WHITE), "black", align="r")
        text(c, "Hz", hx + w / 2 + 14, hy + sz * 0.17, sz * 0.36, hexc(CYAN), "bold", align="l")
        text(c, T["hz_label"], hx, hy - sz * 0.72, 28, hexc(SUB), "bold", spacing=0.18)
        # pulse train: ticks get denser as the rate climbs
        y0 = hy + sz * 0.72; wd = max(w + 120, 520); rate = 6 + 60 * ease_out((t - EV["hz_start"]) / 1.1)
        p = skia.Path(); n = 220
        for i in range(n + 1):
            xx = hx - wd / 2 + wd * i / n; ph = (i / n * rate - t * 6) % 1.0
            yy = y0 - (26 if ph < 0.5 else 0); (p.moveTo if i == 0 else p.lineTo)(xx, yy)
        sh = skia.GradientShader.MakeLinear([skia.Point(hx - wd / 2, 0), skia.Point(hx + wd / 2, 0)], [hexc(CYAN, 0), hexc(CYAN), hexc(CYAN, 0)])
        c.drawPath(p, paint(hexc(CYAN), stroke=3, shader=sh))
        c.restore()

def draw_card(c, W, H, cam, t, st, L):
    """Floating stream preview that reacts to the deck keys."""
    a = sstep(11.5, 11.9, t) * (1 - sstep(14.3, 14.75, t))
    if a <= 0: return
    T = TEXT[st.lang]; x, y, w, h = L["card"]
    sx, sy = project(W, H, cam, x, y)
    z = cam[2]; sw, shh = w * z, h * z
    rise = (1 - ease_out((t - 11.5) / 0.45)) * 40 - sstep(14.3, 14.75, t) * 60
    c.save(); c.translate(sx, sy + rise); c.saveLayerAlpha(None, int(a * 255))
    c.drawRRect(rr(0, 18, sw, shh, 18), paint(hexc("#000000", .6), blur=30))
    clip = rr(0, 0, sw, shh, 16); c.save(); c.clipRRect(clip, True)
    # scene 1: neon game world
    sky = skia.GradientShader.MakeLinear([skia.Point(0, -shh / 2), skia.Point(0, shh / 2)], [hexc("#1A0B3A"), hexc("#3B1260"), hexc("#07040F")], [0, .55, .56])
    c.drawRect(skia.Rect.MakeXYWH(-sw / 2, -shh / 2, sw, shh), paint(hexc("#000000"), shader=sky))
    c.drawCircle(sw * .18, -shh * .02, shh * .22, paint(hexc("#FF5CA8", .9)))
    for i in range(1, 9):  # sun stripes
        c.drawRect(skia.Rect.MakeXYWH(-sw / 2, -shh * .02 + i * shh * .028, sw, shh * .008), paint(hexc("#3B1260")))
    mp = skia.Path(); mp.moveTo(-sw / 2, shh * .06)
    for i in range(9): mp.lineTo(-sw / 2 + sw * (i + .5) / 8, shh * (.06 - (.12 + .08 * ((i * 7) % 3)))); mp.lineTo(-sw / 2 + sw * (i + 1) / 8, shh * .06)
    mp.lineTo(sw / 2, shh * .06); mp.close(); c.drawPath(mp, paint(hexc("#12062A")))
    hor = shh * .06; scroll = (t * 0.9) % 1.0
    for i in range(10):
        f = ((i + scroll) / 10) ** 2; yy = hor + f * (shh / 2 - hor)
        c.drawLine(-sw / 2, yy, sw / 2, yy, paint(hexc("#35E2FF", .25 + .5 * f), stroke=1.5))
    for i in range(-8, 9):
        c.drawLine(i * sw * 0.02, hor, i * sw * 0.16, shh / 2, paint(hexc("#35E2FF", .45), stroke=1.5))
    c.drawCircle(0, -shh * .05, 9, paint(hexc(WHITE, .85), stroke=2)); c.drawCircle(0, -shh * .05, 2, paint(hexc(WHITE)))
    # scene 2: facecam bubble slides in
    s2 = ease_out((t - EV["scene"] - 0.05) / 0.4) if t > EV["scene"] else 0
    if s2 > 0:
        bx, by, br = sw / 2 - shh * .25 + (1 - s2) * shh * .6, shh / 2 - shh * .27, shh * .2
        c.drawCircle(bx, by, br + 4, paint(hexc(WHITE)))
        cs = skia.GradientShader.MakeLinear([skia.Point(bx, by - br), skia.Point(bx, by + br)], [hexc("#2E3440"), hexc("#151820")])
        c.drawCircle(bx, by, br, paint(hexc("#000000"), shader=cs))
        c.save(); pth = skia.Path(); pth.addCircle(bx, by, br); c.clipPath(pth, doAntiAlias=True)
        c.drawCircle(bx, by - br * .18, br * .34, paint(hexc("#C9A48A")))
        c.drawOval(skia.Rect.MakeLTRB(bx - br * .75, by + br * .22, bx + br * .75, by + br * 1.3), paint(hexc("#2F6BFF")))
        c.drawRRect(rr(bx, by - br * .44, br * .74, br * .22, br * .1), paint(hexc("#1A1A1A")))  # headset band
        c.restore()
    c.restore()
    c.drawRRect(clip, paint(hexc("#FFFFFF", .18), stroke=2))
    # HUD chips
    cs_ = 0.85 * (1 if cam[2] > 1.2 else 1.0)
    if t > EV["live"]:
        u = ease_out((t - EV["live"]) / 0.25)
        pulse = 0.6 + 0.4 * math.sin((t - EV["live"]) * 8)
        pill(c, -sw / 2 + 80, -shh / 2 + 34, T["live"], 22, hexc(WHITE), hexc(RED), dot=hexc(WHITE, pulse), a=u)
        text(c, T["watching"], -sw / 2 + 80 + text_w(T["live"], 22, "bold") / 2 + 50, -shh / 2 + 34, 20, hexc(WHITE, .85 * u), "semi", align="l")
    else:
        pill(c, -sw / 2 + 92, -shh / 2 + 34, "OFFLINE", 20, hexc(WHITE, .8), hexc("#000000", .55))
    sname = T["scene2"] if t > EV["scene"] + 0.15 else T["scene1"]
    text(c, sname, -sw / 2 + 24, shh / 2 - 28, 20, hexc(WHITE, .8), "bold", align="l", spacing=0.08)
    # mic indicator
    mx, my = sw / 2 - 34, -shh / 2 + 34; muted = t > EV["mute"] + 0.05
    c.drawCircle(mx, my, 22, paint(hexc(RED if muted else "#000000", .85 if muted else .5)))
    draw_icon(c, "mic", mx, my + 2, 15, WHITE, 1.0, 1.0 if muted else 0.0)
    c.restore(); c.restore()

def draw_resolve_text(c, W, H, cam, t, st, L):
    T = TEXT[st.lang]
    a = ease_out((t - EV["wordmark"]) / 0.45) * (1 - sstep(18.6, 18.8, t))
    if a > 0:
        x, y = L["word"]; size = L["word_size"]
        c.saveLayerAlpha(None, int(a * 255))
        tw = text_w("CORSAIR", size, "black") + 0.14 * size * 6
        # sails emblem (approximate, drawn in code): three swept blades
        ex = x - tw / 2 - size * 0.95; ey = y
        for i in range(3):
            k = ease_out((t - EV["wordmark"] - i * 0.07) / 0.4)
            h = size * (0.7 + 0.18 * i) * k; bx = ex + i * size * 0.3
            p = skia.Path(); p.moveTo(bx - size * 0.16, ey + size * 0.42); p.quadTo(bx + size * 0.18, ey + size * 0.1, bx + size * 0.28, ey + size * 0.42 - h * 1.15)
            p.quadTo(bx + size * 0.12, ey + size * 0.1, bx + size * 0.06, ey + size * 0.42); p.close()
            c.drawPath(p, paint(hexc(WHITE)))
        text(c, "CORSAIR", x + size * 0.35, y + (1 - a) * 20, size, hexc(WHITE), "black", spacing=0.14)
        am = ease_out((t - EV["model"]) / 0.4)
        if am > 0:
            mx, my = L["model"]
            text(c, T["model"], mx, my + (1 - am) * 14, size * 0.36, hexc(WHITE, am * .75), "bold", spacing=0.42)
        c.restore()
    if t > EV["tagline"] - 0.05:
        x, y = L["tag"]; size = L["tag_size"]; tag = T["tagline"]
        n = sum(1 for tt in st.tag_times if t >= tt); s = tag[:n]
        full = text_w(tag, size, "disp"); xx = x - full / 2
        fade = 1 - sstep(18.6, 18.8, t)
        c.saveLayerAlpha(None, int(fade * 255))
        text(c, s, xx, y, size, hexc(WHITE), "disp", align="l")
        cw = text_w(s, size, "disp")
        if (t * 3) % 1 < 0.6 or n < len(tag): c.drawRect(skia.Rect.MakeXYWH(xx + cw + 6, y - size * 0.42, 5, size * 0.85), paint(hexc(CYAN)))
        c.restore()

def background(c, W, H, cam, t):
    c.clear(hexc(BG))
    # floor gradient + a warm/cool light pool that follows the board
    sx, sy = project(W, H, cam, 0, 0)
    pool = skia.GradientShader.MakeRadial(skia.Point(sx, sy), max(W, H) * 0.7, [hexc("#12161C"), hexc(BG, 0)])
    c.drawRect(skia.Rect.MakeWH(W, H), paint(hexc("#000000"), shader=pool))
    rb = sstep(14.4, 15.4, t) * (1 - sstep(18.55, 18.8, t))
    if rb > 0:
        c.drawCircle(sx, sy, min(W, H) * 0.55, paint(rgbc(*hue(-t * .33), .10 * rb), blur=160))
    vg = skia.GradientShader.MakeRadial(skia.Point(W / 2, H / 2), math.hypot(W, H) * 0.62, [hexc("#000000", 0), hexc("#000000", .75)])
    c.drawRect(skia.Rect.MakeWH(W, H), paint(hexc("#000000"), shader=vg))

def endcard(c, W, H, t, cam, st, L):
    T = TEXT[st.lang]
    k = sstep(EV["to_endcard"], EV["endcard"], t)
    if k <= 0: return
    ex, ey = project(W, H, cam, *ESC); ey -= depth_px(cam, 15)
    size0 = KEY["ESC"]["pw"] * cam[2]; size = lerp(size0, math.hypot(W, H) * 1.05, ease_in(k) if k < 1 else 1)
    cx, cy = lerp(ex, W / 2, ease_io(k)), lerp(ey, H / 2, ease_io(k))
    c.drawRRect(rr(cx, cy, size, size, lerp(14, 0, k)), paint(hexc("#0B0C0F")))
    if k < 1: c.drawRRect(rr(cx, cy, size, size, lerp(14, 0, k)), paint(hexc(CYAN, .8), stroke=4)); return
    u = t - EV["endcard"]; s = L["endcard_s"]; ky = H * (0.37 if W > H else 0.4)
    # a single keycap with the monogram, pressed once (echo of the opening Esc)
    pr = press_curve(t, EV["dc_press"], .05, .25); ks = 260 * s; dp = 34 * s; tr = dp * 0.6 * pr
    app = back_out(u / 0.4)
    c.save(); c.translate(W / 2, ky); c.scale(app, app)
    glow = 0.35 + 0.65 * math.exp(-max(0, t - EV["dc_press"]) * 3) if t > EV["dc_press"] else 0.35
    sh = skia.GradientShader.MakeSweep(0, 0, [rgbc(*hue(i / 6 + u * .2)) for i in range(7)])
    c.drawRRect(rr(0, dp * 0.6, ks + 30, ks + 30, 40), paint(hexc(WHITE, glow), blur=40 * s, shader=sh))
    for i in range(6, -1, -1): c.drawRRect(rr(0, tr + (dp - tr) * i / 6, ks, ks, 36 * s), paint(hexc("#08090B" if i else "#1E2025")))
    c.drawRRect(rr(0, tr, ks, ks, 36 * s), paint(hexc("#FFFFFF", .06), stroke=2))
    text(c, AVATAR_INITIALS, 0, tr - 6 * s, 120 * s, hexc(WHITE), "black")
    c.restore()
    a = ease_out((u - 0.12) / 0.4)
    c.saveLayerAlpha(None, int(a * 255))
    text(c, NAME, W / 2, ky + 255 * s + (1 - a) * 20, 76 * s, hexc(WHITE), "black")
    text(c, HANDLE, W / 2, ky + 335 * s + (1 - a) * 20, 40 * s, hexc(CYAN), "bold")
    dsz = 26 * s if W > H else 25
    text(c, T["disclaimer"], W / 2, ky + 410 * s, dsz, hexc(SUB), "semi")
    c.restore()

# ---------------- frame ----------------
class Renderer:
    def __init__(self, orient, scale, lang):
        self.o = orient; self.L = layout(orient); self.scale = scale; self.st = State(lang)
        self.W, self.H = (1920, 1080) if orient == "L" else (1080, 1920)
        self.surf = skia.Surface(int(self.W * scale), int(self.H * scale)); self.cam = Cam(self.L["cam"])
    def draw(self, t):
        c = self.surf.getCanvas(); c.save(); c.scale(self.scale, self.scale)
        W, H = self.W, self.H; cam = self.cam.at(t)
        background(c, W, H, cam, t)
        if t < EV["endcard"]:
            draw_board(c, W, H, cam, t, self.st)
            draw_card(c, W, H, cam, t, self.st, self.L)
            draw_play_word(c, W, H, cam, t, self.st, self.L)
            draw_spot(c, W, H, cam, t, self.st)
            draw_switch_info(c, W, H, cam, t, self.st, self.L)
            draw_resolve_text(c, W, H, cam, t, self.st, self.L)
        endcard(c, W, H, t, cam, self.st, self.L)
        fi = 1 - sstep(0.0, 0.25, t); fo = sstep(DURATION - 0.35, DURATION, t)
        if fi + fo > 0: c.drawRect(skia.Rect.MakeWH(W, H), paint(hexc("#000000", max(fi, fo))))
        c.restore()
        return self.surf.makeImageSnapshot().toarray()
    def frame(self, t, fps):
        dt = 1 / fps; a, b = self.cam.at(t - dt / 2), self.cam.at(t + dt / 2)
        pa, pb = project(self.W, self.H, a, 0, 0), project(self.W, self.H, b, 0, 0)
        speed = math.hypot(pb[0] - pa[0], pb[1] - pa[1]) + abs(b[2] - a[2]) * 900 + abs(b[3] - a[3]) * 900
        n = 1 if speed < 5 else int(min(10, 3 + speed / 8))
        if n == 1: return self.draw(t)
        acc = sum(self.draw(t + dt * (k / n - 0.5)).astype(np.float32) for k in range(n)); return (acc / n).astype(np.uint8)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--orient", default="L"); ap.add_argument("--scale", type=float, default=1.0); ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--lang", default="en"); ap.add_argument("--out", required=True); ap.add_argument("--audio", default=None)
    ap.add_argument("--still", type=float, nargs="*")
    a = ap.parse_args(); R = Renderer(a.orient, a.scale, a.lang); audio = a.audio or f"{ROOT}/audio/mix_{a.lang}.wav"
    if a.still:
        import cv2
        for t in a.still: cv2.imwrite(a.out.replace(".png", f"_{t:05.2f}.png"), R.draw(t)[:, :, :3])
        sys.exit()
    w, h = R.surf.width(), R.surf.height()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(a.fps), "-i", "-"]
    if os.path.exists(audio): cmd += ["-i", audio, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    N = int(DURATION * a.fps)
    for f in range(N):
        ff.stdin.write(R.frame(f / a.fps, a.fps).tobytes())
        if f % (a.fps * 2) == 0: print(f"{f / a.fps:5.1f}s", flush=True)
    ff.stdin.close(); ff.wait(); print("done", a.out)
