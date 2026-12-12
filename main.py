#!/usr/bin/env python3
"""Daily Unknown: generate one vertical narrated Short from a curated fact bank."""
import asyncio
import json
import math
import os
import random
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import edge_tts

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
TOPICS_FILE = ROOT / "scripts" / "topics.json"
WIDTH, HEIGHT, FPS = 1080, 1920, 30
VOICE = os.getenv("TTS_VOICE", "en-US-GuyNeural")
TODAY = date.today()

def run(cmd):
    subprocess.run(cmd, check=True)

def find_font():
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf"
    ]
    for p in candidates:
        if Path(p).exists():
            return p
    return None

def make_background(title, path, seed):
    random.seed(seed)
    img = Image.new("RGB", (WIDTH, HEIGHT), (5, 8, 15))
    px = img.load()
    # Deep navy vertical gradient with a subtle central glow.
    for y in range(HEIGHT):
        for x in range(WIDTH):
            glow = max(0, 1 - math.sqrt(((x-WIDTH*0.52)/(WIDTH*0.8))**2 + ((y-HEIGHT*0.48)/(HEIGHT*0.7))**2))
            noise = random.randint(-2, 2)
            px[x, y] = (
                max(0, int(4 + 5*glow + noise)),
                max(0, int(8 + 13*glow + noise)),
                max(0, int(17 + 27*glow + noise))
            )
    overlay = Image.new("RGBA", img.size, (0,0,0,0))
    d = ImageDraw.Draw(overlay)
    # Atmospheric rings and particles.
    for r, a in [(260, 18), (390, 14), (530, 10)]:
        d.ellipse((WIDTH//2-r, 760-r, WIDTH//2+r, 760+r), outline=(90,155,190,a), width=3)
    for _ in range(100):
        x, y = random.randint(30, WIDTH-30), random.randint(100, HEIGHT-100)
        rad = random.choice([1, 2, 3])
        d.ellipse((x-rad,y-rad,x+rad,y+rad), fill=(150,190,220,random.randint(25,90)))
    # Abstract horizon / light beam.
    d.polygon([(0,1250),(WIDTH,1100),(WIDTH,HEIGHT),(0,HEIGHT)], fill=(5,12,23,130))
    d.polygon([(WIDTH//2-8,300),(WIDTH//2+8,300),(WIDTH//2+300,1450),(WIDTH//2-300,1450)], fill=(75,125,160,12))
    overlay = overlay.filter(ImageFilter.GaussianBlur(1))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(img)
    font_path = find_font()
    title_font = ImageFont.truetype(font_path, 76) if font_path else ImageFont.load_default()
    small_font = ImageFont.truetype(font_path, 28) if font_path else ImageFont.load_default()
    draw.text((72, 130), "DAILY UNKNOWN  /  FIELD NOTE", font=small_font, fill=(130,185,210,255), stroke_width=0)
    # Wrap headline to a maximum width.
    words, lines, line = title.split(), [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0,0), test, font=title_font)[2] <= WIDTH-144:
            line = test
        else:
            lines.append(line); line = word
    if line: lines.append(line)
    y = 330
    for ln in lines[:3]:
        draw.text((72,y), ln, font=title_font, fill=(242,247,250,255), stroke_width=2, stroke_fill=(5,8,15,255))
        y += 100
    draw.line((72, y+28, 280, y+28), fill=(87,174,205,255), width=7)
    draw.text((72, HEIGHT-155), "THE WORLD IS STRANGER THAN YOU THINK.", font=small_font, fill=(150,175,190,255))
    img.convert("RGB").save(path, quality=94)

def ass_time(seconds):
    h = int(seconds // 3600); m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def make_ass(narration, duration, path):
    words = narration.split()
    # Show short, readable caption chunks, timed evenly across narration.
    chunks = [" ".join(words[i:i+5]) for i in range(0, len(words), 5)]
    total_chars = sum(max(1, len(c)) for c in chunks)
    cursor = 0.45
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {WIDTH}", f"PlayResY: {HEIGHT}",
        "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,DejaVu Sans, fifty, &H00FFFFFF,&H0000FFFF,&HCC000000,&H66000000,1,0,0,0,100,100,1,0,1,4,1,2,90,90,250,1".replace("fifty","52"),
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
    ]
    usable = max(1.0, duration - 0.8)
    for chunk in chunks:
        span = usable * max(1, len(chunk)) / total_chars
        start = cursor
        end = min(duration, cursor + span + 0.18)
        safe = chunk.replace("{", "(").replace("}", ")")
        lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Default,,0,0,0,,{safe}")
        cursor += span
    path.write_text("\n".join(lines), encoding="utf-8")

async def make_voice(text, path):
    communicate = edge_tts.Communicate(text, VOICE, rate="+3%", volume="+0%")
    await communicate.save(str(path))

def probe_duration(path):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ], text=True).strip()
    return float(result)

def main():
    OUT.mkdir(exist_ok=True)
    topics = json.loads(TOPICS_FILE.read_text(encoding="utf-8"))
    # Date-based rotation means the scheduled run picks a different topic each day.
    topic = topics[(TODAY.toordinal() - 1) % len(topics)]
    slug = re.sub(r"[^a-z0-9]+", "-", topic["id"].lower()).strip("-")
    stem = f"{TODAY.isoformat()}-{slug}"
    bg, voice, ass, video = [OUT / f"{stem}.{ext}" for ext in ("png","mp3","ass","mp4")]
    print(f"Generating: {topic['title']}")

    make_background(topic["title"], bg, TODAY.toordinal())
    asyncio.run(make_voice(topic["narration"], voice))
    duration = probe_duration(voice)
    make_ass(topic["narration"], duration, ass)

    frames = max(1, math.ceil(duration * FPS))
    # Slow zoom gives the still background a subtle documentary-camera movement.
    vf = (
        f"zoompan=z='min(zoom+0.00035,1.055)':d={frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"s={WIDTH}x{HEIGHT}:fps={FPS},"
        f"subtitles={ass.as_posix()}:fontsdir=/usr/share/fonts/truetype/dejavu"
    )
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-i", str(bg), "-i", str(voice),
        "-vf", vf, "-t", f"{duration:.2f}", "-r", str(FPS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-shortest", "-movflags", "+faststart", str(video)
    ])

    description = (
        f"{topic['description']}\n\n"
        f"Source for further reading: {topic['source']}\n\n"
        "#DailyUnknown #Shorts #Facts #Documentary"
    )
    (OUT / f"{stem}-upload.txt").write_text(
        f"TITLE: {topic['title'].title()} | Daily Unknown #Shorts\n\n"
        f"DESCRIPTION:\n{description}\n\n"
        f"NARRATION:\n{topic['narration']}\n",
        encoding="utf-8"
    )
    print(f"SUCCESS: {video}")
    print(f"Duration: {duration:.1f}s")

if __name__ == "__main__":
    main()
