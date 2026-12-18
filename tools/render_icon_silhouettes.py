"""
render_icon_silhouettes.py — renders the in-game models of the mod's buildables into the
masks that tools/make_buildable_icons.py turns into menu icons.

The base game icons are silhouettes of the real models; this script makes the same kind of
silhouette from our models (MD3 / IQM read directly from unvanquished_src.dpkdir), so the
icons follow the models. Run it again after changing a model, then make_buildable_icons.py.

Usage (from the repo root, Blender 4.2 or later):
    blender -b --factory-startup --python tools/render_icon_silhouettes.py [-- name ...]

Writes, for each entry of VIEWS, into tools/icon_masks/ (600x600 greyscale PNG, black background):
    <name>.png        silhouette (white = model; alpha-tested textures such as leaves are cut out)
    <name>_shade.png  only for "shade" views: brightness from the face normal (top > -Y side > rest)
    <name>_lines.png  only for "lines" views: panel lines drawn in object space
"""
import math
import os
import struct
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DPK = os.path.join(ROOT, "unvanquished_src.dpkdir")
OUT = os.path.join(ROOT, "tools", "icon_masks")
RES = 600
LIGHT = (-0.15, -0.4, 0.9)

# az / el: camera direction in degrees (az -90 looks from -Y, el 0 is a level view).
# frame: MD3 frame (default: first frame of BANIM_IDLE1 in animation.cfg).
# copies: extra instances (dx, dy, scale). shade / lines: see the module docstring.
VIEWS = {
    "crate":       dict(model="crate", az=-35, el=22, shade=True, lines=dict(axes="XYZ", n=4, w=0.035)),
    "container":   dict(model="container", az=-35, el=22, shade=True, lines=dict(axes="XY", n=10, w=0.12, gate="sides")),
    "pillar":      dict(model="pillar", az=-70, el=12, shade=True),
    "plank":       dict(model="plank", az=-40, el=30, shade=True, lines=dict(axes="X", n=5, w=0.03, gate="top")),
    "brick":       dict(model="brickh", az=-30, el=22, shade=True),
    "rock":        dict(model="rock", az=-60, el=15, shade=True),
    "bridge":      dict(model="bridge", az=-40, el=30, shade=True),
    "springboard": dict(model="springboard", az=-90, el=20, shade=True),
    "spike_trap":  dict(model="spike_trap", az=-90, el=25),
    "flag":        dict(model="flagh", az=180, el=0),
    "tesla":       dict(model="tesla", az=-90, el=0),
    "repeater":    dict(model="repeater", az=-90, el=0),
    "flameturret": dict(model="flameturret", az=90, el=0),
    "bamboo":      dict(model="bamboo", az=-90, el=0, copies=[(-9, 4, 0.8), (9, -3, 0.9)]),
    "bush":        dict(model="bush", az=-90, el=0),
    "flower":      dict(model="flower", az=-60, el=20),
    "grass":       dict(model="grass", az=-90, el=0),
    "tree":        dict(model="tree", az=0, el=0),
}


# ---- model readers -------------------------------------------------------------

def model_path(name):
    words = open(os.path.join(DPK, "configs", "buildables", name + ".model.cfg")).read().split()
    return os.path.join(DPK, words[words.index("model") + 2].replace("/", os.sep))


def idle_frame(path):
    anim = os.path.join(os.path.dirname(path), "animation.cfg")
    if os.path.exists(anim):
        for line in open(anim):
            w = line.split()
            if w and w[0].isdigit():
                return int(w[0])
    return 0


def read_md3(path, frame):
    """[(verts, tris, uvs, shader)] for one frame."""
    d = open(path, "rb").read()
    assert d[:4] == b"IDP3", path
    nframes, _ntags, nsurf = struct.unpack_from("<3i", d, 76)
    ofs_surf, = struct.unpack_from("<i", d, 100)
    frame = min(frame, nframes - 1)
    out, o = [], ofs_surf
    for _ in range(nsurf):
        (sframes, nshaders, nverts, ntris, ofs_tris, ofs_shaders, ofs_st, ofs_xyz,
         ofs_end) = struct.unpack_from("<9i", d, o + 72)
        shader = d[o + ofs_shaders:o + ofs_shaders + 64].split(b"\0")[0].decode("latin-1") if nshaders else ""
        tris = [struct.unpack_from("<3i", d, o + ofs_tris + 12 * k) for k in range(ntris)]
        uvs = [struct.unpack_from("<2f", d, o + ofs_st + 8 * k) for k in range(nverts)]
        base = o + ofs_xyz + frame * nverts * 8
        verts = [tuple(c / 64.0 for c in struct.unpack_from("<3h", d, base + 8 * k)) for k in range(nverts)]
        out.append((verts, tris, uvs, shader))
        o += ofs_end
    return out


def read_iqm(path):
    """Bind pose of an IQM (positions, texcoords, triangles) as one surface per mesh."""
    d = open(path, "rb").read()
    assert d[:16] == b"INTERQUAKEMODEL\0", path
    h = struct.unpack_from("<27I", d, 16)
    num_meshes, ofs_meshes, num_va, num_v, ofs_va, num_tris, ofs_tris = h[5], h[6], h[7], h[8], h[9], h[10], h[11]
    pos = uv = None
    for k in range(num_va):
        typ, _flags, fmt, size, ofs = struct.unpack_from("<5I", d, ofs_va + 20 * k)
        if fmt != 7:
            continue
        vals = struct.unpack_from("<%df" % (num_v * size), d, ofs)
        arr = [vals[i * size:(i + 1) * size] for i in range(num_v)]
        if typ == 0:
            pos = arr
        elif typ == 1:
            uv = arr
    tris = [struct.unpack_from("<3I", d, ofs_tris + 12 * k) for k in range(num_tris)]
    out = []
    for k in range(num_meshes):
        _n, _m, fv, cv, ft, ct = struct.unpack_from("<6I", d, ofs_meshes + 24 * k)
        out.append((pos[fv:fv + cv], [tuple(i - fv for i in t) for t in tris[ft:ft + ct]],
                    uv[fv:fv + cv] if uv else [(0, 0)] * cv, ""))
    return out


