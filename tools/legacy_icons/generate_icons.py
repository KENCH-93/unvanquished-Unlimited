"""
Generate buildable icons with recognizable silhouettes.
Requires Pillow: pip install Pillow
"""
import os
from PIL import Image, ImageDraw

ICONS_DIR = "unvanquished_src.dpkdir/icons"
SIZE = 64
os.makedirs(ICONS_DIR, exist_ok=True)

def save(img, name):
    path = os.path.join(ICONS_DIR, name)
    img.save(path, "JPEG", quality=92)
    print(f"  {name}")

def new(bg):
    img = Image.new("RGB", (SIZE, SIZE), bg)
    draw = ImageDraw.Draw(img)
    return img, draw

def border(draw, color=(0,0,0), width=2):
    draw.rectangle([0, 0, SIZE-1, SIZE-1], outline=color, width=width)

# ── SPRINGBOARD (human, teal) ─────────────────────────────────────────────────
img, d = new((20, 160, 180))
# Platform base
d.rectangle([8, 46, 56, 54], fill=(200, 240, 255))
# Upward arrow shaft
d.rectangle([28, 20, 36, 46], fill=(255, 255, 255))
# Arrowhead
d.polygon([(18, 24), (46, 24), (32, 8)], fill=(255, 255, 255))
border(d, (0, 80, 100))
save(img, "iconb_springboard.jpg")

# ── SPIKE TRAP (alien, dark red) ──────────────────────────────────────────────
img, d = new((100, 10, 10))
# Ground line
d.rectangle([6, 50, 58, 54], fill=(160, 40, 40))
# Three spikes
for cx in [16, 32, 48]:
    d.polygon([(cx-8, 50), (cx+8, 50), (cx, 12)], fill=(220, 80, 80))
    d.polygon([(cx-6, 50), (cx+6, 50), (cx, 14)], fill=(255, 160, 160))
border(d, (60, 0, 0))
save(img, "iconb_spike_trap.jpg")

# ── GRASS (alien, green) ──────────────────────────────────────────────────────
img, d = new((20, 80, 20))
# Ground
d.rectangle([4, 48, 60, 56], fill=(30, 120, 30))
# Grass blades
blades = [(14, 48, 10, 12), (24, 48, 4, 8), (32, 48, 14, 20),
          (40, 48, 4, 8),   (50, 48, 10, 14)]
