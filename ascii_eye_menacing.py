#!/usr/bin/env python3
"""
OBJECT_002 // DIGITAL EYE — menacing cut

A big, dense, letter-built eye in the style of the blue "VISION" reference,
but red and hostile: a V-shaped upper lid like a lowered brow, a glowing
crimson iris, a vertical slit pupil that constricts as it locks onto you,
ember particles, and the occasional glitch slice.

How it works
------------
Unlike the point-cloud version, this is a character grid. Every cell is
classified by plain geometry each frame:

  almond   upper/lower lid curves; the upper curve dips toward the centre,
           which is what makes it look angry rather than surprised
  iris     a circle in pixel space, with radial streaks for texture
  pupil    a narrow vertical ellipse — a slit, not a round hole
  sclera   ash-grey with red veins creeping in from the corners
  brow     a heavy ridge of characters above the lid

Brightness picks the letter from a ramp, so shading is done with glyphs
the way the reference does it. Animation is aperture (blink), gaze,
pupil width, a slow push-in zoom, and glitch bands near the end.

Run it
------
  pip install numpy pillow
  python3 ascii_eye_menacing.py            # PNG + GIF
  python3 ascii_eye_menacing.py --mp4      # + MP4 (needs ffmpeg)
  python3 ascii_eye_menacing.py --still 0.8
"""

import argparse
import io
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WIDTH, HEIGHT = 540, 960
FPS, DURATION = 24, 6.0
CELL_W, CELL_H = 7, 10
RAMP = ".:;FLC#M@"                 # dark -> bright, letters like the reference
RNG = np.random.default_rng(11)

_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "C:/Windows/Fonts/consolab.ttf",                       # Windows
    "/System/Library/Fonts/Menlo.ttc",                     # macOS
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]
FONT_PATH = next((f for f in _FONT_CANDIDATES if Path(f).exists()),
                 _FONT_CANDIDATES[0])
FONT = ImageFont.truetype(FONT_PATH, 10)
UI = ImageFont.truetype(FONT_PATH, 15)
UI_SMALL = ImageFont.truetype(FONT_PATH, 12)

COLS, ROWS = WIDTH // CELL_W, HEIGHT // CELL_H
GX, GY = np.meshgrid(np.arange(COLS), np.arange(ROWS))
PX, PY = (GX + 0.5) * CELL_W, (GY + 0.5) * CELL_H
HASH = RNG.random((ROWS, COLS))            # stable per-cell randomness
EMBERS = RNG.uniform(0, 1, (45, 3))        # x, speed, phase


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def pose(t):
    """aperture, gaze_x, gaze_y, pupil_width, zoom"""
    aperture = 0.10 + 0.90 * smooth(0.10, 0.30, t)
    blink = smooth(0.55, 0.575, t) * (1 - smooth(0.575, 0.62, t))
    aperture *= 1 - 0.94 * blink
    # Looks left, right, then locks dead centre for the stare.
    gaze_x = (0.16 * math.sin(2 * math.pi * max(0.0, t - 0.30) * 1.1)
              * (1 - smooth(0.72, 0.85, t)))
    gaze_y = 0.05 * math.sin(2 * math.pi * max(0.0, t - 0.30) * 1.7)
    gaze_y *= 1 - smooth(0.72, 0.85, t)
    pupil = 1.0 - 0.45 * smooth(0.78, 0.95, t)   # constricts as it locks on
    zoom = 0.94 + 0.14 * smooth(0.65, 1.0, t)    # slow push-in
    return aperture, gaze_x, gaze_y, pupil, zoom


