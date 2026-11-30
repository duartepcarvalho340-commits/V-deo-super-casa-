# Corsair GALLEON 100 SD — spec ad (EN)

Independent concept by Duarte Carvalho (@duartecarvalho). Not affiliated with Corsair or Elgato.
Logo, wordmark, keyboard and UI are approximations drawn in code; the stream preview, viewer count and scenes are fictional.

**Concept — "Every key, a command."** A single Esc key drops and its light ripple builds the keyboard; letters fly out of
the keys to form words; the camera dives under a keycap to the linear switch (8,000 Hz); the numpad flips and morphs into
the built-in Stream Deck (12 LCD keys + 2 dials), which then drives a live stream; isometric pull-back with an RGB wave,
the tagline typed key by key, and an end card whose monogram sits on a keycap (echo of the opening).

## Files
- `code/timing.py` — scenes, events, on-screen text (`TEXT["en"|"pt"]`)
- `code/voice_en.py` — narration (Kokoro v1.0, voice `af_heart`) → `audio/voice_en.wav`
- `code/audio.py` — original synthwave score (120 BPM, A minor) + synthesised SFX + ducking → `audio/stems/mix_raw_en.wav`
- `code/render.py` — Skia 2.5D renderer, layouts `L` (1920×1080) and `V` (1080×1920), motion blur by sub-samples

## Re-render
```bash
python3 code/voice_en.py
python3 code/audio.py en
ffmpeg -y -i audio/stems/mix_raw_en.wav -af loudnorm=I=-14:TP=-1:LRA=11 -ar 48000 audio/mix_en.wav
python3 code/render.py --orient L --lang en --out exports/corsair_galleon_spec_EN_1920x1080.mp4
python3 code/render.py --orient V --lang en --out exports/corsair_galleon_spec_EN_1080x1920.mp4
# stills: python3 code/render.py --orient V --scale .5 --out previews/s.png --still 2 5 10 16
```

## Licences
- Voice: Kokoro-82M v1.0 (Apache-2.0). Fonts: Inter / Inter Display (SIL OFL 1.1).
- Music and SFX: original, synthesised in code. Libraries: skia-python (BSD-3), NumPy/SciPy (BSD), FFmpeg (LGPL/GPL).
- Product facts (GALLEON 100 SD: 12 LCD keys, 2 dials, 5" display, MLX Pulse linear pre-lubed switches, up to 8,000 Hz)
  from corsair.com, elgato.com and RTINGS (November 2026).
