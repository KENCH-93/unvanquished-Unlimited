"""
make_buildable_icons.py — buildable menu icons for the mod's custom buildables,
drawn in the style of the base game icons (icons/iconb_*.png):
white flat silhouette on a transparent background, 150x150, grey+alpha PNG,
details as transparent cut-outs or grey bands.

Usage (from the repo root):
    python tools/make_buildable_icons.py [output_dir]

Default output: unvanquished_src.dpkdir/icons
Requires Pillow. Drawn at 4x then downscaled (anti-aliasing).
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 150          # final size, same as base icons
SS = 4              # supersampling factor
OPACITY = 245       # base icons use ~96% opacity

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "unvanquished_src.dpkdir" / "icons"


class Icon:
    """Two channels: luminance (white by default) and alpha (empty by default)."""

    def __init__(self):
        n = SIZE * SS
        self.lum = Image.new("L", (n, n), 255)
        self.alpha = Image.new("L", (n, n), 0)
        self.dl = ImageDraw.Draw(self.lum)
        self.da = ImageDraw.Draw(self.alpha)

    @staticmethod
    def _p(pts):
        return [(x * SS, y * SS) for x, y in pts]

    @staticmethod
    def _b(box):
        return [v * SS for v in box]

    # ---- solid shapes (white by default, or grey with lum < 255) ----
    def poly(self, pts, lum=255):
        self.da.polygon(self._p(pts), fill=255)
        self.dl.polygon(self._p(pts), fill=lum)

    def rect(self, box, lum=255, r=0):
        if r:
            self.da.rounded_rectangle(self._b(box), radius=r * SS, fill=255)
            self.dl.rounded_rectangle(self._b(box), radius=r * SS, fill=lum)
        else:
            self.da.rectangle(self._b(box), fill=255)
            self.dl.rectangle(self._b(box), fill=lum)

    def ellipse(self, box, lum=255):
        self.da.ellipse(self._b(box), fill=255)
        self.dl.ellipse(self._b(box), fill=lum)

    def line(self, pts, w, lum=255):
        self.da.line(self._p(pts), fill=255, width=int(w * SS), joint="curve")
        self.dl.line(self._p(pts), fill=lum, width=int(w * SS), joint="curve")
        # round caps
        for x, y in pts:
            self.da.ellipse(self._b([x - w / 2, y - w / 2, x + w / 2, y + w / 2]), fill=255)
            self.dl.ellipse(self._b([x - w / 2, y - w / 2, x + w / 2, y + w / 2]), fill=lum)

    # ---- grey details drawn only where something already exists ----
    def shade_rect(self, box, lum):
        self.dl.rectangle(self._b(box), fill=lum)

    def shade_poly(self, pts, lum):
        self.dl.polygon(self._p(pts), fill=lum)

    # ---- transparent cut-outs ----
    def cut_poly(self, pts):
        self.da.polygon(self._p(pts), fill=0)

    def cut_rect(self, box, r=0):
        if r:
            self.da.rounded_rectangle(self._b(box), radius=r * SS, fill=0)
        else:
            self.da.rectangle(self._b(box), fill=0)

    def cut_ellipse(self, box):
        self.da.ellipse(self._b(box), fill=0)

    def cut_line(self, pts, w):
        self.da.line(self._p(pts), fill=0, width=int(w * SS), joint="curve")

    def save(self, name):
        # Downscale first, then apply the opacity: Lanczos ringing can overshoot to 255,
        # and the base icons never have fully opaque pixels.
        img = Image.merge("LA", (self.lum, self.alpha)).resize((SIZE, SIZE), Image.LANCZOS)
        lum, alpha = img.split()
        img = Image.merge("LA", (lum, alpha.point(lambda v: v * OPACITY // 255)))
        OUT.mkdir(parents=True, exist_ok=True)
        img.save(OUT / f"iconb_{name}.png", optimize=True)
        print(f"  iconb_{name}.png")


def arc_pts(cx, cy, rx, ry, a0, a1, n=24):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# ============================================================================
# Humans — geometric, man-made
# ============================================================================

def crate():
    i = Icon()
    # front face + top face (3/4 view)
    i.poly([(30, 50), (105, 50), (105, 132), (30, 132)])
    i.poly([(30, 50), (52, 30), (127, 30), (105, 50)], lum=225)
    i.poly([(105, 50), (127, 30), (127, 112), (105, 132)], lum=195)
    # inner panel: three planks and a diagonal brace, inside a solid frame
    i.cut_rect([40, 60, 95, 122])
    for y0, y1 in ((60, 79), (82, 100), (103, 122)):
        i.rect([40, y0, 95, y1], lum=232)
    i.cut_poly([(40, 60), (54, 60), (95, 108), (95, 122), (81, 122), (40, 74)])
    i.poly([(44, 60), (50, 60), (95, 113), (95, 119), (91, 122), (85, 122), (40, 69), (40, 64)])
    i.cut_line([(30, 50), (105, 50)], 2)
    i.cut_line([(105, 50), (105, 132)], 2)
    i.save("crate")


def container():
    i = Icon()
    i.rect([10, 42, 140, 124], r=2)
    # corrugation
    for x in range(26, 130, 11):
        i.cut_rect([x, 54, x + 4, 112])
    # corner posts and rails
    i.cut_rect([10, 49, 140, 51])
    i.cut_rect([10, 115, 140, 117])
    # doors + handles on the right end
    i.cut_rect([18, 54, 21, 112])
    i.rect([121, 54, 140, 112], lum=220)
    i.cut_rect([129.5, 54, 131.5, 112])
    for x in (124, 135):
        i.cut_rect([x, 70, x + 2, 96])
    i.save("container")


def pillar():
    i = Icon()
    # base and capital (two steps each)
    i.rect([35, 122, 115, 134])
    i.rect([43, 112, 107, 122])
    i.rect([35, 16, 115, 28])
    i.rect([43, 28, 107, 38])
    # shaft with fluting
    i.rect([50, 38, 100, 112])
    for x in (59, 70, 81, 92):
        i.cut_rect([x - 1.5, 44, x + 1.5, 106], r=1.5)
    i.cut_line([(35, 122), (115, 122)], 2)
    i.cut_line([(35, 28), (115, 28)], 2)
    i.save("pillar")


def plank():
    i = Icon()
    # two planks stacked with a slight perspective
    for y0, lum in ((62, 255), (90, 235)):
        i.poly([(12, y0 + 6), (126, y0), (138, y0 + 8), (24, y0 + 14)], lum=210)
        i.poly([(12, y0 + 6), (24, y0 + 14), (24, y0 + 30), (12, y0 + 22)], lum=180)
        i.poly([(24, y0 + 14), (138, y0 + 8), (138, y0 + 24), (24, y0 + 30)], lum=lum)
        # grain
        i.cut_line([(40, y0 + 20), (75, y0 + 18), (120, y0 + 16)], 1.6)
        # nails
        for x, yy in ((34, y0 + 22), (128, y0 + 16)):
            i.cut_ellipse([x - 2.5, yy - 2.5, x + 2.5, yy + 2.5])
    i.save("plank")


def brickh():
    i = Icon()
    # wall of regular bricks, slightly ragged top
    rows = 6
    bw, bh, gap = 26, 15, 3
    top = 132 - rows * (bh + gap)
    for r in range(rows):
        y = top + r * (bh + gap)
        offset = 0 if r % 2 == 0 else -bw / 2
        x = 14 + offset
        col = 0
        while x < 136:
            x0, x1 = max(x, 14), min(x + bw, 136)
            if r == 0 and col in (3, 4):
                pass  # missing bricks on the top row
            elif x1 - x0 > 4:
                i.rect([x0, y, x1, y + bh], lum=255 if (r + col) % 3 else 228, r=1)
            x += bw + gap
            col += 1
    i.save("brickh")


def flagh():
    i = Icon()
    # pole with base
    i.rect([36, 16, 43, 128], r=2)
    i.ellipse([32, 10, 47, 25])
    i.rect([24, 126, 56, 136], r=2)
    # straight-edged flag with a slight wave
    top = [(43, 26), (70, 20), (98, 28), (126, 22)]
    bot = [(126, 76), (98, 82), (70, 74), (43, 80)]
    i.poly(top + bot)
    # emblem: chevron
    i.cut_poly([(66, 62), (84, 38), (102, 62), (95, 62), (84, 48), (73, 62)])
    i.save("flagh")


def tesla():
    i = Icon()
    # base
    i.poly([(42, 134), (108, 134), (98, 116), (52, 116)])
    i.rect([62, 64, 88, 118])
    # coil rings
    for y in (72, 84, 96, 108):
        i.rect([54, y - 3, 96, y + 3], r=3, lum=220)
    # sphere
    i.ellipse([52, 18, 98, 64])
    i.cut_ellipse([60, 26, 74, 40])
    i.ellipse([63, 28, 72, 37], lum=200)
    # arcs
    i.line([(52, 36), (40, 30), (32, 40), (18, 34)], 3)
    i.line([(98, 36), (110, 28), (118, 40), (132, 32)], 3)
    i.line([(60, 58), (50, 70), (36, 66)], 3)
    i.line([(90, 58), (100, 72), (114, 68)], 3)
    i.save("tesla")


def springboard():
    i = Icon()
    # pad
    i.poly([(14, 98), (136, 98), (126, 112), (24, 112)])
    i.rect([20, 112, 130, 120], lum=210)
    # springs
    for x in (36, 114):
        i.line([(x - 8, 120), (x + 8, 124), (x - 8, 128), (x + 8, 132)], 3.5)
    i.rect([16, 132, 134, 138], r=2)
    # big up arrow
    i.poly([(75, 14), (112, 54), (91, 54), (91, 90), (59, 90), (59, 54), (38, 54)])
    i.cut_poly([(75, 30), (96, 48), (54, 48)])
    i.save("springboard")


# ============================================================================
# Aliens — organic shapes
# ============================================================================

def bamboo():
    i = Icon()
    stalks = [(48, 22, 8), (75, 12, 9), (102, 30, 8)]
    for x, top, w in stalks:
        i.rect([x - w, top, x + w, 136], r=4)
        for y in range(top + 20, 132, 22):
            i.cut_rect([x - w, y, x + w, y + 2.5])
            i.rect([x - w - 1.5, y + 2.5, x + w + 1.5, y + 5], r=1.5)
    # leaves
    leaves = [((56, 44), (84, 30), (64, 50)), ((83, 70), (114, 58), (90, 78)),
              ((40, 64), (12, 50), (36, 72)), ((94, 46), (124, 22), (100, 54)),
              ((67, 96), (36, 88), (66, 104))]
    for a, b, c in leaves:
        i.poly([a, b, c])
    i.save("bamboo")


def bricka():
    i = Icon()
    # organic wall: rounded irregular cells stacked
    cells = [
        (14, 102, 52, 134), (54, 104, 96, 134), (98, 100, 136, 134),
        (20, 70, 64, 100), (66, 72, 104, 102), (106, 68, 132, 98),
        (28, 40, 70, 68), (72, 42, 112, 70),
        (46, 16, 92, 40),
    ]
    for k, (x0, y0, x1, y1) in enumerate(cells):
        i.rect([x0, y0, x1, y1], r=9, lum=255 if k % 2 else 228)
        # resin veins
        i.cut_line([(x0 + 6, y1 - 7), ((x0 + x1) / 2, y0 + 8 + k % 3 * 2), (x1 - 8, y0 + 6)], 1.6)
    # slime drips binding the rows
    for x, y in ((53, 100), (97, 100), (65, 68), (105, 68), (71, 40)):
        i.ellipse([x - 4, y - 5, x + 4, y + 6])
    i.save("bricka")


def bush():
    i = Icon()
    blobs = [(40, 96, 26), (74, 90, 32), (108, 98, 24), (58, 62, 24), (92, 60, 22), (75, 40, 18), (26, 116, 16), (122, 118, 14)]
    for cx, cy, r in blobs:
        i.ellipse([cx - r, cy - r, cx + r, cy + r])
    i.rect([20, 112, 130, 132], r=8)
    # inner shading between the leaf clumps
    # clump outlines on the upper side only (reads as foliage, not as a face)
    for cx, cy, r in [(40, 96, 26), (108, 98, 24), (58, 62, 24), (92, 60, 22)]:
        i.cut_line(arc_pts(cx, cy, r - 4, r - 4, 200, 290, 10), 2.2)
    for x, y in ((52, 84), (86, 80), (70, 56), (100, 104), (38, 108)):
        i.cut_poly([(x, y), (x + 7, y - 4), (x + 4, y + 3)])
    i.save("bush")


def flower():
    i = Icon()
    # stem and leaves
    i.line([(75, 70), (72, 100), (76, 136)], 6)
    i.poly([(74, 112), (40, 96), (30, 104), (60, 116)])
    i.poly([(76, 100), (110, 82), (120, 90), (90, 106)])
    i.cut_line([(72, 112), (44, 101)], 1.6)
    i.cut_line([(78, 100), (110, 87)], 1.6)
    # petals
    cx, cy = 75, 48
    for k in range(6):
        a = math.radians(k * 60 - 90)
        px, py = cx + 22 * math.cos(a), cy + 22 * math.sin(a)
        i.ellipse([px - 15, py - 15, px + 15, py + 15])
    # heart: ring cut-out + grey core
    i.cut_ellipse([cx - 15, cy - 15, cx + 15, cy + 15])
    i.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], lum=205)
    for k in range(6):
        a = math.radians(k * 60 - 60)
        i.cut_line([(cx + 16 * math.cos(a), cy + 16 * math.sin(a)), (cx + 36 * math.cos(a), cy + 36 * math.sin(a))], 2)
    i.save("flower")


def grass():
    i = Icon()
    # fan of separate curved blades (base x, tip x, tip y, half width), each one outlined
    # by a thin cut so neighbours stay readable
    blades = [(52, 14, 58, 5), (60, 34, 30, 5.5), (68, 58, 14, 6), (76, 84, 22, 6),
              (84, 110, 36, 5.5), (92, 134, 62, 5), (64, 30, 84, 4.5), (88, 122, 88, 4.5)]
    base_y = 128
    for bx, tx, ty, w in blades:
        mx, my = (bx * 0.65 + tx * 0.35), (base_y * 0.5 + ty * 0.5)
        pts = [(bx - w, base_y), (mx - w * 0.7, my), (tx, ty), (mx + w * 0.7, my), (bx + w, base_y)]
        i.cut_line(pts[:3], 2.4)
        i.poly(pts)
    i.rect([40, 124, 110, 136], r=6)
    i.cut_line([(44, 124), (106, 124)], 2)
    i.save("grass")


def rock():
    i = Icon()
    outline = [(14, 132), (10, 104), (26, 72), (50, 50), (82, 42), (108, 56), (130, 82), (140, 112), (134, 132)]
    i.poly(outline)
    # facets
    i.shade_poly([(26, 72), (50, 50), (82, 42), (70, 70), (40, 86)], 235)
    i.shade_poly([(82, 42), (108, 56), (130, 82), (98, 88), (70, 70)], 205)
    i.shade_poly([(98, 88), (130, 82), (140, 112), (134, 132), (96, 132)], 180)
    for pts in ([(26, 72), (40, 86), (70, 70), (82, 42)], [(70, 70), (98, 88), (130, 82)],
                [(40, 86), (52, 132)], [(98, 88), (96, 132)]):
        i.cut_line(pts, 2)
    # small pebble
    i.poly([(112, 132), (118, 120), (130, 118), (136, 132)])
    i.cut_line([(110, 132), (116, 119)], 2)
    i.save("rock")


def tree():
    i = Icon()
    # alien tree: twisted trunk with roots and a rounded crown made of lobes
    i.poly([(64, 136), (68, 98), (62, 74), (72, 70), (82, 96), (86, 136)])
    i.poly([(64, 130), (40, 138), (54, 128)])
    i.poly([(86, 130), (112, 138), (96, 126)])
    lobes = [(75, 44, 30), (46, 58, 22), (104, 58, 22), (58, 30, 18), (94, 28, 19), (75, 18, 14), (34, 78, 14), (116, 80, 14)]
    for cx, cy, r in lobes:
        i.ellipse([cx - r, cy - r, cx + r, cy + r])
    # branches visible through gaps
    i.cut_line([(75, 82), (75, 56), (60, 40)], 2.5)
    i.cut_line([(75, 64), (96, 46)], 2.5)
    i.cut_line([(68, 76), (44, 64)], 2.5)
    i.cut_line([(84, 76), (106, 66)], 2.5)
    i.save("tree")


def flaga():
    i = Icon()
    # curved bony pole
    i.line([(40, 136), (44, 96), (38, 56), (44, 22)], 7)
    i.poly([(36, 24), (44, 6), (52, 24)])
    for y in (50, 80, 108):
        i.cut_line([(35, y), (48, y + 4)], 2)
    i.rect([26, 128, 58, 138], r=4)
    # tattered membrane flag
    i.poly([(44, 26), (78, 32), (110, 24), (132, 34), (122, 46), (130, 58), (114, 62), (122, 76), (96, 72), (74, 82), (42, 76)])
    i.cut_poly([(102, 62), (114, 62), (104, 70)])
    i.cut_ellipse([82, 44, 92, 54])
    i.cut_line([(56, 40), (74, 52), (64, 66)], 2)
    i.save("flaga")


def bridge():
    i = Icon()
    # alien arch bridge: bony deck on two arches with ribs
    i.poly([(6, 58), (144, 58), (144, 72), (6, 72)])
    for x in range(14, 140, 16):
        i.rect([x, 44, x + 6, 58], r=3)
    i.line([(10, 46), (140, 46)], 4)
    # arches (thick crescent under the deck)
    outer = arc_pts(75, 72, 66, 58, 0, 180, 30)
    inner = arc_pts(75, 72, 50, 40, 180, 0, 30)
    i.poly(outer + inner)
    i.cut_poly([(5, 72), (145, 72), (145, 73), (5, 73)])
    for x in (40, 58, 75, 92, 110):
        i.line([(x, 72), (x, 72 + 40 * math.sqrt(max(0.0, 1 - ((x - 75) / 52) ** 2)))], 4)
    i.rect([6, 120, 34, 136], r=3)
    i.rect([116, 120, 144, 136], r=3)
    i.save("bridge")


def springboard_alien():
    i = Icon()
    # organic bulb pad
    i.ellipse([12, 92, 138, 136])
    i.cut_ellipse([30, 102, 120, 126])
    i.ellipse([36, 104, 114, 124], lum=215)
    for x in (24, 126):
        i.poly([(x - 6, 128), (x + 6, 128), (x, 140)])
    # up arrow made of a tapering spike
    i.poly([(75, 12), (110, 52), (90, 50), (86, 96), (64, 96), (60, 50), (40, 52)])
    i.cut_line([(75, 30), (75, 86)], 3)
    i.save("springboard_alien")


def spike_trap():
    i = Icon()
    # organic base plate
    i.poly([(8, 134), (14, 118), (40, 112), (110, 112), (136, 118), (142, 134)])
    # spikes
    for x, h, w in ((30, 58, 13), (52, 86, 15), (75, 112, 17), (98, 86, 15), (120, 58, 13)):
        i.poly([(x - w, 116), (x + w, 116), (x + 2, 116 - h), (x, 116 - h - 6)])
        i.cut_line([(x - w * 0.3, 112), (x + 1, 116 - h * 0.65)], 1.8)
    i.cut_line([(14, 122), (136, 122)], 2)
    i.save("spike_trap")


def repeater():
    i = Icon()
    # octagonal base with buttresses
    i.poly([(26, 134), (124, 134), (134, 124), (134, 112), (16, 112), (16, 124)])
    i.poly([(30, 112), (42, 94), (54, 112)])
    i.poly([(96, 112), (108, 94), (120, 112)])
    # column + collar
    i.rect([64, 62, 86, 114])
    i.rect([58, 100, 92, 108], lum=220, r=2)
    # flared head
    i.poly([(54, 42), (96, 42), (86, 64), (64, 64)])
    i.rect([50, 34, 100, 44], r=3, lum=225)
    i.cut_line([(60, 54), (90, 54)], 2)
    # mast + tip
    i.rect([72, 14, 78, 36])
    i.ellipse([69, 8, 81, 20])
    # signal arcs
    for r in (22, 36):
        i.line(arc_pts(75, 34, r, r * 0.9, 195, 245, 12), 3)
        i.line(arc_pts(75, 34, r, r * 0.9, 295, 345, 12), 3)
    i.save("repeater")


ICONS = [crate, container, pillar, plank, brickh, flagh, tesla, springboard,
         bamboo, bricka, bush, flower, grass, rock, tree, flaga, bridge,
         springboard_alien, spike_trap, repeater]

if __name__ == "__main__":
    print(f"Writing icons to {OUT}")
    for fn in ICONS:
        fn()
    print(f"{len(ICONS)} icons written.")
