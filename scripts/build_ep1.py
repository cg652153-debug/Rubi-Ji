import asyncio
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ART_DIR = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/08967889-31dc-4525-8f6d-b427e8309df2")
WORK_DIR = ART_DIR / "scratch" / "ep1_render"
WORK_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1280, 720
FPS = 24
SR = 44100

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

def load_font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)

def find_img(prefix):
    matches = sorted(ART_DIR.glob(f"{prefix}*.jpg"))
    if not matches:
        raise FileNotFoundError(f"Missing image with prefix {prefix}")
    return matches[-1]

IMAGES = {
    "intro": find_img("luck_thumb_b"),
    "rps": find_img("ep1_s01_rps"),
    "vending": find_img("ep1_s02_vending"),
    "quiz": find_img("ep1_s03_quiz"),
    "flea": find_img("ep1_s05_fleamarket"),
    "dial": find_img("ep1_s04_dial"),
    "street": find_img("luck_thumb_a"),
    "arcade": find_img("ep1_s06_arcade"),
    "reddial": find_img("ep1_s07_reddial"),
    "rain": find_img("ep1_s08_raincloud"),
    "rocket": find_img("ep1_s09_rocket"),
    "ep2": find_img("gravity_thumb_b"),
}

# 13 tightly paced scenes covering the FULL Episode 1 arc!
SCENES_EN = [
    {
        "id": "s00", "img": "intro", "motion": "zoom_in", "shake": 0, "fx": "sparkle",
        "hud": None, "hud_color": (34, 197, 94), "pause": 0.25, "sfx": "whoosh", "mood": "upbeat",
        "text": "What if you could choose your luck percentage every single morning?",
        "sub": "What if you could choose your LUCK every single morning?"
    },
    {
        "id": "s01", "img": "rps", "motion": "punch_left", "shake": 10, "fx": "sparkle",
        "hud": "MON · 90%  |  LEFT: 260%", "hud_color": (34, 197, 94), "pause": 0.25, "sfx": "hit", "mood": "upbeat",
        "text": "Today, you picked ninety percent. You beat your rival Maya eleven times straight at rock paper scissors. She stares at your hand like it has cheat codes.",
        "sub": "Today you picked 90%. 11 wins straight against Maya — she thinks it's cheat codes."
    },
    {
        "id": "s02", "img": "vending", "motion": "pan_right", "shake": 6, "fx": None,
        "hud": "MON · 90%  |  LEFT: 260%", "hud_color": (34, 197, 94), "pause": 0.22, "sfx": "clunk", "mood": "upbeat",
        "text": "You barely bump the vending machine with your elbow, and six bags of chips plus a chocolate bar drop straight into the tray.",
        "sub": "One tiny elbow bump... 6 bags of chips & chocolate drop for FREE."
    },
    {
        "id": "s03", "img": "quiz", "motion": "zoom_in", "shake": 0, "fx": "sparkle",
        "hud": "MON · 90%  |  SCORE: 100%", "hud_color": (34, 197, 94), "pause": 0.28, "sfx": "chime", "mood": "upbeat",
        "text": "On a surprise quiz, you guess C, A, B, D, C with your eyes closed. One hundred percent. The teacher checks her own answer key.",
        "sub": "Pop quiz guessed eyes closed: C-A-B-D-C. 100%. The teacher checks her key."
    },
    {
        "id": "s04", "img": "flea", "motion": "zoom_out", "shake": 0, "fx": None,
        "hud": "SUN MARKET  |  $2 DIAL", "hud_color": (234, 179, 8), "pause": 0.25, "sfx": "whoosh", "mood": "upbeat",
        "text": "Yesterday, your eight-year-old brother Toby bought this brass dial at a flea market for two bucks. He thought it was a broken watch.",
        "sub": "Your little brother Toby bought this brass dial for $2 at a flea market."
    },
    {
        "id": "s05", "img": "dial", "motion": "zoom_in_strong", "shake": 8, "fx": "glow_green",
        "hud": "RULE: 350% / WEEK  |  LOCKED", "hud_color": (34, 197, 94), "pause": 0.32, "sfx": "click", "mood": "upbeat",
        "text": "Here's the catch. You only get three hundred fifty percent for the entire week. Tap the rim, click, padlock shut until midnight. What's your seven-day split? Drop it in the comments.",
        "sub": "Catch: 350% for the WHOLE week. Tap the rim... CLICK. Locked until midnight!"
    },
    {
        "id": "s06", "img": "street", "motion": "pan_left", "shake": 0, "fx": None,
        "hud": "TUE · 85%  |  LEFT: 175%", "hud_color": (245, 158, 11), "pause": 0.25, "sfx": "whoosh", "mood": "upbeat",
        "text": "Tuesday, eighty-five percent. Every light turns green, while bad luck seems to follow poor Barry the delivery guy straight onto a banana peel.",
        "sub": "Tuesday: 85%. Every light turns green — while Barry eats a banana peel."
    },
    {
        "id": "s07", "img": "arcade", "motion": "zoom_in", "shake": 6, "fx": "sparkle",
        "hud": "WED · 80%  |  LEFT: 95%", "hud_color": (245, 158, 11), "pause": 0.28, "sfx": "chime", "mood": "upbeat",
        "text": "Wednesday, eighty percent. You play the claw machine once to grab a rare oven timer for your mom's bakery, and fourteen plushies rain down behind it. Thursday, you panic and spend ninety more.",
        "sub": "Wed: 80% (14 plushies + oven timer!). Thu: you panic and spend 90% more."
    },
    {
        "id": "s08", "img": "reddial", "motion": "zoom_in_strong", "shake": 14, "fx": "pulse_red",
        "hud": "THU NIGHT  |  5% LEFT!!", "hud_color": (239, 68, 68), "pause": 0.45, "sfx": "alarm", "mood": "tense",
        "text": "Then Thursday night hits. The dial flashes furious red. Only five percent left for three whole days. Friday locks at two. Saturday at two. Sunday at one.",
        "sub": "DANGER: 5% LEFT for 3 days!  FRI 2%  |  SAT 2%  |  SUN 1%."
    },
    {
        "id": "s09", "img": "rain", "motion": "pan_right", "shake": 4, "fx": "rain",
        "hud": "FRI · 2%  |  LEFT: 3%", "hud_color": (239, 68, 68), "pause": 0.30, "sfx": "thunder", "mood": "sad",
        "text": "Friday wakes up angry. A single tiny storm cloud follows only you under a sunny sky. Maya stands three feet away completely dry, wondering how you annoyed the weather.",
        "sub": "Friday: 2%. One angry raincloud follows ONLY you under a sunny sky."
    },
    {
        "id": "s10", "img": "rocket", "motion": "zoom_in_slow", "shake": 0, "fx": "rain_light",
        "hud": "FRI · 2%  |  THE PROMISE", "hud_color": (148, 163, 184), "pause": 0.75, "sfx": "silence", "mood": "sad",
        "text": "Then a freak gust slams Toby's cardboard rocket into the fountain. He doesn't even yell. He just shuts his crayon comic and whispers, I thought you were the lucky one.",
        "sub": "\"I thought you were the lucky one.\""
    },
    {
        "id": "s11", "img": "CUSTOM_COMIC", "motion": "zoom_in", "shake": 0, "fx": "sparkle",
        "hud": "SAT 2% -> SUN 1%  |  0% USED", "hud_color": (34, 197, 94), "pause": 0.35, "sfx": "chime", "mood": "warm",
        "text": "So Saturday, when a runaway bakery cart heads for traffic, you stop fighting two percent luck and use it. You hydroplane down the soapy laundromat ramp, rocket off a fluffy linen bin, save Toby, and catch all six tarts. On Sunday, with zero magic left, Toby fills the last page of his comic: Luckiest Day, zero percent used.",
        "sub": "You turn 2% bad luck into a superpower — saving Toby & the bakery!"
    },
    {
        "id": "s12", "img": "ep2", "motion": "zoom_in", "shake": 0, "fx": "sparkle",
        "hud": "NEXT EPISODE  |  GRAVITY", "hud_color": (56, 189, 248), "pause": 0.65, "sfx": "whoosh", "mood": "upbeat",
        "text": "Want to see what happens when Barry finds the dial and sets Monday to one hundred percent? Subscribe for Episode Two: What if you could choose your gravity every morning?",
        "sub": "Subscribe for EP. 2: What If You Could Choose Your GRAVITY?"
    },
]

