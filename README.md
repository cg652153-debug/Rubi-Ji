# Rubi-Ji — 3D "What If" Animated YouTube Pipeline

Reusable **Blender 4.0 (`EEVEE`) + Python + FFmpeg** pipeline for producing viral second-person POV *"What If"* animated storytelling episodes inspired by hybrid 2D-in-3D YouTube formats.

## Project Structure
- `scripts/blender_ep1_3d.py` — Shots 1–3: Macro 3D Brass Dial (green → red flip + orbiting gold coins), School Courtyard RPS showdown (coin burst + Maya jump), and Storm Cloud twist (rain + puddle).
- `scripts/blender_ep1_part2.py` — Shots 4–6: School Hallway Vending Machine cascade, Neon Arcade Golden Claw Machine plushie burst, and Sloped Laundromat Alley linen-bin rescue climax.
- `scripts/stitch_3d_movie.py` — Chronological 6-shot assembler (720p lanczos upscale, HUD pills, captions, neural VO, mood music, frame-locked SFX).
- `scripts/build_ep1.py` — Alternate 2D-keyframe motion-comic renderer (English + Hinglish via `edge-tts`).
- `docs/` — Complete Episode 1 (*Luck*) English & Hinglish scripts, AI visual prompt sheet, Shorts teaser pack, and Episode 2 (*Gravity*) production pack.

## Render Locally (Much Faster on GPU!)
```bash
# Part 1: Shots 1-3 (Dial, Courtyard, Raincloud)
RES_X=1280 RES_Y=720 SAMPLES=16 blender --background --python scripts/blender_ep1_3d.py

# Part 2: Shots 4-6 (Hallway, Arcade, Climax)
RES_X=1280 RES_Y=720 SAMPLES=16 blender --background --python scripts/blender_ep1_part2.py

# Stitch into final 1280x720 24fps MP4
python3 scripts/stitch_3d_movie.py
```

> **Note:** On headless Linux without a display, wrap `blender` with `xvfb-run -a`. Update `OUT_DIR` / `ART` paths at the top of the scripts to point to your local output directory.
