"""
make_buildable_icons.py — buildable menu icons for the mod's custom buildables, in the style
of the base game icons (icons/iconb_*.png).

The base icons are silhouettes of the real models: plain white, only real gaps cut out, a few
white-but-translucent bands for volumes (telenode, medistat), a symbol on top when the shape
alone does not say it (the medistat cross) and, on alien structures, three pairs of dots
(the granger's mouth). This script builds ours the same way from the masks rendered by
tools/render_icon_silhouettes.py (Blender) out of our own models:
  * silhouette icons: the model's outline, nothing else;
  * faceted icons (simple box-like models): faces quantised to three white opacities
    (FACE_LEVELS) from the normal-based shading, a thin cut where two faces meet, plus the
    panel lines drawn on the model in 3D (crate grid, container ribs, plank boards);
  * overlays: arrow above the springboards (both share one model), spikes on the spike trap
    (its model is a flat disc), bamboo nodes, granger dots on alien structures.

Output: 150x150 grey+alpha PNG, white (L 250), max alpha 245, ground line at y 138.

Usage (from the repo root, Pillow only):
    python tools/make_buildable_icons.py [output_dir]
    python tools/make_buildable_icons.py --preview sheet.png   # contact sheet, nothing written to icons/

Default output: unvanquished_src.dpkdir/icons. After changing a model, first run
    blender -b --factory-startup --python tools/render_icon_silhouettes.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE = 150          # final size, same as base icons
SS = 4              # masks are drawn at 4x (600 px) then downscaled
OPACITY = 245       # base icons never reach full opacity
WHITE = 250         # base icons' luminance
GROUND = 138        # bottom of the icons, as in the base set
FACE_LEVELS = (255, 185, 120)   # opacity of the lit / side / dark faces

ROOT = Path(__file__).resolve().parent.parent
MASKS = ROOT / "tools" / "icon_masks"
ICON_DIR = ROOT / "unvanquished_src.dpkdir" / "icons"


# ---- mask processing -----------------------------------------------------------

def silhouette(name):
    """Binary silhouette (600 px, L)."""
    return Image.open(MASKS / f"{name}.png").convert("L").point(lambda v: 255 if v > 127 else 0)


def _kmeans1d(hist, k=3, iterations=20):
    total = sum(hist)
    vals = [v for v in range(256) if hist[v] > total * 0.005]   # ignore anti-aliased edge pixels
    lo, hi = vals[0], vals[-1]
    c = [lo + (hi - lo) * (i + 0.5) / k for i in range(k)]
    for _ in range(iterations):
        acc = [[0, 0] for _ in c]
        for v in vals:
            j = min(range(k), key=lambda j: abs(v - c[j]))
            acc[j][0] += v * hist[v]
            acc[j][1] += hist[v]
        c = [a[0] / a[1] if a[1] else c[j] for j, a in enumerate(acc)]
    return sorted(c, reverse=True)


def faceted(name):
    """Silhouette whose faces take FACE_LEVELS, separated by thin cuts, plus the panel lines."""
    m = silhouette(name)
    lum = Image.open(MASKS / f"{name}_shade.png").convert("L").filter(ImageFilter.MedianFilter(5))
    c = _kmeans1d(lum.histogram(mask=m))
    lut = [FACE_LEVELS[min(range(3), key=lambda j: abs(v - c[j]))] for v in range(256)]
    q = ImageChops.multiply(lum.point(lut), m).filter(ImageFilter.ModeFilter(7))
    inner = m.filter(ImageFilter.MinFilter(9))          # never cut the outer silhouette
    edge = q.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 30 else 0).filter(ImageFilter.MaxFilter(5))
    out = ImageChops.subtract(q, ImageChops.multiply(edge, inner))
    lines = MASKS / f"{name}_lines.png"
    if lines.exists():
        ln = Image.open(lines).convert("L").point(lambda v: 255 if v > 127 else 0)
        out = ImageChops.subtract(out, ImageChops.multiply(ln, inner))
    return out


def fit(alpha, maxw=124, maxh=128):
    """Crop to the shape, scale it into maxw x maxh (icon pixels), centre it on the ground line."""
    bbox = alpha.getbbox()
    if bbox is None:
        raise SystemExit("empty icon mask: rerun tools/render_icon_silhouettes.py")
    alpha = alpha.crop(bbox)
    w, h = alpha.size
    s = min(maxw / w, maxh / h) * SS
    alpha = alpha.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    big = Image.new("L", (SIZE * SS, SIZE * SS), 0)
    big.paste(alpha, ((SIZE * SS - alpha.size[0]) // 2, GROUND * SS - alpha.size[1]))
    return big


# ---- overlays (coordinates in icon pixels) -------------------------------------

def _p(pts):
    return [(x * SS, y * SS) for x, y in pts]


def granger_dots(big, cx, cy):
    """Three pairs of dots, as on the base alien icons (acid tube, booster, overmind...)."""
    d = ImageDraw.Draw(big)
    for dy in (0, 5.2, 10.4):
        for dx in (-4.4, 4.4):
            x, y = (cx + dx) * SS, (cy + dy) * SS
            d.ellipse([x - 1.5 * SS, y - 1.5 * SS, x + 1.5 * SS, y + 1.5 * SS], fill=0)


def arrow(big, top, bottom, organic=False):
    if organic:
        pts = [(75, top), (96, top + 22), (112, top + 40), (89, top + 36), (86, bottom),
               (64, bottom), (61, top + 36), (38, top + 40), (54, top + 22)]
    else:
        pts = [(75, top), (112, top + 38), (91, top + 38), (91, bottom), (59, bottom),
               (59, top + 38), (38, top + 38)]
    ImageDraw.Draw(big).polygon(_p(pts), fill=255)


def spikes(big, base_y):
    d = ImageDraw.Draw(big)
    for x, h, hw in ((32, 52, 10), (118, 52, 10), (54, 80, 12), (96, 80, 12), (75, 108, 14)):
        d.polygon(_p([(x - hw, base_y), (x + hw, base_y), (x + 3, base_y - h * 0.5), (x + 1, base_y - h)]), fill=255)


def horizontal_cuts(big, ys, thickness=2.2):
    d = ImageDraw.Draw(big)
    for y in ys:
        d.rectangle([0, y * SS, SIZE * SS, (y + thickness) * SS], fill=0)


def finish(big):
    alpha = big.resize((SIZE, SIZE), Image.LANCZOS).point(lambda v: v * OPACITY // 255)
    return Image.merge("LA", (Image.new("L", (SIZE, SIZE), WHITE), alpha))


# ============================================================================
# One function per buildable (the name is the buildable's cmdName)
# ============================================================================

# Humans

def crate():
    return finish(fit(faceted("crate"), 112, 118))


def container():
    return finish(fit(faceted("container"), 112, 118))


def pillar():
    return finish(fit(faceted("pillar")))


def plank():
    return finish(fit(faceted("plank")))


def brickh():
    return finish(fit(faceted("brick"), 118))


def flagh():
    return finish(fit(silhouette("flag")))


def tesla():
    return finish(fit(silhouette("tesla")))


def springboard():
    big = fit(faceted("springboard"), 130, 40)
    arrow(big, 10, 84)
    return finish(big)


def repeater():
    return finish(fit(silhouette("repeater")))


def flameturret():
    return finish(fit(silhouette("flameturret")))


# Aliens

def bamboo():
    big = fit(silhouette("bamboo"))
    horizontal_cuts(big, range(30, 136, 22))
    return finish(big)


def bricka():
    big = fit(faceted("brick"), 118)
    granger_dots(big, 98, 92)
    return finish(big)


def bush():
    return finish(fit(silhouette("bush")))


def flower():
    return finish(fit(silhouette("flower")))


def grass():
    return finish(fit(silhouette("grass")))


def rock():
    return finish(fit(faceted("rock")))


def tree():
    return finish(fit(silhouette("tree")))


def flaga():
    big = fit(silhouette("flag"))
    granger_dots(big, 82, 34)
    return finish(big)


def bridge():
    big = fit(faceted("bridge"))
    granger_dots(big, 75, 92)
    return finish(big)


def springboard_alien():
    big = fit(faceted("springboard"), 130, 40)
    arrow(big, 8, 84, organic=True)
    granger_dots(big, 75, 40)
    return finish(big)


def spike_trap():
    big = fit(silhouette("spike_trap").point(lambda v: v * 128 // 255), 130, 40)
    spikes(big, 122)
    return finish(big)


ICONS = [crate, container, pillar, plank, brickh, flagh, tesla, springboard, repeater, flameturret,
         bamboo, bricka, bush, flower, grass, rock, tree, flaga, bridge, springboard_alien, spike_trap]


def contact_sheet(path, icons):
    """All icons at full size and at menu size (56 px), next to a few base icons."""
    base = [p for p in (ICON_DIR / f"iconb_{n}.png" for n in
                        ("mgturret", "reactor", "telenode", "medistat", "acid_tube", "booster", "eggpod")) if p.exists()]
    items = [(fn.__name__, img) for fn, img in icons] + [(p.stem[6:] + " (base)", Image.open(p)) for p in base]
    cols, cw, ch = 7, 210, 190
    sheet = Image.new("RGB", (cols * cw, ((len(items) + cols - 1) // cols) * ch), (24, 27, 32))
    d = ImageDraw.Draw(sheet)
    for k, (name, img) in enumerate(items):
        x, y = (k % cols) * cw, (k // cols) * ch
        rgba = img.convert("RGBA")
        sheet.paste(rgba, (x + 4, y + 4), rgba)
        small = rgba.resize((56, 56), Image.LANCZOS)
        sheet.paste(small, (x + 152, y + 98), small)
        d.text((x + 6, y + 168), name, fill=(150, 160, 175) if "(base)" in name else (230, 230, 230))
    sheet.save(path)
    print(f"Contact sheet: {path}")


if __name__ == "__main__":
    args = sys.argv[1:]
    preview = None
    if args[:1] == ["--preview"]:
        preview, args = Path(args[1]), args[2:]
    out = Path(args[0]) if args else ICON_DIR
    images = [(fn, fn()) for fn in ICONS]
    if preview:
        contact_sheet(preview, images)
    else:
        out.mkdir(parents=True, exist_ok=True)
        print(f"Writing icons to {out}")
        for fn, img in images:
            img.save(out / f"iconb_{fn.__name__}.png", optimize=True)
            print(f"  iconb_{fn.__name__}.png")
        print(f"{len(images)} icons written.")