SCENES_HI = [
    {
        "id": "s00", "img": "intro", "motion": "zoom_in", "shake": 0, "fx": "sparkle",
        "hud": None, "hud_color": (34, 197, 94), "pause": 0.25, "sfx": "whoosh", "mood": "upbeat",
        "text": "Agar tum har subah apna luck percentage khud choose kar sako, toh kya hoga?",
        "sub": "Agar tum har subah apna LUCK choose kar sako?"
    },
    {
        "id": "s01", "img": "rps", "motion": "punch_left", "shake": 10, "fx": "sparkle",
        "hud": "MON · 90%  |  LEFT: 260%", "hud_color": (34, 197, 94), "pause": 0.25, "sfx": "hit", "mood": "upbeat",
        "text": "Aaj tumne set kiya ninety percent. Meera ko rock paper scissor mein lagatar gyarah baar hara diya. Woh tumhare haath ko aise dekh rahi hai jaise cheat code laga ho.",
        "sub": "Aaj 90%! Meera ko lagatar 11 baar hara diya — full cheat code mode!"
    },
    {
        "id": "s02", "img": "vending", "motion": "pan_right", "shake": 6, "fx": None,
        "hud": "MON · 90%  |  LEFT: 260%", "hud_color": (34, 197, 94), "pause": 0.22, "sfx": "clunk", "mood": "upbeat",
        "text": "Bas kohni halka sa vending machine se lagi, aur chhah chips ke packet plus ek chocolate bar free mein gir gaye.",
        "sub": "Ek chhota sa touch... 6 chips & chocolate bar FREE!"
    },
    {
        "id": "s03", "img": "quiz", "motion": "zoom_in", "shake": 0, "fx": "sparkle",
        "hud": "MON · 90%  |  SCORE: 100%", "hud_color": (34, 197, 94), "pause": 0.28, "sfx": "chime", "mood": "upbeat",
        "text": "Surprise quiz mein aankhein band karke lagaya C, A, B, D, C. Poore one hundred percent! Ma'am khud apni answer key check karne lagi.",
        "sub": "Aankhein band: C-A-B-D-C -> 100%! Ma'am confused!"
    },
    {
        "id": "s04", "img": "flea", "motion": "zoom_out", "shake": 0, "fx": None,
        "hud": "SUNDAY MARKET  |  Rs. 50", "hud_color": (234, 179, 8), "pause": 0.25, "sfx": "whoosh", "mood": "upbeat",
        "text": "Kal tumhare chhote bhai Kabir ko Sunday market mein sirf pachaas rupaye ka ye brass dial mila tha. Usse laga ye tooti hui ghadi hai.",
        "sub": "Chhote bhai Kabir ne sirf Rs. 50 mein ye brass dial kharida tha."
    },
    {
        "id": "s05", "img": "dial", "motion": "zoom_in_strong", "shake": 8, "fx": "glow_green",
        "hud": "RULE: 350% / WEEK  |  LOCKED", "hud_color": (34, 197, 94), "pause": 0.32, "sfx": "click", "mood": "upbeat",
        "text": "Asli twist ye hai. Pure hafte ke liye sirf three hundred fifty percent milta hai. Ek baar rim dabaya, click, raat barah baje tak lock. Apna seven day plan comments mein likho.",
        "sub": "Twist: pure hafte ke liye sirf 350%! Click... raat 12 baje tak LOCK!"
    },
    {
        "id": "s06", "img": "street", "motion": "pan_left", "shake": 0, "fx": None,
        "hud": "TUE · 85%  |  LEFT: 175%", "hud_color": (245, 158, 11), "pause": 0.25, "sfx": "whoosh", "mood": "upbeat",
        "text": "Tuesday, eighty five percent. Har traffic light green ho gayi, aur bechare Raju Bhaiya kele ke chhilke pe fisal gaye.",
        "sub": "Tuesday: 85%. Har light green — Raju Bhaiya fisal gaye!"
    },
    {
        "id": "s07", "img": "arcade", "motion": "zoom_in", "shake": 6, "fx": "sparkle",
        "hud": "WED · 80%  |  LEFT: 95%", "hud_color": (245, 158, 11), "pause": 0.28, "sfx": "chime", "mood": "upbeat",
        "text": "Wednesday, eighty percent. Maa ki bakery ke liye oven timer nikaalne gaye, aur chaudah soft toys saath mein gir gaye. Thursday ko ghabra kar ninety percent aur uda diya.",
        "sub": "Wed: 80% (14 soft toys + timer!). Thu: panic mein 90% khatam!"
    },
    {
        "id": "s08", "img": "reddial", "motion": "zoom_in_strong", "shake": 14, "fx": "pulse_red",
        "hud": "THU NIGHT  |  SIRF 5%!", "hud_color": (239, 68, 68), "pause": 0.45, "sfx": "alarm", "mood": "tense",
        "text": "Phir aayi Thursday ki raat. Dial lal chamakne laga. Teen din bache hain, aur sirf five percent luck! Friday two percent, Saturday two, Sunday sirf one.",
        "sub": "DANGER: 3 din bache, SIRF 5%!  FRI 2% | SAT 2% | SUN 1%"
    },
    {
        "id": "s09", "img": "rain", "motion": "pan_right", "shake": 4, "fx": "rain",
        "hud": "FRI · 2%  |  LEFT: 3%", "hud_color": (239, 68, 68), "pause": 0.30, "sfx": "thunder", "mood": "sad",
        "text": "Friday ne uthte hi badla liya. Dhoop ke beech ek akela gussail baadal sirf tum pe baras raha hai. Meera bilkul sookhi khadi soch rahi hai, aakhir hua kya.",
        "sub": "Friday: 2%. Poori dhoop mein ek baadal sirf TUM pe baras raha hai!"
    },
    {
        "id": "s10", "img": "rocket", "motion": "zoom_in_slow", "shake": 0, "fx": "rain_light",
        "hud": "FRI · 2%  |  THE PROMISE", "hud_color": (148, 163, 184), "pause": 0.75, "sfx": "silence", "mood": "sad",
        "text": "Phir hawa ke jhonke se Kabir ka rocket fountain mein gir gaya. Woh chillaya bhi nahi. Bas apni comic band karke bola, mujhe laga tha tum lucky wale bhai ho.",
        "sub": "\"Mujhe laga tha tum lucky wale bhai ho.\""
    },
    {
        "id": "s11", "img": "CUSTOM_COMIC", "motion": "zoom_in", "shake": 0, "fx": "sparkle",
        "hud": "SAT 2% -> SUN 1%  |  0% USED", "hud_color": (34, 197, 94), "pause": 0.35, "sfx": "chime", "mood": "warm",
        "text": "Isliye Saturday jab bakery trolley traffic ki taraf bhaagi, tumne bad luck ko hi weapon bana diya! Soap wale ramp se fisal ke bin se launch maara, Kabir ko bachaya, aur poore chhah tarts pakad liye. Sunday ko bina magic, Kabir ne comic ke aakhri page pe likha: Luckiest Day, zero percent used.",
        "sub": "2% bad luck ko hi weapon bana ke Kabir aur bakery bacha liye!"
    },
    {
        "id": "s12", "img": "ep2", "motion": "zoom_in", "shake": 0, "fx": "sparkle",
        "hud": "NEXT EPISODE  |  GRAVITY", "hud_color": (56, 189, 248), "pause": 0.65, "sfx": "whoosh", "mood": "upbeat",
        "text": "Jab Raju Bhaiya Monday ko one hundred percent set kar denge toh kya hoga? Subscribe karo Episode Two ke liye: Agar tum har subah apni Gravity choose kar sako!",
        "sub": "Subscribe karo EP. 2: Apni GRAVITY Choose Karo!"
    },
]

