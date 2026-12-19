"""Render assets/demo.gif: kanjoos peek + outline on the benchmark's 3 MB log.

Needs Pillow (dev only; the skill itself stays standard-library only).

    python evals/find-root-cause-in-big-log/make_log.py /tmp/demo/server.log
    python tools/make_demo_gif.py skills/kanjoos/scripts/kanjoos.py /tmp/demo assets/demo.gif
"""
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

script, logdir, out = sys.argv[1], sys.argv[2], sys.argv[3]

FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 26)
BOLD = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 26)
BG = (17, 20, 24)
BAR = (30, 34, 40)
FG = (220, 224, 228)
DIM = (130, 138, 148)
GREEN = (61, 220, 151)
YELLOW = (244, 211, 94)
RED = (255, 120, 110)

CW = FONT.getbbox("M")[2]
LH = 34
COLS = 112
PAD = 28
W = PAD * 2 + CW * COLS
TOP = 56


def run(cmd):
    r = subprocess.run([sys.executable, "-I", script] + cmd, cwd=logdir, capture_output=True, text=True)
    return r.stdout.rstrip("\n").split("\n")


def shorten(line):
    # Drop the ISO timestamps so lines fit; the line numbers stay.
    import re
    line = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z ", "", line)
    line = line.replace(" at 10.0.3.12:5432", "")
    line = line.replace(" from /etc/app/prod.env", "")
    if len(line) > COLS:
        line = line[: COLS - 1] + "…"
    return line


peek = run(["peek", "server.log"])
outline = [shorten(l) for l in run(["outline", "server.log"])]

# Wrap the long peek line.
wrapped_peek = []
for l in peek:
    while len(l) > COLS:
        cut = l.rfind(" ", 0, COLS)
        wrapped_peek.append(l[:cut])
        l = "    " + l[cut + 1 :]
    wrapped_peek.append(l)
peek = wrapped_peek

c1 = "python kanjoos.py peek server.log"
c2 = "python kanjoos.py outline server.log"
total_rows = 2 + len(peek) + len(outline)
H = TOP + PAD + LH * total_rows + PAD


def color_for(line):
    if "ERROR" in line and not line.startswith("levels"):
        return RED
    if "<- last change" in line:
        return YELLOW
    if "too big" in line:
        return YELLOW
    if line.endswith(":"):
        return DIM
    return FG


def frame(rows):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, TOP - 12], fill=BAR)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([PAD + i * 30, 14, PAD + i * 30 + 16, 30], fill=c)
    d.text((W // 2, 22), "kanjoos: read a 3 MB log for ~250 tokens", font=FONT, fill=DIM, anchor="mm")
    y = TOP + 8
    for kind, text in rows:
        if kind == "cmd":
            d.text((PAD, y), "$ ", font=BOLD, fill=GREEN)
            d.text((PAD + CW * 2, y), text, font=BOLD, fill=FG)
        else:
            d.text((PAD, y), text, font=FONT, fill=color_for(text))
        y += LH
    return img


frames, durations = [], []


def add(rows, ms):
    frames.append(frame(rows))
    durations.append(ms)


rows = []
add(rows + [("cmd", "")], 600)
for i in range(3, len(c1) + 3, 3):
    add(rows + [("cmd", c1[:i] + "▌")], 70)
rows.append(("cmd", c1))
add(rows, 300)
rows += [("out", l) for l in peek]
add(rows, 2200)
rows.append(("out", ""))
for i in range(3, len(c2) + 3, 3):
    add(rows + [("cmd", c2[:i] + "▌")], 70)
rows.append(("cmd", c2))
add(rows, 300)
for l in outline:
    rows.append(("out", l))
    add(rows, 120)
add(rows, 6000)

pal = [f.convert("P", palette=Image.ADAPTIVE, colors=64) for f in frames]
pal[0].save(out, save_all=True, append_images=pal[1:], duration=durations, loop=0, optimize=True)
print(out, W, H, len(frames))
