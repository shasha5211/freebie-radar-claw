#!/usr/bin/env python3
"""Render the DEV demo video: captioned slides with real run numbers.
Usage: python3 demo/make_video.py  (reads output/live/report.json)
Output: demo/freebie-radar-claw-demo.mp4  (1280x720, ~60s, silent + captions)
"""
import json
import pathlib
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "demo"
W, H = 1280, 720
BG = (13, 17, 23)
FG = (230, 237, 243)
ACCENT = (255, 107, 107)  # claw red
MUTED = (139, 148, 158)
GREEN = (63, 185, 80)

SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def font(path, size):
    return ImageFont.truetype(path, size)


def slide(name, title, lines, accent=ACCENT, mono=False, seconds=8):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=accent)
    d.text((70, 60), title, font=font(SANS_B, 46), fill=FG)
    y = 160
    body_font = font(MONO if mono else SANS, 30 if mono else 33)
    for line in lines:
        if line.startswith("## "):
            d.text((70, y), line[3:], font=font(SANS_B, 34), fill=accent)
            y += 56
            continue
        color = GREEN if line.startswith("+ ") else MUTED if line.startswith("- ") else FG
        for wrapped in textwrap.wrap(line, width=58) or [""]:
            # CJK fallback: draw with Noto when the line has CJK chars
            f = font(CJK, 30) if any("\u4e00" <= c <= "\u9fff" for c in wrapped) else body_font
            d.text((70, y), wrapped, font=f, fill=color)
            y += 46
        y += 8
    d.text((70, H - 60), "Freebie Radar Claw · OpenClaw Challenge: Round 2",
           font=font(SANS, 24), fill=MUTED)
    path = OUT / f"{name}.png"
    img.save(path)
    return path, seconds


SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
AMBER = (255, 179, 64)
CREAM = (243, 234, 216)

def ui_slide(report, seconds=12):
    """Faithful render of the glass dashboard UI (English edition)."""
    img = Image.new("RGB", (W, H), (11, 11, 15))
    glow = Image.new("RGB", (W, H), (11, 11, 15))
    g = ImageDraw.Draw(glow)
    g.ellipse([760, -260, 1420, 300], fill=(120, 66, 18))
    g.ellipse([-260, 240, 320, 760], fill=(96, 34, 44))
    g.ellipse([820, 520, 1460, 980], fill=(18, 74, 84))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(90)), 0.85)
    d = ImageDraw.Draw(img, "RGBA")
    d.text((64, 40), "////// Freebie Radar Claw", font=font(SERIF, 30), fill=CREAM)
    d.text((64, 92), "Today's radar", font=font(SERIF, 34), fill=CREAM)
    d.text((330, 104), "daily 12:22 scan - silent when nothing is new",
           font=font(SANS, 19), fill=(168, 154, 125))
    # paper ticket
    d.rounded_rectangle([64, 150, 760, 372], 8, fill=(240, 232, 214, 255))
    d.text((96, 176), "C L A I M A B L E   T O D A Y", font=font(SANS, 17), fill=(76, 70, 56))
    d.text((94, 202), str(report["accepted"]), font=font(SERIF, 92), fill=(23, 21, 15))
    d.text((300, 256), f"/ {report['scanned']} items", font=font(SERIF, 30), fill=(107, 98, 80))
    d.line([96, 322, 728, 322], fill=(185, 174, 148), width=1)
    d.text((96, 334), f"Top {len(report['digest'])} announced - "
           f"{len(report['borderline'])} borderline held for agent review",
           font=font(SANS, 19), fill=(76, 70, 56))
    for i, (w_, c) in enumerate([(210, (85,80,63)), (176, (143,134,114)),
                                 (140, (143,134,114)), (92, AMBER)]):
        y = 196 + i * 34
        d.rectangle([520, y, 520 + w_, y + 13], fill=c + (255,))
    # glass agent trace
    steps = [("Scan candidate pool", f"{report['scanned']} items", "done", (126,226,160)),
             ("Hard rule filter", "card / shipping / resold / carpool",
              f"-{report['rejected']}", (255,157,157)),
             ("Borderline review + dedupe", "state memory, no repeats",
              f"+{len(report['digest'])} new", (126,226,160))]
    d.text((800, 150), "Agent run - OpenClaw cron 12:22", font=font(MONO, 17),
           fill=(168, 154, 125))
    for i, (title, sub, tag, tc) in enumerate(steps):
        y = 186 + i * 66
        d.rounded_rectangle([800, y, 1216, y + 56], 14,
                            fill=(255, 255, 255, 18), outline=(255, 255, 255, 46))
        d.text((820, y + 14), title, font=font(SANS_B, 19), fill=CREAM)
        d.text((820, y + 36), sub, font=font(SANS, 15), fill=(168, 154, 125))
        d.text((1216 - d.textlength(tag, font=font(MONO, 16)) - 16, y + 18),
               tag, font=font(MONO, 16), fill=tc)
    # ranked rows
    d.text((64, 404), "Today's picks", font=font(SERIF, 30), fill=CREAM)
    cat = {"ai": "AI credits", "vps": "VPS / hosting"}
    for i, item in enumerate(report["digest"][:4]):
        y = 458 + i * 56
        d.ellipse([64, y, 112, y + 48], fill=(232, 220, 194, 255))
        d.text((88, y + 24), str(i + 1), font=font(SANS_B, 20),
               fill=(23, 21, 15), anchor="mm")
        title = item["title"][:52]
        d.text((132, y + 2), title, font=font(CJK, 21), fill=CREAM)
        d.text((132, y + 28), f"{cat.get(item['category'], item['category'])}"
               " - truly free - claim online", font=font(SANS, 16),
               fill=(168, 154, 125))
        d.text((1216, y + 8), str(item["score"]), font=font(SERIF, 30),
               fill=AMBER, anchor="ra")
        d.line([64, y + 52, 1216, y + 52], fill=(255, 255, 255, 28))
    path = OUT / "05-ui.png"
    img.save(path)
    return path, seconds


