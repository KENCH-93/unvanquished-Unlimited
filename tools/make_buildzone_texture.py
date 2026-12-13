"""make_buildzone_texture.py - gfx/buildzone/edge.png : 256x64 RGBA, premultiplied white (tinted by vertex color).
Row 0 = v 0 (top). Rows 0-1 empty (guard against wrap bleed), rows 2-7 bright band, then a veil fading to 0.
Along u (256 px = one 128u dash period): bright dash, soft ramp, dim gap (never fully off), periodic.
Usage: python tools/make_buildzone_texture.py [out.png]"""
import math, sys
from pathlib import Path
from PIL import Image

W, H = 256, 64
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "unvanquished_src.dpkdir" / "gfx" / "buildzone" / "edge.png"

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def dash(u):  # u in [0,1), periodic
    if u < 0.60: return 1.0
    if u < 0.70: return 1.0 - 0.70 * smooth((u - 0.60) / 0.10)   # ramp down to 0.30
    if u < 0.92: return 0.30
    return 0.30 + 0.70 * smooth((u - 0.92) / 0.08)               # ramp up to 1.0 at u=1 -> continuous with u=0

def profile(y):
    if y < 2: return 0.0
    if y < 8: return 1.0 if 3 <= y <= 6 else 0.6                 # bright band
    if y >= 60: return 0.0
    p = 0.55 * math.exp(-(y - 7) / 11.0)                         # veil
    return p * smooth((60 - y) / 8.0)

img = Image.new("RGBA", (W, H))
px = img.load()
for y in range(H):
    for x in range(W):
        u = x / W
        v = profile(y) * dash(u)
        if y >= 8:
            v *= 0.75 + 0.25 * math.cos(2 * math.pi * 4 * u)      # faint vertical streaks in the veil
        c = int(round(255 * max(0.0, min(1.0, v))))
        px[x, y] = (c, c, c, c)
OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT, optimize=True)
print(f"wrote {OUT}")