def _draw_star(draw, cx, cy, r_out, r_in, fill, outline=(24, 24, 32), width=2):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=fill, outline=outline)

def build_custom_comic_frame():
    """Creates a gorgeous 1280x720 animated 2D motion-graphic card for the Saturday Climax + Panel 5 payoff!"""
    img = Image.new("RGB", (W, H), (245, 236, 212))
    d = ImageDraw.Draw(img)

    # Subtle paper grid lines
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill=(235, 224, 198), width=1)
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=(235, 224, 198), width=1)

    # Title banner with crisp drawn arrow
    d.rounded_rectangle([96, 38, W - 96, 122], radius=22, fill=(24, 24, 32), outline=(255, 255, 255), width=4)
    f_title = load_font(42)
    t_left = "SATURDAY 2% RESCUE"
    t_right = "SUNDAY 0% USED"
    d.text((150, 56), t_left, font=f_title, fill=(250, 204, 21))
    d.line([(628, 80), (682, 80)], fill=(34, 197, 94), width=8)
    d.polygon([(704, 80), (674, 62), (674, 98)], fill=(34, 197, 94))
    d.text((730, 56), t_right, font=f_title, fill=(74, 222, 128))

    # Left half: comic action flow diagram (Weaponizing 2% Bad Luck!)
    d.rounded_rectangle([58, 152, 616, 595], radius=24, fill=(255, 255, 255), outline=(24, 24, 32), width=6)
    f_sub = load_font(28)
    d.text((88, 174), "HOW YOU BEAT 2% LUCK:", font=f_sub, fill=(220, 38, 38))

    steps = [
        ("1. SOAPY ALLEY TILE", "Intentionally hydroplane!", (59, 130, 246)),
        ("2. FLUFFY LINEN BIN", "Brakes snap: turbo slide!", (245, 158, 11)),
        ("3. HOODIE TRAMPOLINE", "Save brother + catch all 6 tarts!", (34, 197, 94)),
    ]
    for idx, (st, sd, col) in enumerate(steps):
        yy = 232 + idx * 112
        d.rounded_rectangle([86, yy, 588, yy + 88], radius=16, fill=col, outline=(24, 24, 32), width=4)
        d.text((108, yy + 14), st, font=load_font(26), fill=(255, 255, 255))
        d.text((108, yy + 48), sd, font=load_font(21, bold=False), fill=(248, 250, 252))
        if idx < 2:
            d.polygon([(336, yy + 106), (318, yy + 88), (354, yy + 88)], fill=(24, 24, 32))

    # Right half: Completed Panel 5 Card with bright smiling brother art!
    d.rounded_rectangle([656, 152, W - 58, 595], radius=24, fill=(255, 251, 235), outline=(24, 24, 32), width=6)
    d.rounded_rectangle([684, 180, W - 86, 232], radius=12, fill=(254, 240, 138), outline=(24, 24, 32), width=3)
    p5_lbl = "PANEL 5  ·  COMIC ENDING"
    pw = d.textlength(p5_lbl, font=load_font(26))
    d.text((684 + (W - 86 - 684 - pw) / 2, 192), p5_lbl, font=load_font(26), fill=(24, 24, 32))

    # Embed bright happy smiling Toby image centered cleanly (crop top-center)
    src = Image.open(IMAGES["flea"]).convert("RGB")
    sw, sh = src.size
    crop = src.crop((int(sw * 0.14), int(sh * 0.08), int(sw * 0.86), int(sh * 0.82)))
    mini_bg = crop.resize((508, 238), Image.Resampling.LANCZOS)
    img.paste(mini_bg, (684, 252))
    d.rectangle([684, 252, 684 + 508, 252 + 238], outline=(24, 24, 32), width=5)

    # Corner badge tucked bottom-right so smiling face stays 100% clear
    d.rounded_rectangle([992, 428, 1178, 476], radius=12, fill=(34, 197, 94), outline=(24, 24, 32), width=4)
    d.text((1008, 439), "SAVED 6 / 6", font=load_font(23), fill=(255, 255, 255))

    # Clean bold caption + vector golden stars (no missing unicode glyphs!)
    cap1 = "LUCKIEST DAY"
    cap2 = "0%  LUCK  USED"
    cw1 = d.textlength(cap1, font=load_font(38))
    cw2 = d.textlength(cap2, font=load_font(30))
    d.text((684 + (508 - cw1) / 2, 502), cap1, font=load_font(38), fill=(24, 24, 32))
    x_c2 = 684 + (508 - cw2) / 2
    d.text((x_c2, 548), cap2, font=load_font(30), fill=(22, 163, 74))
    _draw_star(d, x_c2 - 28, 563, 14, 6, (250, 204, 21))
    _draw_star(d, x_c2 + cw2 + 28, 563, 14, 6, (250, 204, 21))

    out = WORK_DIR / "custom_comic_panel5.jpg"
    img.save(out, quality=95)
    return out