for bx, by, bw, bh in blades:
    points = [(bx, by), (bx+bw, by), (bx + bw//2, by - bh)]
    d.polygon(points, fill=(80, 200, 60))
    d.polygon([(bx+1, by), (bx+bw-1, by), (bx + bw//2, by - bh + 3)],
              fill=(120, 230, 90))
border(d, (0, 50, 0))
save(img, "iconb_grass.jpg")

# ── TREE (alien, dark green) ──────────────────────────────────────────────────
img, d = new((15, 60, 15))
# Trunk
d.rectangle([26, 42, 38, 56], fill=(100, 60, 20))
# Three layers of foliage (bottom to top, getting smaller)
layers = [(8, 42, 56, 20), (12, 28, 52, 18), (18, 16, 46, 16)]
for lx, ly, rx, h in layers:
    d.polygon([(lx, ly), (rx, ly), ((lx+rx)//2, ly-h)], fill=(40, 160, 40))
    d.polygon([(lx+4, ly), (rx-4, ly), ((lx+rx)//2, ly-h+4)], fill=(70, 200, 60))
border(d, (0, 40, 0))
save(img, "iconb_tree.jpg")

# ── CRATE (human, brown wood) ─────────────────────────────────────────────────
img, d = new((120, 80, 30))
# Box face
d.rectangle([8, 8, 56, 56], fill=(160, 110, 45))
# Wood planks (horizontal lines)
for y in [20, 32, 44]:
    d.rectangle([8, y, 56, y+2], fill=(100, 65, 20))
# Vertical divider
d.rectangle([30, 8, 32, 56], fill=(100, 65, 20))
# Corner reinforcements
for x, y in [(8,8),(50,8),(8,50),(50,50)]:
    d.rectangle([x, y, x+6, y+6], fill=(80, 50, 15))
border(d, (60, 35, 10))
save(img, "iconb_crate.jpg")

# ── CONTAINER (human, metal blue) ────────────────────────────────────────────
img, d = new((30, 60, 120))
d.rectangle([8, 14, 56, 52], fill=(60, 100, 180))
for y in [22, 32, 42]:
    d.rectangle([8, y, 56, y+2], fill=(40, 70, 140))
for x in [20, 32, 44]:
    d.rectangle([x, 14, x+2, 52], fill=(40, 70, 140))
d.rectangle([8, 48, 56, 52], fill=(80, 130, 200))
border(d, (20, 40, 90))
save(img, "iconb_container.jpg")

# ── PILLAR (human, grey stone) ───────────────────────────────────────────────
img, d = new((70, 70, 80))
d.rectangle([22, 6, 42, 58], fill=(160, 160, 175))
d.rectangle([14, 6, 50, 14], fill=(180, 180, 195))
d.rectangle([14, 50, 50, 58], fill=(180, 180, 195))
d.rectangle([24, 14, 40, 50], fill=(140, 140, 155))
border(d, (40, 40, 50))
save(img, "iconb_pillar.jpg")

# ── PLANK (human, wood) ──────────────────────────────────────────────────────
img, d = new((100, 65, 25))
d.rectangle([6, 24, 58, 40], fill=(170, 120, 50))
d.rectangle([6, 26, 58, 28], fill=(130, 85, 30))
d.rectangle([6, 36, 58, 38], fill=(130, 85, 30))
d.rectangle([10, 24, 14, 40], fill=(140, 95, 35))
d.rectangle([50, 24, 54, 40], fill=(140, 95, 35))
border(d, (70, 40, 10))
save(img, "iconb_plank.jpg")

# ── BRIDGE (human, metal grey) ───────────────────────────────────────────────
img, d = new((50, 55, 65))
d.rectangle([4, 34, 60, 44], fill=(140, 150, 165))
# Bridge rails
d.rectangle([4, 22, 8, 44], fill=(160, 170, 185))
d.rectangle([56, 22, 60, 44], fill=(160, 170, 185))
# Cables
for x in range(8, 56, 8):
    d.line([(4, 22), (x, 36)], fill=(180, 190, 200), width=1)
    d.line([(60, 22), (x, 36)], fill=(180, 190, 200), width=1)
border(d, (30, 35, 45))
save(img, "iconb_bridge.jpg")

# ── BRICKH (human, red brick) ────────────────────────────────────────────────
img, d = new((140, 50, 30))
for row in range(4):
    y = 10 + row * 12
    offset = 8 if row % 2 else 0
    for col in range(5):
        x = offset + col * 12 - 4
        if 4 <= x <= 52:
            d.rectangle([x, y, x+10, y+9], fill=(200, 80, 50))
            d.rectangle([x+1, y+1, x+9, y+8], fill=(210, 100, 70))
border(d, (80, 25, 15))
save(img, "iconb_brickh.jpg")

# ── FLAGH (human flag, blue/white) ──────────────────────────────────────────
img, d = new((20, 40, 140))
d.rectangle([18, 8, 22, 56], fill=(200, 200, 210))
d.polygon([(22, 10), (52, 20), (22, 32)], fill=(255, 255, 255))
d.polygon([(22, 12), (48, 20), (22, 30)], fill=(100, 140, 255))
border(d, (10, 20, 90))
save(img, "iconb_flagh.jpg")

# ── BAMBOO (alien, yellow-green) ─────────────────────────────────────────────
img, d = new((50, 100, 20))
for bx, bh in [(18, 50), (30, 46), (42, 40)]:
    d.rectangle([bx, 58-bh, bx+6, 56], fill=(160, 200, 40))
    for seg in range(0, bh, 10):
        d.rectangle([bx, 58-bh+seg, bx+6, 58-bh+seg+1], fill=(120, 160, 20))
    # Leaf
    d.polygon([(bx+3, 58-bh), (bx+16, 58-bh-8), (bx+3, 58-bh-4)], fill=(100, 180, 20))
border(d, (30, 70, 10))
save(img, "iconb_bamboo.jpg")

# ── BRICKA (alien, dark organic) ─────────────────────────────────────────────
img, d = new((60, 30, 20))
for row in range(4):
    y = 10 + row * 12
    offset = 6 if row % 2 else 0
    for col in range(5):
        x = offset + col * 12 - 4
        if 4 <= x <= 52:
            d.rectangle([x, y, x+10, y+9], fill=(120, 70, 40))
            d.rectangle([x+1, y+1, x+9, y+8], fill=(100, 55, 30))
border(d, (40, 15, 10))
save(img, "iconb_bricka.jpg")

# ── BUSH (alien, dark green round) ──────────────────────────────────────────
img, d = new((20, 80, 20))
d.rectangle([8, 44, 56, 52], fill=(30, 100, 25))
# Bush clusters
d.ellipse([10, 20, 40, 48], fill=(40, 150, 30))
d.ellipse([24, 16, 54, 44], fill=(50, 170, 35))
d.ellipse([8, 30, 38, 52], fill=(35, 140, 25))
d.ellipse([20, 24, 46, 46], fill=(65, 190, 45))
border(d, (10, 50, 10))
save(img, "iconb_bush.jpg")

# ── FLOWER (alien, purple/pink) ──────────────────────────────────────────────
img, d = new((60, 20, 80))
# Stem
d.rectangle([30, 36, 34, 56], fill=(60, 160, 40))
# Petals
for angle_i in range(6):
    import math
    a = angle_i * math.pi / 3
    px = int(32 + 14 * math.cos(a))
    py = int(28 + 14 * math.sin(a))
    d.ellipse([px-7, py-7, px+7, py+7], fill=(200, 80, 220))
# Center
d.ellipse([25, 21, 39, 35], fill=(255, 220, 50))
border(d, (40, 10, 60))
save(img, "iconb_flower.jpg")

# ── ROCK (alien, grey) ───────────────────────────────────────────────────────
img, d = new((50, 50, 55))
d.polygon([(12, 50), (8, 30), (20, 14), (38, 10), (56, 26), (54, 50)],
          fill=(140, 140, 150))
d.polygon([(16, 46), (12, 30), (22, 18), (38, 14), (52, 28), (50, 46)],
          fill=(170, 170, 180))
d.polygon([(22, 28), (30, 18), (42, 24), (38, 34)], fill=(190, 190, 200))
border(d, (30, 30, 35))
save(img, "iconb_rock.jpg")

# ── FLAGA (alien flag, red/dark) ────────────────────────────────────────────
img, d = new((100, 15, 15))
d.rectangle([18, 8, 22, 56], fill=(160, 80, 60))
d.polygon([(22, 10), (52, 22), (22, 34)], fill=(200, 40, 20))
d.polygon([(22, 12), (48, 22), (22, 32)], fill=(255, 80, 60))
border(d, (70, 10, 10))
save(img, "iconb_flaga.jpg")

print("\nAll icons generated.")
