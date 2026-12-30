import math
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/08967889-31dc-4525-8f6d-b427e8309df2")
OUT = ART / "scratch" / "blender_ep1"
VO = ART / "scratch" / "ep1_render" / "vo_en"
P1 = OUT / "frames"
P2 = OUT / "frames_part2"

W, H = 1280, 720
FPS = 24
SRC_FPS = 12  # frame_step=2 from 24fps Blender timeline
SR = 44100

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
font_hud = ImageFont.truetype(FONT_BOLD, 22)
font_sub = ImageFont.truetype(FONT_BOLD, 29)

# Exact chronological 6-shot edit (19.0s total = 228 real 3D frames @ 12fps -> 24fps!)
p1_all = sorted(P1.glob("f_*.png"))      # 120 frames: [0:36]=Dial, [36:84]=Courtyard, [84:120]=Raincloud
p2_all = sorted(P2.glob("p2_*.png"))     # 108 frames: [0:36]=Hallway, [36:72]=Arcade, [72:108]=Climax

SHOTS = [
    {
        "name": "dial", "frames": p1_all[0:36], "hud": "RULE: 350% / WEEK", "col": (34, 197, 94),
        "sub": "What if you could choose your LUCK every morning?",
        "vo": ("s00.mp3", 0.0, 2.9), "mood": "upbeat"
    },
    {
        "name": "courtyard", "frames": p1_all[36:84], "hud": "MON · 90%  |  LEFT: 260%", "col": (34, 197, 94),
        "sub": "90%: 11 wins straight against Maya!",
        "vo": ("s01.mp3", 0.0, 3.8), "mood": "upbeat"
    },
    {
        "name": "vending", "frames": p2_all[0:36], "hud": "MON · 90%  |  FREE SNACKS", "col": (34, 197, 94),
        "sub": "One tiny elbow bump... FREE snacks pour out!",
        "vo": ("s02.mp3", 0.0, 2.85), "mood": "upbeat"
    },
    {
        "name": "arcade", "frames": p2_all[36:72], "hud": "WED · 80%  |  LEFT: 95%", "col": (245, 158, 11),
        "sub": "80% at the arcade: 14 plushies in ONE try!",
        "vo": ("s07.mp3", 0.0, 2.85), "mood": "upbeat"
    },
    {
        "name": "rain", "frames": p1_all[84:120], "hud": "FRI · 2%  |  LEFT: 3%", "col": (239, 68, 68),
        "sub": "Then the budget runs out: 2% LUCK hits back!",
        "vo": ("s09.mp3", 0.0, 2.85), "mood": "sad"
    },
    {
        "name": "climax", "frames": p2_all[72:108], "hud": "SAT · 2% RESCUE!", "col": (56, 189, 248),
        "sub": "So you ride 2% bad luck to save the day!",
        "vo": ("s11.mp3", 0.0, 2.85), "mood": "hero"
    },
]