def get_duration(path):
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True
    )
    return float(res.stdout.strip())

async def synth_all(scenes, voice, rate, lang_tag):
    vo_dir = WORK_DIR / f"vo_{lang_tag}"
    vo_dir.mkdir(parents=True, exist_ok=True)
    durations = []
    mp3s = []
    fallback_voices = {
        "en": ["en-US-AndrewMultilingualNeural", "en-US-AndrewNeural", "en-US-BrianNeural", "en-US-GuyNeural"],
        "hinglish": ["en-IN-PrabhatNeural", "en-IN-NeerjaNeural", "hi-IN-MadhurNeural"],
    }.get(lang_tag, [voice])
    for s in scenes:
        mp3 = vo_dir / f"{s['id']}.mp3"
        if mp3.exists() and mp3.stat().st_size > 2000:
            dur = get_duration(mp3)
            durations.append(dur)
            mp3s.append(mp3)
            print(f"  [{lang_tag}] {s['id']}: {dur:.2f}s (cached)")
            continue
        ok = False
        for attempt in range(8):
            use_voice = voice if attempt < 2 else fallback_voices[attempt % len(fallback_voices)]
            try:
                comm = edge_tts.Communicate(s["text"], voice=use_voice, rate=rate)
                await asyncio.wait_for(comm.save(str(mp3)), timeout=18.0)
                if mp3.exists() and mp3.stat().st_size > 1500:
                    ok = True
                    break
            except Exception as e:
                if mp3.exists():
                    mp3.unlink()
                print(f"  [{lang_tag}] {s['id']} retry {attempt+1} ({use_voice}): {type(e).__name__}")
                await asyncio.sleep(1.0 + min(3.0, attempt * 0.6))
        if not ok:
            raise RuntimeError(f"Failed to synth {lang_tag}/{s['id']}")
        dur = get_duration(mp3)
        durations.append(dur)
        mp3s.append(mp3)
        print(f"  [{lang_tag}] {s['id']}: {dur:.2f}s ({use_voice})")
        await asyncio.sleep(0.8)
    return mp3s, durations