def main():
    report = json.loads((ROOT / "output/live/report.json").read_text())
    top = report["digest"][:4]
    slides = [
        slide("01-title", "Freebie Radar Claw", [
            "## An OpenClaw agent that hunts free resources",
            "AI credits, free VPS, free domains, free games —",
            "filtered by one person's strict claim rules,",
            "delivered as a one-minute Telegram digest.",
            "",
            "Workshop Wonders track",
        ], seconds=8),
        slide("02-problem", "The problem", [
            "Aggregators collect thousands of \"freebies\".",
            "Most are useless to a given person:",
            "- needs a credit card",
            "- physical prize, overseas shipping address",
            "- resold accounts / carpools in disguise",
            "- paid deals dressed as free",
            "",
            "Checking the firehose by hand: 30+ min/day.",
        ], seconds=10),
        slide("03-rules", "Rules first, LLM second", [
            "## Deterministic engine (zero-dependency Node)",
            "+ hard rejects, each with an explicit reason",
            "+ scoring by category, quality, free signals",
            "+ duplicate collapse by fingerprint",
            "",
            "## OpenClaw agent judgement pass",
            "+ borderline pile reviewed explicitly",
            "+ unclear claim path = held back, not guessed",
        ], seconds=10),
        slide("04-live", "Live run — 2026-12-17", [
            f"Scanned {report['scanned']} candidates",
            f"-> {report['accepted']} claimable, {report['rejected']} hard-rejected,",
            f"   {len(report['borderline'])} borderline held for review",
            "",
            *[f"+ [{t['category']}] {t['title'][:44]}" for t in top],
        ], seconds=12),
        ui_slide(report),
        slide("05-state", "Memory: silence is a feature", [
            "Every announced item's fingerprint is stored",
            "in state/seen.json.",
            "",
            "Second run over the same data:",
            f"Scanned {report['scanned']} -> {report['accepted']} claimable -> 0 new",
            "",
            "\"Nothing new worth claiming today.\"",
            "That is a complete report. No padding, ever.",
        ], mono=False, seconds=10),
        slide("06-schedule", "Where OpenClaw fits", [
            "+ skill: skills/freebie-radar/SKILL.md",
            "+ workspace persona: SOUL / AGENTS / USER",
            "+ cron: daily 12:22 Asia/Shanghai, isolated",
            "+ announce: Telegram digest, max 8 items",
            "",
            "The agent orchestrates, judges borderline",
            "items, and remembers. The engine never guesses.",
        ], seconds=10),
        slide("07-close", "Try it", [
            "node skills/freebie-radar/scripts/radar.mjs \\",
            "  --fixture fixtures/sample-items.json",
            "",
            "Run it twice. The second run announces nothing.",
            "",
            "Read-only by design: claiming stays human.",
        ], mono=True, seconds=8),
    ]

    concat = OUT / "slides.txt"
    with concat.open("w") as f:
        for path, seconds in slides:
            f.write(f"file '{path.name}'\nduration {seconds}\n")
        f.write(f"file '{slides[-1][0].name}'\n")

    out = OUT / "freebie-radar-claw-demo.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
        "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "medium",
        "-crf", "20", str(out),
    ], check=True, capture_output=True)
    print(out, out.stat().st_size)


if __name__ == "__main__":
    main()