def load_wav(mp3_path):
    tmp = OUT / (mp3_path.stem + "_st.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3_path), "-ar", str(SR), "-ac", "1", str(tmp)], check=True)
    with wave.open(str(tmp), "rb") as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

def add_at(dst, src, sec, gain=1.0):
    i0 = int(sec * SR)
    if i0 >= len(dst): return
    n = min(len(src), len(dst) - i0)
    dst[i0:i0+n] += src[:n] * gain

def build_audio(shot_durs):
    total = sum(shot_durs)
    N = int(math.ceil(total * SR))
    mix = np.zeros(N, dtype=np.float32)
    rng = np.random.default_rng(7)

    starts = []
    cur = 0.0
    for d in shot_durs:
        starts.append(cur)
        cur += d

    # VO cues cleanly faded inside each shot window
    for s, st, dur in zip(SHOTS, starts, shot_durs):
        fname, off, max_len = s["vo"]
        pcm = load_wav(VO / fname)
        i0 = int(off * SR)
        seg = pcm[i0:i0 + int(min(max_len, dur - 0.12) * SR)].copy()
        fade = min(int(0.14 * SR), len(seg) // 4)
        if fade > 0:
            seg[-fade:] *= np.linspace(1, 0, fade)
        add_at(mix, seg, st + 0.06, 0.94)

    # Frame-locked SFX hits!
    # 1) Dial red flip click + low drop (1.75s)
    tc = np.linspace(0, 0.35, int(SR * 0.35), endpoint=False)
    add_at(mix, (np.sin(2*np.pi*1650*tc) + 0.5*np.sin(2*np.pi*2500*tc)) * np.exp(-55*tc), 1.72, 0.45)
    ta = np.linspace(0, 0.85, int(SR * 0.85), endpoint=False)
    add_at(mix, np.sin(2*np.pi*np.cumsum(np.linspace(140, 52, len(ta)))/SR) * np.exp(-2.8*ta), 1.75, 0.42)

    # 2) Courtyard coin burst chime (3.0 + 1.72 = 4.72s)
    for k, freq in enumerate([784, 988, 1175, 1568, 1976]):
        tt = np.linspace(0, 0.42, int(SR * 0.42), endpoint=False)
        add_at(mix, np.sin(2*np.pi*freq*tt) * np.exp(-7*tt), starts[1] + 1.72 + k * 0.055, 0.22)

    # 3) Vending machine clunk (starts[2] + 1.0s)
    for k, freq in enumerate([240, 300, 360, 420]):
        tt = np.linspace(0, 0.22, int(SR * 0.22), endpoint=False)
        add_at(mix, np.sin(2*np.pi*freq*tt) * np.exp(-18*tt), starts[2] + 1.0 + k * 0.11, 0.34)

    # 4) Arcade plushie jackpot chime (starts[3] + 1.4s)
    for k, freq in enumerate([523, 659, 784, 1046, 1318]):
        tt = np.linspace(0, 0.35, int(SR * 0.35), endpoint=False)
        add_at(mix, np.sin(2*np.pi*freq*tt) * np.exp(-8*tt), starts[3] + 1.4 + k * 0.06, 0.20)

    # 5) Thunder + rain on Shot 5 (raincloud)
    t_th = np.linspace(0, 1.35, int(SR * 1.35), endpoint=False)
    add_at(mix, np.convolve(rng.uniform(-1, 1, len(t_th)), np.ones(60)/60, mode="same") * np.exp(-2.2*t_th), starts[4], 0.72)
    t_rn = np.linspace(0, shot_durs[4], int(SR * shot_durs[4]), endpoint=False)
    add_at(mix, np.convolve(rng.uniform(-1, 1, len(t_rn)), np.ones(6)/6, mode="same") * 0.055, starts[4], 1.0)

    # 6) Turbo slide whoosh + hero chord on Shot 6 (climax!)
    t_wh = np.linspace(0, 1.2, int(SR * 1.2), endpoint=False)
    add_at(mix, np.convolve(rng.uniform(-1, 1, len(t_wh)), np.ones(18)/18, mode="same") * np.sin(np.pi * t_wh / 1.2)**2, starts[5], 0.42)
    for f in (261.63, 329.63, 392.00, 523.25):
        thc = np.linspace(0, shot_durs[5], int(SR * shot_durs[5]), endpoint=False)
        add_at(mix, np.sin(2*np.pi*f*thc) * np.exp(-0.9*thc), starts[5] + 0.05, 0.08)

    # Light upbeat pluck bed under Shots 1..4
    up_end = starts[4]
    notes = [261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 392.00]
    step = 0.25
    for k in range(int(up_end / step)):
        f = notes[k % len(notes)]
        tt = np.linspace(0, step, int(SR * step), endpoint=False)
        add_at(mix, np.sin(2*np.pi*f*tt) * np.exp(-8*tt), k * step, 0.085)

    pk = np.max(np.abs(mix)) or 1.0
    if pk > 0.95: mix *= (0.95 / pk)
    wav_path = OUT / "full_3d_audio.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((mix * 32767).astype(np.int16).tobytes())
    return wav_path, total

def render():
    shot_durs = [len(s["frames"]) / SRC_FPS for s in SHOTS]
    wav_path, total = build_audio(shot_durs)
    print(f"Total shots: {len(SHOTS)}, total duration: {total:.2f}s")

    mp4_out = ART / "episode1_3d_full_movie.mp4"
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        str(mp4_out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    count = 0
    for s_idx, s in enumerate(SHOTS):
        for fi, fp in enumerate(s["frames"]):
            img = Image.open(fp).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
            d = ImageDraw.Draw(img, "RGBA")

            # Subtle white flash cut on energetic shot transitions
            if s_idx > 0 and fi == 0:
                d.rectangle([0, 0, W, H], fill=(255, 255, 255, 110))

            # HUD Pill top-right
            htxt = s["hud"]
            hw = d.textlength(htxt, font=font_hud)
            col = s["col"]
            d.rounded_rectangle([W - hw - 52, 24, W - 24, 66], radius=21,
                                fill=(12, 16, 28, 220), outline=(col[0], col[1], col[2], 255), width=3)
            d.text((W - hw - 38, 33), htxt, font=font_hud, fill=(255, 255, 255, 255))

            # Clean subtitle pill bottom-center
            stxt = s["sub"]
            sw = d.textlength(stxt, font=font_sub)
            bx0 = (W - sw) / 2 - 26
            bx1 = (W + sw) / 2 + 26
            d.rounded_rectangle([bx0, H - 76, bx1, H - 24], radius=16,
                                fill=(12, 16, 28, 210), outline=(255, 255, 255, 45), width=2)
            d.text(((W - sw) / 2, H - 64), stxt, font=font_sub, fill=(255, 255, 255, 255))

            raw = img.tobytes()
            # 12fps -> 24fps clean duplicate (exact 19.0s sync!)
            proc.stdin.write(raw)
            proc.stdin.write(raw)
            count += 2

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited {rc}")
    print(f"BUILT {mp4_out} ({count} frames, {count / FPS:.2f}s)")

if __name__ == "__main__":
    render()