def make_sfx_wav(kind, dur=0.5):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    sig = np.zeros_like(t)
    if kind == "whoosh":
        noise = np.random.uniform(-1, 1, len(t))
        env = np.sin(np.pi * t / dur) ** 2
        # simple moving average bandpass feel
        kernel = np.ones(18) / 18
        sig = np.convolve(noise, kernel, mode="same") * env * 0.45
    elif kind == "hit":
        f = np.linspace(190, 45, len(t))
        env = np.exp(-10 * t)
        sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * env * 0.7
    elif kind == "clunk":
        for offset, freq in [(0.0, 260), (0.12, 320), (0.24, 390)]:
            m = t >= offset
            tt = t[m] - offset
            sig[m] += np.sin(2 * np.pi * freq * tt) * np.exp(-20 * tt) * 0.35
    elif kind == "chime":
        for offset, freq in [(0.0, 523.25), (0.09, 659.25), (0.18, 783.99), (0.27, 1046.5)]:
            m = t >= offset
            tt = t[m] - offset
            sig[m] += np.sin(2 * np.pi * freq * tt) * np.exp(-6 * tt) * 0.25
    elif kind == "click":
        env = np.exp(-65 * t)
        sig = (np.sin(2 * np.pi * 1600 * t) + 0.6 * np.sin(2 * np.pi * 2400 * t)) * env * 0.45
    elif kind == "alarm":
        # ominous low brass drop
        f = np.linspace(130, 55, len(t))
        env = np.exp(-2.2 * t)
        sig = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * env * 0.55
    elif kind == "thunder":
        noise = np.random.uniform(-1, 1, len(t))
        kernel = np.ones(65) / 65
        sig = np.convolve(noise, kernel, mode="same") * np.exp(-2.5 * t) * 0.9
    return sig

