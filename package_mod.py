"""
package_mod.py — Packages mod-anarchy_0.3.dpk for deployment.

Usage:
    python package_mod.py

Run this AFTER compiling NaCl nexe files:
    cd build && make -j1

What it does:
1. Verifies nexe files are up-to-date (newer than source files)
2. Creates mod-anarchy_0.3.dpk (ZIP) with nexe + all new data
3. Copies to server homepath and HTTP download server
"""

import zipfile, os, shutil, sys
from pathlib import Path
from datetime import datetime

# ─── Paths ───────────────────────────────────────────────────────────────────
ROOT       = Path("C:/dev/Unvanquished")
BUILD      = ROOT / "build"
DPKDIR     = ROOT / "unvanquished_src.dpkdir"
DPK_NAME   = "mod-anarchy_0.3.dpk"
OUT_DPK    = BUILD / DPK_NAME

SERVER_PKG = BUILD / "home/pkg"
HTTP_SERVER = Path("C:/Users/Loann/Desktop/mon_mod/modpack")

# ─── Nexe files to include ───────────────────────────────────────────────────
NEXE_FILES = [
    "cgame-amd64.nexe",
    "sgame-amd64.nexe",
]

# ─── New data dirs/files to include (relative to DPKDIR) ─────────────────────
# Only our additions — not the original game data already in unvanquished_0.55.5.dpk
NEW_DATA_DIRS = [
    "models/buildables",
    "sound/buildables",
    "textures/karith",
    "textures/tremor",
    "textures/nexus6",
    "textures/niveus",
    "textures/arachnid2",
    "models/tremulous/buildables/tesla",
]

NEW_DATA_FILES = [
    # configs
    *[f"configs/buildables/{b}.attr.cfg" for b in [
        "bamboo","bricka","brickh","bridge","bush","container","crate",
        "flaga","flagh","flower","grass","pillar","plank","rock","tree",
        "spike_trap","springboard","springboard_alien","tesla",
    ]],
    *[f"configs/buildables/{b}.model.cfg" for b in [
        "bamboo","bricka","brickh","bridge","bush","container","crate",
        "flaga","flagh","flower","grass","pillar","plank","rock","tree",
        "spike_trap","springboard","springboard_alien","tesla",
    ]],
    # icons — white silhouettes in the base game style (tools/make_buildable_icons.py)
    *[f"icons/iconb_{b}.png" for b in [
        "bamboo","bricka","brickh","bridge","bush","container","crate",
        "flaga","flagh","flower","grass","pillar","plank","rock","tree",
        "spike_trap","springboard","springboard_alien","tesla",
    ]],
    # shaders
    "scripts/buildables.shader",
    "scripts/crate.shader",
    "scripts/shaderlist.txt",
    # UI — circlemenu layout fix (dynamic radius for many buildables)
    "ui/lua/util.lua",
    "ui/human_build.rml",
    "ui/alien_build.rml",
    # UI — build panel redesign (shared Lua module + shared stylesheet)
    "ui/lua/buildmenu.lua",
    "ui/shared/buildmenu.rcss",
]

# ─── Verify nexe are up-to-date ──────────────────────────────────────────────
def check_nexe():
    key_sources = [
        ROOT / "src/shared/bg_public.h",
        ROOT / "src/shared/bg_misc.cpp",
        ROOT / "src/sgame/sg_buildable.cpp",
        ROOT / "src/cgame/cg_main.cpp",
        ROOT / "src/cgame/cg_rocket_datasource.cpp",
    ]
    nexe_mtime = min((BUILD / n).stat().st_mtime for n in NEXE_FILES)
    src_mtime  = max(s.stat().st_mtime for s in key_sources)

    nexe_date = datetime.fromtimestamp(nexe_mtime).strftime("%Y-%m-%d %H:%M")
    src_date  = datetime.fromtimestamp(src_mtime).strftime("%Y-%m-%d %H:%M")

    if nexe_mtime < src_mtime:
        print(f"ERROR: nexe files ({nexe_date}) are OLDER than source files ({src_date})")
        print("       Run: cd C:/dev/Unvanquished/build && make -j1")
        sys.exit(1)
    print(f"OK — nexe files ({nexe_date}) are up-to-date vs sources ({src_date})")

# ─── Build the dpk ───────────────────────────────────────────────────────────
def build_dpk():
    print(f"\nBuilding {DPK_NAME}...")
    count = 0

    with zipfile.ZipFile(OUT_DPK, "w", zipfile.ZIP_DEFLATED) as z:
        # DEPS
        z.writestr("DEPS", "unvanquished 0.56.1\n")

        # Nexe files
        for name in NEXE_FILES:
            src = BUILD / name
            z.write(src, name)
            print(f"  + {name} ({src.stat().st_size // 1024} KB)")
            count += 1

        # Individual data files
        for rel in NEW_DATA_FILES:
            src = DPKDIR / rel
            if src.exists():
                z.write(src, rel)
                count += 1
            else:
                print(f"  WARNING: missing {rel}")

        # Data directories (recursive)
        for rel_dir in NEW_DATA_DIRS:
            src_dir = DPKDIR / rel_dir
            if not src_dir.exists():
                print(f"  WARNING: missing dir {rel_dir}")
                continue
            for f in src_dir.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(DPKDIR)
                    z.write(f, str(rel).replace("\\", "/"))
                    count += 1

    size_mb = OUT_DPK.stat().st_size / (1024 * 1024)
    print(f"\nCreated {OUT_DPK} ({size_mb:.1f} MB, {count} files)")

# ─── Deploy ──────────────────────────────────────────────────────────────────
def deploy():
    targets = [SERVER_PKG, HTTP_SERVER]
    for dest in targets:
        dest.mkdir(parents=True, exist_ok=True)
        dst = dest / DPK_NAME
        shutil.copy2(OUT_DPK, dst)
        print(f"Deployed -> {dst}")

    # Remove old versions from server pkg and HTTP (avoid confusion)
    for old_ver in ["mod-anarchy_0.1.dpk", "mod-anarchy_0.2.dpk"]:
        for dest in [SERVER_PKG, HTTP_SERVER]:
            old = dest / old_ver
            if old.exists():
                old.unlink()
                print(f"Removed old -> {old}")

# ─── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    check_nexe()
    build_dpk()
    deploy()
    print("\nDone. Launch server with: +set fs_extrapaks mod-anarchy")
