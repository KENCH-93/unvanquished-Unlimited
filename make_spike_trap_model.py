"""
Generates a flat disc MD3 for the spike_trap buildable.
A thin circular disc laying flat on the ground — looks like an alien rune/stain.
"""
import struct
import math
import os

OUTPUT = "unvanquished_src.dpkdir/models/buildables/spike_trap/spike_trap.md3"
SHADER = "models/buildables/spike_trap/spike_trap"

N = 32        # polygon segments (smooth circle)
R = 32.0      # radius in game units (matches creep impactMark size 64)
SCALE = 64.0  # MD3 fixed-point scale (1 unit = 1/64)
Z_TOP = 1.0   # disc height (very thin, just above ground to avoid z-fighting)


def encode_normal(nx, ny, nz):
    """Encode a unit normal into MD3 2-byte spherical form."""
    if abs(nz) > 0.999:
        return (0, 0) if nz > 0 else (0, 128)
    lat = int(math.atan2(ny, nx) * 255.0 / (2 * math.pi)) & 0xFF
    lng = int(math.acos(max(-1.0, min(1.0, nz))) * 255.0 / (2 * math.pi)) & 0xFF
    return (lat, lng)


# --- Geometry ---
# Top face: center + N edge verts, fan triangles, normal pointing up (+Z)
# Bottom face: same verts mirrored, normal pointing down (-Z), for cull none ghost
# We only need top face — cull none in shader handles both sides.

verts = [(0.0, 0.0, Z_TOP)]  # center
for i in range(N):
    a = 2 * math.pi * i / N
    verts.append((R * math.cos(a), R * math.sin(a), Z_TOP))

uvs = [(0.5, 0.5)]  # center UV
for i in range(N):
    a = 2 * math.pi * i / N
    uvs.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))

tris = []  # fan from center — reversed winding (Quake3 model space has Y inverted)
for i in range(N):
    tris.append((0, 1 + (i + 1) % N, 1 + i))

nv = len(verts)
nt = len(tris)
up = encode_normal(0, 0, 1)


# --- MD3 Surface ---
SURF_HDR = 108
offs_tris    = SURF_HDR
offs_shaders = offs_tris + nt * 12
offs_st      = offs_shaders + 68          # 1 shader * 68 bytes
offs_xyzn    = offs_st + nv * 8           # UV: 2 floats * 4 bytes
surf_end     = offs_xyzn + nv * 8         # XYZNormal: 3 shorts + 2 bytes per vert, 1 frame

def pack_surface():
    name = b'disc' + b'\x00' * 60          # 64 bytes
    hdr = (b'IDP3' + name +
           struct.pack('<iiiiiiiiii',
               0,          # flags
               1,          # numFrames
               1,          # numShaders
               nv,         # numVerts
               nt,         # numTriangles
               offs_tris,
               offs_shaders,
               offs_st,
               offs_xyzn,
               surf_end))

    tri_data = b''.join(struct.pack('<iii', a, b, c) for a, b, c in tris)

    shader_name = SHADER.encode('ascii') + b'\x00' * (64 - len(SHADER))
    shader_data = shader_name + struct.pack('<i', 0)

    st_data = b''.join(struct.pack('<ff', u, v) for u, v in uvs)

    xyzn_data = b''
    for vx, vy, vz in verts:
        xi, yi, zi = int(vx * SCALE), int(vy * SCALE), int(vz * SCALE)
        xyzn_data += struct.pack('<hhh', xi, yi, zi) + bytes(up)

    return hdr + tri_data + shader_data + st_data + xyzn_data


surf_bytes = pack_surface()

# --- MD3 Header + Frame ---
HDR_SIZE   = 108
FRAME_SIZE = 56
ofsFrames    = HDR_SIZE
ofsTags      = ofsFrames + FRAME_SIZE
ofsSurfaces  = ofsTags                    # no tags
ofsEnd       = ofsSurfaces + len(surf_bytes)

# Bounding info for the frame
all_x = [v[0] for v in verts]
all_y = [v[1] for v in verts]
all_z = [v[2] for v in verts]
min_b = (min(all_x), min(all_y), 0.0)
max_b = (max(all_x), max(all_y), Z_TOP)
local_origin = (0.0, 0.0, Z_TOP / 2)
radius = math.sqrt(R**2 + (Z_TOP / 2)**2)

frame = (struct.pack('<fff', *min_b) +
         struct.pack('<fff', *max_b) +
         struct.pack('<fff', *local_origin) +
         struct.pack('<f', radius) +
         b'frame0' + b'\x00' * 10)         # name: 16 bytes

hdr = (b'IDP3' +
       struct.pack('<i', 15) +             # version
       b'\x00' * 64 +                     # model name
       struct.pack('<iiiiiiii',
           0,          # flags
           1,          # numFrames
           0,          # numTags
           1,          # numSurfaces
           0,          # numSkins
           ofsFrames,
           ofsTags,
           ofsSurfaces) +
       struct.pack('<i', ofsEnd))

data = hdr + frame + surf_bytes

os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
with open(OUTPUT, 'wb') as f:
    f.write(data)

print(f"Created: {OUTPUT}")
print(f"  Vertices : {nv} ({N} edge + 1 center)")
print(f"  Triangles: {nt}")
print(f"  Radius   : {R} units, height: {Z_TOP} units")
print(f"  Size     : {len(data)} bytes")