def build_audio_track(scenes, vo_mp3s, vo_durs, out_wav):
    """Mixes voiceover + subtle procedural mood music bed + SFX stingers."""
    # Decode all voiceovers to float numpy arrays
    vo_arrays = []
    scene_starts = []
    cursor = 0.0
    for s, mp3, dur in zip(scenes, vo_mp3s, vo_durs):
        raw_wav = mp3.with_suffix(".wav")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(raw_wav)],
            check=True
        )
        with wave.open(str(raw_wav), "rb") as wf:
            pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        vo_arrays.append(pcm)
        scene_starts.append(cursor)
        cursor += len(pcm) / SR + s["pause"]

    total_len = int(math.ceil((cursor + 0.4) * SR))
    mix_vo = np.zeros(total_len, dtype=np.float32)
    mix_sfx = np.zeros(total_len, dtype=np.float32)
    mix_bgm = np.zeros(total_len, dtype=np.float32)

    # Place VO & SFX
    for s, start, pcm in zip(scenes, scene_starts, vo_arrays):
        idx = int(start * SR)
        mix_vo[idx:idx + len(pcm)] += pcm
        if s["sfx"] and s["sfx"] != "silence":
            sfx = make_sfx_wav(s["sfx"], dur=0.55 if s["sfx"] not in ("alarm", "thunder") else 1.1)
            end = min(total_len, idx + len(sfx))
            mix_sfx[idx:end] += sfx[:end - idx] * 0.42

    # Procedural background music per scene mood (clean, light, non-fatiguing!)
    upbeat_notes = [261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 392.00]
    tense_notes = [130.81, 130.81, 123.47, 130.81]
    warm_notes = [261.63, 329.63, 392.00, 493.88, 392.00, 329.63]
    for i, s in enumerate(scenes):
        st = scene_starts[i]
        en = scene_starts[i + 1] if i + 1 < len(scenes) else cursor + 0.3
        mood = s["mood"]
        i0, i1 = int(st * SR), min(total_len, int(en * SR))
        n = i1 - i0
        if n <= 0:
            continue
        t = np.arange(n) / SR
        bed = np.zeros(n, dtype=np.float32)
        if mood == "upbeat":
            step = 0.28
            for k in range(int((en - st) / step) + 1):
                f = upbeat_notes[k % len(upbeat_notes)]
                k0 = int(k * step * SR)
                k1 = min(n, k0 + int(step * SR))
                if k0 >= n:
                    break
                tt = np.arange(k1 - k0) / SR
                bed[k0:k1] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-9 * tt) * 0.08
        elif mood == "tense":
            step = 0.48
            for k in range(int((en - st) / step) + 1):
                f = tense_notes[k % len(tense_notes)]
                k0 = int(k * step * SR)
                k1 = min(n, k0 + int(step * SR))
                if k0 >= n:
                    break
                tt = np.arange(k1 - k0) / SR
                bed[k0:k1] += np.sin(2 * np.pi * f * tt) * np.exp(-5 * tt) * 0.14
        elif mood == "sad":
            bed += np.sin(2 * np.pi * 174.61 * t) * 0.045 + np.sin(2 * np.pi * 220.0 * t) * 0.035
        elif mood == "warm":
            step = 0.45
            for k in range(int((en - st) / step) + 1):
                f = warm_notes[k % len(warm_notes)]
                k0 = int(k * step * SR)
                k1 = min(n, k0 + int(step * SR))
                if k0 >= n:
                    break
                tt = np.arange(k1 - k0) / SR
                bed[k0:k1] += np.sin(2 * np.pi * f * tt) * np.exp(-4.5 * tt) * 0.08
        # soft fade edges so moods never click
        fade = min(int(0.08 * SR), n // 2)
        if fade > 0:
            bed[:fade] *= np.linspace(0, 1, fade)
            bed[-fade:] *= np.linspace(1, 0, fade)
        mix_bgm[i0:i1] += bed

    master = mix_vo * 0.92 + mix_sfx * 0.55 + mix_bgm * 0.85
    peak = np.max(np.abs(master)) or 1.0
    if peak > 0.96:
        master = master * (0.96 / peak)
    pcm16 = (master * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm16.tobytes())

    scene_total_durs = [len(p) / SR + s["pause"] for p, s in zip(vo_arrays, scenes)]
    return scene_total_durs, cursor

def wrap_caption(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def render_video(scenes, scene_durs, audio_wav, out_mp4, comic_path):
    """Pipes 1280x720 RGB frames straight into ffmpeg H.264 + AAC mux."""
    # Preload scaled master canvases (1.18x overscan for silky Ken Burns!)
    loaded = {}
    OW, OH = int(W * 1.18), int(H * 1.18)
    for k, p in IMAGES.items():
        loaded[k] = Image.open(p).convert("RGB").resize((OW, OH), Image.Resampling.LANCZOS)
    loaded["CUSTOM_COMIC"] = Image.open(comic_path).convert("RGB").resize((OW, OH), Image.Resampling.LANCZOS)

    font_hud = load_font(23)
    font_sub = load_font(31)

    rng = np.random.default_rng(42)
    rain_drops = [(int(rng.integers(0, W)), int(rng.integers(0, H)), int(rng.integers(18, 34))) for _ in range(90)]
    sparkles = [(int(rng.integers(60, W - 60)), int(rng.integers(80, H - 140)), float(rng.random() * 6.28)) for _ in range(18)]

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_wav),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-shortest",
        "-movflags", "+faststart",
        str(out_mp4)
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    global_frame = 0
    for s_idx, (s, dur) in enumerate(zip(scenes, scene_durs)):
        base = loaded[s["img"]]
        n_frames = max(1, int(round(dur * FPS)))
        motion = s["motion"]
        shake_amp = s["shake"]
        fx = s["fx"]

        for f in range(n_frames):
            u = f / max(1, n_frames - 1)
            # Smooth ease-in-out
            eu = u * u * (3 - 2 * u)

            if motion == "zoom_in":
                scale = 1.0 + 0.11 * eu
                cx, cy = 0.5, 0.5
            elif motion == "zoom_in_strong":
                scale = 1.0 + 0.16 * eu
                cx, cy = 0.52, 0.48
            elif motion == "zoom_in_slow":
                scale = 1.0 + 0.08 * eu
                cx, cy = 0.45, 0.50
            elif motion == "zoom_out":
                scale = 1.13 - 0.11 * eu
                cx, cy = 0.5, 0.5
            elif motion == "pan_right":
                scale = 1.12
                cx, cy = 0.25 + 0.50 * eu, 0.5
            elif motion == "pan_left":
                scale = 1.12
                cx, cy = 0.75 - 0.50 * eu, 0.5
            elif motion == "punch_left":
                scale = 1.08 + 0.08 * min(1.0, u * 3.0)
                cx, cy = 0.46, 0.48
            else:
                scale = 1.04
                cx, cy = 0.5, 0.5

            crop_w = OW / scale
            crop_h = OH / scale
            max_x = OW - crop_w
            max_y = OH - crop_h
            x0 = max(0, min(max_x, max_x * cx))
            y0 = max(0, min(max_y, max_y * cy))

            # Impact camera shake during first 0.35s of scene
            if shake_amp > 0 and f < 9:
                decay = 1.0 - f / 9.0
                x0 = max(0, min(max_x, x0 + math.sin(f * 2.7) * shake_amp * decay))
                y0 = max(0, min(max_y, y0 + math.cos(f * 3.3) * shake_amp * 0.7 * decay))

            frame = base.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((W, H), Image.Resampling.BILINEAR)
            d = ImageDraw.Draw(frame, "RGBA")

            # Subtle animated atmosphere FX
            if fx in ("rain", "rain_light"):
                cnt = 70 if fx == "rain" else 28
                for rx, ry, rlen in rain_drops[:cnt]:
                    yy = (ry + global_frame * 26) % (H + 40) - 20
                    xx = (rx - global_frame * 3) % W
                    d.line([(xx, yy), (xx - 3, yy + rlen)], fill=(200, 225, 255, 130 if fx == "rain" else 85), width=2)
            elif fx == "sparkle":
                for sx, sy, ph in sparkles[:12]:
                    a = 0.5 + 0.5 * math.sin(global_frame * 0.25 + ph)
                    if a > 0.65:
                        r = int(4 + 7 * (a - 0.65) / 0.35)
                        al = int(200 * (a - 0.65) / 0.35)
                        d.line([(sx - r, sy), (sx + r, sy)], fill=(255, 245, 160, al), width=2)
                        d.line([(sx, sy - r), (sx, sy + r)], fill=(255, 245, 160, al), width=2)
            elif fx == "pulse_red":
                a = int(38 + 38 * (0.5 + 0.5 * math.sin(global_frame * 0.45)))
                d.rectangle([0, 0, W, H], outline=(239, 68, 68, min(255, a * 3)), width=18)
                d.rectangle([0, 0, W, H], fill=(239, 68, 68, a // 2))
            elif fx == "glow_green":
                a = int(20 + 20 * (0.5 + 0.5 * math.sin(global_frame * 0.3)))
                d.rectangle([0, 0, W, H], outline=(34, 197, 94, a * 4), width=10)

            # White flash transition on first 3 frames of energetic scenes
            if s_idx > 0 and f < 3 and s["sfx"] in ("hit", "alarm", "click"):
                d.rectangle([0, 0, W, H], fill=(255, 255, 255, 140 - f * 45))

            # HUD Pill Badge (Top-Right)
            if s["hud"]:
                txt = s["hud"]
                tw = d.textlength(txt, font=font_hud)
                px0 = W - tw - 56
                py0 = 26
                col = s["hud_color"]
                d.rounded_rectangle([px0, py0, W - 26, py0 + 44], radius=22,
                                    fill=(15, 23, 42, 220), outline=(col[0], col[1], col[2], 255), width=3)
                d.text((px0 + 16, py0 + 9), txt, font=font_hud, fill=(255, 255, 255, 255))

            # Bottom styled subtitle bar (only visible over soft dark pill for crisp readability!)
            lines = wrap_caption(d, s["sub"], font_sub, W - 180)
            lh = 40
            box_h = len(lines) * lh + 22
            by0 = H - box_h - 24
            max_lw = max((d.textlength(ln, font=font_sub) for ln in lines), default=200)
            bx0 = (W - max_lw) / 2 - 28
            bx1 = (W + max_lw) / 2 + 28
            d.rounded_rectangle([bx0, by0, bx1, by0 + box_h], radius=18,
                                fill=(12, 16, 28, 210), outline=(255, 255, 255, 45), width=2)
            for li, ln in enumerate(lines):
                lw = d.textlength(ln, font=font_sub)
                d.text(((W - lw) / 2 + 2, by0 + 11 + li * lh + 2), ln, font=font_sub, fill=(0, 0, 0, 220))
                d.text(((W - lw) / 2, by0 + 11 + li * lh), ln, font=font_sub, fill=(255, 255, 255, 255))

            proc.stdin.write(frame.tobytes())
            global_frame += 1

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with code {rc}")
    print(f"RENDERED {out_mp4} ({global_frame} frames, {global_frame / FPS:.1f}s)")

async def build_edition(lang_tag, scenes, voice, rate, comic_path):
    print(f"\n=== BUILDING {lang_tag.upper()} EDITION ===")
    vo_mp3s, vo_durs = await synth_all(scenes, voice, rate, lang_tag)
    out_wav = WORK_DIR / f"master_{lang_tag}.wav"
    scene_durs, total = build_audio_track(scenes, vo_mp3s, vo_durs, out_wav)
    print(f"  Audio total duration: {total:.2f}s")
    out_mp4 = ART_DIR / f"episode1_luck_{lang_tag}.mp4"
    render_video(scenes, scene_durs, out_wav, out_mp4, comic_path)
    return out_mp4

async def main():
    comic_path = build_custom_comic_frame()
    print("Built custom comic graphic:", comic_path)
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    if which in ("en", "both"):
        await build_edition("en", SCENES_EN, "en-US-AndrewMultilingualNeural", "+4%", comic_path)
    if which in ("hi", "both"):
        await build_edition("hinglish", SCENES_HI, "en-IN-PrabhatNeural", "+4%", comic_path)

if __name__ == "__main__":
    asyncio.run(main())