def find_texture(shader):
    base = os.path.splitext(shader)[0]
    for ext in (".tga", ".png"):        # only formats that can carry an alpha channel matter here
        p = os.path.join(DPK, base + ext)
        if os.path.isfile(p):
            return p
    return None


# ---- materials -----------------------------------------------------------------

def silhouette_material(shader):
    """White emission, cut out by the texture alpha (leaves, grass blades)."""
    m = bpy.data.materials.new("sil")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    tex_path = find_texture(shader) if shader else None
    img = bpy.data.images.load(tex_path, check_existing=True) if tex_path else None
    if img is not None and img.depth in (32, 64, 128):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.5
        nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
        nt.links.new(gt.outputs[0], mix.inputs[0])
    else:
        mix.inputs[0].default_value = 1.0
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "DITHERED"
    return m


def math_node(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for k, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            nt.links.new(v, n.inputs[k])
    return n.outputs[0]


def emission_material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(build(nt), em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def shade_material(light):
    ln = math.sqrt(sum(v * v for v in light))

    def build(nt):
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = [v / ln for v in light]
        nt.links.new(geo.outputs["Normal"], dot.inputs[0])
        v = math_node(nt, "MULTIPLY_ADD", dot.outputs["Value"], 0.5)      # (n.l) * 0.5 + 0.5
        v.node.inputs[2].default_value = 0.5
        return v

    return emission_material("shade", build)


def lines_material(cfg):
    def build(nt):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        acc = None
        for ax in cfg["axes"]:
            v = math_node(nt, "MULTIPLY_ADD", sep.outputs["XYZ".index(ax)], cfg["n"])
            v.node.inputs[2].default_value = 0.5
            v = math_node(nt, "FRACT", v)
            v = math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", v, 0.5))
            v = math_node(nt, "GREATER_THAN", v, 0.5 - cfg["w"])
            acc = v if acc is None else math_node(nt, "MAXIMUM", acc, v)
        if cfg.get("gate"):             # "sides": horizontal normals only, "top": up-facing only
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            sp = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(geo.outputs["Normal"], sp.inputs[0])
            g = math_node(nt, "LESS_THAN" if cfg["gate"] == "sides" else "GREATER_THAN",
                          math_node(nt, "ABSOLUTE", sp.outputs["Z"]), 0.5)
            acc = math_node(nt, "MULTIPLY", acc, g)
        return acc

    return emission_material("lines", build)


# ---- scene ---------------------------------------------------------------------

def setup_scene():
    sc = bpy.context.scene
    for ob in list(sc.objects):
        bpy.data.objects.remove(ob)
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    sc.render.film_transparent = True
    sc.render.dither_intensity = 0      # no noise in the 8-bit output (keeps the masks small)
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "BW"
    sc.render.image_settings.compression = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    cam_d = bpy.data.cameras.new("cam")
    cam_d.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def build_objects(view, col):
    path = model_path(view["model"])
    if path.endswith(".iqm"):
        surfaces = read_iqm(path)
    else:
        surfaces = read_md3(path, view.get("frame", idle_frame(path)))
    objs = []
    for k, (verts, tris, uvs, shader) in enumerate(surfaces):
        me = bpy.data.meshes.new("%s_%d" % (view["model"], k))
        me.from_pydata(verts, [], tris)
        uv = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:
                s, t = uvs[me.loops[li].vertex_index][:2]
                uv.data[li].uv = (s, 1.0 - t)
        me.materials.append(silhouette_material(shader))
        ob = bpy.data.objects.new(me.name, me)
        col.objects.link(ob)
        objs.append(ob)
    originals = list(objs)
    for dx, dy, s in view.get("copies", []):
        for o in originals:
            c = o.copy()
            c.location = (dx, dy, 0)
            c.scale = (s, s, s)
            col.objects.link(c)
            objs.append(c)
    return objs


def render(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = argv or list(VIEWS)
    os.makedirs(OUT, exist_ok=True)
    sc, cam = setup_scene()
    vl = bpy.context.view_layer
    for name in names:
        view = VIEWS[name]
        col = bpy.data.collections.new(name)
        sc.collection.children.link(col)
        objs = build_objects(view, col)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
        c, size = (lo + hi) / 2, (hi - lo).length * 1.05
        cam.data.ortho_scale = size
        cam.data.clip_end = size * 10
        az, el = math.radians(view["az"]), math.radians(view["el"])
        cam.location = c + Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * size * 3
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        render(sc, os.path.join(OUT, name + ".png"))
        if view.get("shade"):
            vl.material_override = shade_material(view.get("light", LIGHT))
            render(sc, os.path.join(OUT, name + "_shade.png"))
        if view.get("lines"):
            vl.material_override = lines_material(view["lines"])
            render(sc, os.path.join(OUT, name + "_lines.png"))
        vl.material_override = None
        for o in objs:
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(col)
        print("icon mask:", name)


main()
