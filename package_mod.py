#!/usr/bin/env python3
"""
package_mod.py — Builds the mod-anarchy_<version>.dpk package.

Usage:
    python3 package_mod.py <version>          e.g. python3 package_mod.py 0.5

Run this AFTER compiling the NaCl nexe files:
    ninja -C build

What it does:
1. Checks the version number (never reuse a published version: players keep
   old files in their cache and a same-name/different-content pak breaks downloads)
2. Verifies the nexe files are newer than every source file in src/
3. Creates build/mod-anarchy_<version>.dpk (a ZIP) with the nexe + the mod's data

Deployment to the server is done separately (see tools/deploy-mx.sh).
"""

import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

# ─── Paths (relative to this repository) ─────────────────────────────────────
ROOT   = Path(__file__).resolve().parent
BUILD  = ROOT / "build"
DPKDIR = ROOT / "unvanquished_src.dpkdir"
SRC    = ROOT / "src"

MOD_NAME = "mod-anarchy"
# Base game package the mod is applied on top of (written to the dpk's DEPS file)
DEPS     = "unvanquished 0.56.1\n"

# ─── Nexe files to include ───────────────────────────────────────────────────
NEXE_FILES = [
    "cgame-amd64.nexe",
    "sgame-amd64.nexe",
]

# ─── New data dirs/files to include (relative to DPKDIR) ─────────────────────
# Only our additions — not the original game data already in the base game pak
NEW_DATA_DIRS = [
    "models/buildables",
    "sound/buildables",
    "textures/karith",
    "textures/tremor",
    "textures/nexus6",
    "textures/niveus",
    "textures/arachnid2",
    "models/tremulous/buildables/tesla",
    "gfx/decor",                     # bush/grass particle sprites
]

BUILDABLES = [
    "bamboo", "bricka", "brickh", "bridge", "bush", "container", "crate",
    "flaga", "flagh", "flower", "grass", "pillar", "plank", "rock", "tree",
    "spike_trap", "springboard", "springboard_alien", "tesla",
    "repeater",
]

NEW_DATA_FILES = [
    # configs
    *[f"configs/buildables/{b}.attr.cfg" for b in BUILDABLES],
    *[f"configs/buildables/{b}.model.cfg" for b in BUILDABLES],
    # drill: base buildable, description overridden (mines only, must be built in a zone)
    "configs/buildables/drill.attr.cfg",
    # help page: human build zones (reactor / repeater)
    "ui/help_gameplay.rml",
    # icons — white silhouettes in the base game style (tools/make_buildable_icons.py)
    *[f"icons/iconb_{b}.png" for b in BUILDABLES],
    # shaders
    "scripts/buildables.shader",
    "scripts/crate.shader",
    "scripts/buildzone.shader",
    "gfx/buildzone/edge.png",
    "scripts/shaderlist.txt",
    # particles — loaded automatically from scripts/*.particle
    "scripts/decor.particle",
    # UI — circlemenu layout fix (dynamic radius for many buildables)
    "ui/lua/util.lua",
    "ui/human_build.rml",
    "ui/alien_build.rml",
    # UI — build panel redesign (shared Lua module + shared stylesheet)
    "ui/lua/buildmenu.lua",
    "ui/shared/buildmenu.rcss",
]


# ─── Version ─────────────────────────────────────────────────────────────────
def parse_version(argv):
    if len(argv) != 2:
        sys.exit(f"Usage: python3 {Path(argv[0]).name} <version>   (e.g. 0.5)")
    version = argv[1]
    # The engine splits pak names on "_": the version must not contain one.
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)*", version):
        sys.exit(f"ERROR: invalid version '{version}' (expected digits and dots, e.g. 0.5)")
    return version


# ─── Verify nexe are up-to-date ──────────────────────────────────────────────
def check_nexe():
    missing = [n for n in NEXE_FILES if not (BUILD / n).exists()]
    if missing:
        sys.exit(f"ERROR: missing {', '.join(missing)} in {BUILD} — run: ninja -C build")

    # Each nexe only depends on its own module + the shared code: ninja does not
    # rebuild cgame after a server-only change, and that is correct.
    def stamp(t):
        return datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S")

    for name in NEXE_FILES:
        module = name.split("-")[0]                     # "cgame" or "sgame"
        sources = [f for d in (SRC / module, SRC / "shared") for f in d.rglob("*")
                   if f.suffix in (".cpp", ".h")]
        newest_src = max(sources, key=lambda f: f.stat().st_mtime)
        nexe_mtime = (BUILD / name).stat().st_mtime
        src_mtime  = newest_src.stat().st_mtime
        if nexe_mtime < src_mtime:
            print(f"ERROR: {name} ({stamp(nexe_mtime)}) is OLDER than "
                  f"{newest_src.relative_to(ROOT)} ({stamp(src_mtime)})")
            sys.exit("       Run: ninja -C build")
        print(f"OK — {name} ({stamp(nexe_mtime)}) is up-to-date vs src/{module} + src/shared")


# ─── Build the dpk ───────────────────────────────────────────────────────────
def build_dpk(version):
    dpk_name = f"{MOD_NAME}_{version}.dpk"
    out_dpk = BUILD / dpk_name
    if out_dpk.exists():
        sys.exit(f"ERROR: {out_dpk} already exists — a version number is never reused.\n"
                 f"       Delete it only if this version was never published.")

    print(f"\nBuilding {dpk_name}...")
    count = 0
    with zipfile.ZipFile(out_dpk, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("DEPS", DEPS)

        for name in NEXE_FILES:
            src = BUILD / name
            z.write(src, name)
            print(f"  + {name} ({src.stat().st_size // 1024} KB)")
            count += 1

        for rel in NEW_DATA_FILES:
            src = DPKDIR / rel
            if src.exists():
                z.write(src, rel)
                count += 1
            else:
                print(f"  WARNING: missing {rel}")

        for rel_dir in NEW_DATA_DIRS:
            src_dir = DPKDIR / rel_dir
            if not src_dir.exists():
                print(f"  WARNING: missing dir {rel_dir}")
                continue
            for f in sorted(src_dir.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(DPKDIR).as_posix())
                    count += 1

    size_mb = out_dpk.stat().st_size / (1024 * 1024)
    print(f"\nCreated {out_dpk} ({size_mb:.1f} MB, {count} files)")
    return out_dpk


# ─── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    version = parse_version(sys.argv)
    check_nexe()
    build_dpk(version)
    print(f"\nDone. The server loads it with: set fs_extrapaks {MOD_NAME}")
