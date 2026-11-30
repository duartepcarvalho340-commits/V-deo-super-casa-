"""Editable timing for the Corsair GALLEON 100 SD spec film (independent concept). Seconds.
Times follow the approved EN narration (audio/voice_timing_en.json)."""
FPS = 60
DURATION = 21.0

SCENES = {
    "intro":   (0.0, 1.85),   # a single Esc key drops, presses, light ripple builds the keyboard
    "play":    (1.85, 3.25),  # P-L-A-Y pressed, letters fly out of the keys into the word
    "switch":  (3.25, 6.9),   # dive into a key: keycap lifts, linear switch, 8,000 Hz
    "numpad":  (6.9, 9.2),    # pan to the numpad; it flips and morphs into the Stream Deck
    "deck":    (9.2, 11.45),  # 12 LCD keys power on, two dials turn
    "actions": (11.45, 14.0), # go live, mute, switch scenes on a floating preview
    "resolve": (14.0, 18.7),  # pull back to isometric, RGB wave, wordmark, typed tagline
    "endcard": (18.7, 21.0),  # Esc echo grows into the creator card (2 s held)
}

EVENTS = {
    "esc_drop": 0.15, "esc_press": 0.55,
    "play_keys": [2.0, 2.16, 2.32, 2.48],
    "dive": 3.3, "cap_lift": 3.75, "chip_linear": 3.8, "chip_lube": 4.15,
    "hz_start": 4.85, "hz_end": 5.95, "cap_back": 6.45,
    "pan": 6.95, "flip": 7.95, "morph": 8.55, "morph_end": 9.15,
    "lcd_on": 9.35, "dials": 10.8,
    "live": 11.65, "mute": 12.38, "scene": 12.98, "game_keys": 13.95,
    "pullback": 14.0, "wordmark": 15.32, "model": 15.8, "tagline": 17.36, "tagline_end": 18.44,
    "to_endcard": 18.7, "endcard": 19.0, "dc_press": 19.2,
}

TEXT = {
    "en": {"play": "PLAY", "chip1": "MLX PULSE · LINEAR", "chip2": "PRE-LUBED", "hz_label": "POLLING RATE",
           "live": "LIVE", "muted": "MIC MUTED", "scene1": "SCENE 1 · GAME", "scene2": "SCENE 2 · GAME + CAM",
           "watching": "1.2K watching", "model": "GALLEON 100 SD", "tagline": "Every key, a command.",
           "disclaimer": "Independent concept · not affiliated with Corsair"},
    "pt": {"play": "JOGAR", "chip1": "MLX PULSE · LINEAR", "chip2": "PRÉ-LUBRIFICADOS", "hz_label": "TAXA DE SONDAGEM",
           "live": "EM DIRETO", "muted": "MICRO DESLIGADO", "scene1": "CENA 1 · JOGO", "scene2": "CENA 2 · JOGO + CÂMARA",
           "watching": "1,2 mil a ver", "model": "GALLEON 100 SD", "tagline": "Cada tecla, um comando.",
           "disclaimer": "Conceito independente · sem afiliação à Corsair"},
}

NAME = "Duarte Carvalho"
HANDLE = "@duartecarvalho"
AVATAR_INITIALS = "DC"