def render(t):
    aperture, gx, gy, pupil_w, zoom = pose(t)
    cx, cy = WIDTH / 2, HEIGHT * 0.46
    rx, ry = 252 * zoom, 178 * zoom
    u = (PX - cx) / rx
    v = (PY - cy) / ry

    # --- lid curves -------------------------------------------------------
    h = np.power(np.maximum(0.0, 1 - np.abs(u) ** 2.0), 0.80)
    # V-shaped upper lid: dips toward the centre like a lowered brow.
    top = -aperture * np.maximum(0.0, h - 0.38 * (1 - np.abs(u)) * h)
    bottom = aperture * 0.84 * h
    inside = (np.abs(u) < 1.0) & (v > top) & (v < bottom)

    # --- iris / pupil -----------------------------------------------------
    du, dv = u - gx, v - gy
    iris_r = np.sqrt((du / 0.42) ** 2 + (dv / 0.72) ** 2)
    in_iris = inside & (iris_r < 1.0)
    slit = (np.abs(du) < 0.068 * pupil_w
            * np.sqrt(np.maximum(0.0, 1 - (dv / 0.54) ** 2)))
    in_pupil = in_iris & slit & (np.abs(dv) < 0.54)
    angle = np.arctan2(dv / 0.72, du / 0.42)

    # --- shading ----------------------------------------------------------
    bright = np.zeros_like(u)
    color = np.zeros((ROWS, COLS, 3))

    # Sclera: ash grey, darker at the corners, red veins creeping in.
    vein = (np.abs(np.sin(angle * 9 + iris_r * 7 + HASH * 2)) > 0.965) \
        & (iris_r > 1.05)
    sclera_b = 0.40 + 0.30 * np.exp(-((np.abs(u)) ** 2) * 1.6) \
        + 0.10 * HASH
    m = inside & ~in_iris
    bright[m] = sclera_b[m]
    color[m] = [205, 210, 220]
    color[m & vein] = [205, 45, 50]
    bright[m & vein] = 0.75

    # Iris: dark rim, hot ring, radial streaks, brighter toward the pupil.
    streak = 0.72 + 0.28 * np.sin(angle * 42 + HASH * 3)
    iris_b = (0.55 + 0.65 * np.sin(np.pi * np.clip(iris_r, 0, 1)) ** 0.45) \
        * streak
    bright[in_iris] = iris_b[in_iris]
    color[in_iris] = [255, 38, 48]
    hot = in_iris & (iris_r > 0.82) & (iris_r < 0.97)   # glowing rim ring
    bright[hot] = 1.15
    color[hot] = [255, 90, 80]

    # Lid edge: a hard dark-red outline, heaviest on top.
    edge_top = (np.abs(u) < 1.02) & (np.abs(v - top) < 0.055)
    edge_bot = (np.abs(u) < 1.02) & (np.abs(v - bottom) < 0.04)
    bright[edge_top] = 0.85
    color[edge_top] = [160, 22, 30]
    bright[edge_bot] = 0.5
    color[edge_bot] = [120, 30, 34]

    # Brow ridge above the upper lid, angled down toward the centre.
    brow_v = top - 0.26 - 0.12 * (1 - np.abs(u))
    brow = (np.abs(u) < 0.92) & (np.abs(v - brow_v) < 0.05) & (aperture > 0.3)
    bright[brow] = 0.85 + 0.25 * HASH[brow]
    color[brow] = [205, 45, 48]

    # Lashes: sparse strokes hanging off the upper lid.
    lash = (np.abs(u) < 0.95) & (v < top) & (v > top - 0.14) \
        & (HASH > 0.82) & (aperture > 0.3)
    bright[lash] = 0.8
    color[lash] = [220, 200, 195]

    # Pupil stays a void; one hard catchlight.
    bright[in_pupil] = 0.0

    # Assembly reveal: cells switch on outward from the iris.
    reveal = smooth(0.0, 0.12, t - 0.045 * np.minimum(iris_r, 2.2)
                    - 0.05 * HASH)
    bright *= reveal

    # Flicker: a few cells swap glyph each frame so it feels alive.
    flicker = RNG.random((ROWS, COLS)) < 0.02

    img = Image.new("RGB", (WIDTH, HEIGHT), (3, 2, 4))
    draw = ImageDraw.Draw(img)

    # Glitch bands near the end: whole rows shoved sideways.
    glitch = {}
    if t > 0.86 and RNG.random() < 0.55:
        for _ in range(RNG.integers(1, 4)):
            row = int(RNG.integers(ROWS * 0.3, ROWS * 0.62))
            glitch[row] = int(RNG.integers(-26, 27))

    idx = np.argwhere(bright > 0.06)
    for row, col in idx:
        b = bright[row, col]
        level = int(np.clip(b, 0, 1.15) / 1.15 * (len(RAMP) - 1))
        if flicker[row, col]:
            level = max(0, min(len(RAMP) - 1, level + RNG.integers(-2, 3)))
        ch = RAMP[level]
        c = tuple(int(np.clip(x * (0.30 + 0.85 * min(b, 1.15)), 0, 255))
                  for x in color[row, col])
        x = PX[row, col] + glitch.get(row, 0)
        draw.text((x, PY[row, col]), ch, font=FONT, fill=c, anchor="mm")

    # Catchlight.
    if aperture > 0.4:
        px, py = cx + gx * rx - 24, cy + gy * ry - 42
        draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(255, 245, 240))

    # Embers drifting up.
    for ex, speed, phase in EMBERS:
        ey = 1.0 - ((t * speed * 0.7 + phase) % 1.0)
        x, y = ex * WIDTH, ey * HEIGHT * 0.92
        if abs(x - cx) < rx and abs(y - cy) < ry:
            continue
        draw.text((x, y), ".", font=FONT,
                  fill=(145, 42, 40), anchor="mm")

    # Red bloom.
    glow = img.filter(ImageFilter.GaussianBlur(7))
    img = Image.blend(img, Image.composite(
        glow, img, glow.convert("L").point(lambda val: min(255, val * 2))),
        0.6)
    draw = ImageDraw.Draw(img)

    # Vignette.
    vig = Image.new("L", (WIDTH, HEIGHT), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-WIDTH * 0.55, -HEIGHT * 0.05, WIDTH * 1.55, HEIGHT * 1.05],
               fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(140))
    img = Image.composite(img, Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0)),
                          vig)
    draw = ImageDraw.Draw(img)

    draw.text((WIDTH / 2, 86), "V I S I O N", font=UI,
              fill=(235, 225, 225), anchor="mm")
    draw.text((WIDTH / 2, HEIGHT - 64), "OBJECT_002 // DIGITAL EYE",
              font=UI_SMALL, fill=(150, 70, 72), anchor="mm")
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=float, metavar="T")
    ap.add_argument("--mp4", action="store_true")
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    if args.still is not None:
        path = out / f"ascii_eye_menacing_{args.still:.2f}.png"
        render(args.still).save(path)
        print(path)
        return

    frames = [render(i / (FPS * DURATION - 1))
              for i in range(int(FPS * DURATION))]
    poster = out / "ascii_eye_menacing.png"
    frames[int(len(frames) * 0.92)].save(poster)
    gif = out / "ascii_eye_menacing.gif"
    frames[0].save(gif, save_all=True, append_images=frames[1:],
                   duration=1000 / FPS, loop=0)
    print(poster)
    print(gif)
    if args.mp4:
        def png_bytes(im):
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            return buf.getvalue()
        proc = subprocess.run(
            ["ffmpeg", "-y", "-f", "image2pipe", "-framerate", str(FPS),
             "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart",
             str(out / "ascii_eye_menacing.mp4")],
            input=b"".join(png_bytes(f) for f in frames),
            capture_output=True)
        if proc.returncode:
            sys.exit(proc.stderr.decode()[-2000:])
        print(out / "ascii_eye_menacing.mp4")


if __name__ == "__main__":
    main()
