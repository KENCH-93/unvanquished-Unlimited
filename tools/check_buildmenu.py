#!/usr/bin/env python3
"""Static checks for the build menu UI (RML well-formedness, ids/classes, RCSS properties, Lua globals).

Usage:  python -I tools/check_buildmenu.py
Exit code 0 = OK, 1 = at least one error.
"""
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "unvanquished_src.dpkdir" / "ui"
RML_FILES = [UI / "human_build.rml", UI / "alien_build.rml"]
RCSS_FILE = UI / "shared" / "buildmenu.rcss"
LUA_FILE = UI / "lua" / "buildmenu.lua"
SPEC_FILE = ROOT / "libs" / "RmlUi" / "Source" / "Core" / "StyleSheetSpecification.cpp"

# Classes injected at runtime from the datasource "availability" field.
DYNAMIC_CLASSES = {"available", "expensive", "locked", "disabled"}
FORBIDDEN = ["box-shadow", "linear-gradient", "var(", "calc(", "aspect-ratio", "display: grid", "display:grid"]

errors = []
warnings = []


def read(path):
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------- RML
rml_ids = {}
rml_classes = set()
for path in RML_FILES:
    text = read(path).replace("&nbsp;", "&#160;")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        errors.append(f"{path.name}: not well-formed XML: {exc}")
        continue
    ids = set()
    for el in root.iter():
        if el.get("id"):
            ids.add(el.get("id"))
        for cls in (el.get("class") or "").split():
            rml_classes.add(cls)
    rml_ids[path.name] = ids

if len(rml_ids) == 2:
    a, b = (rml_ids[p.name] for p in RML_FILES)
    if a - {"human_build"} != b - {"alien_build"}:
        errors.append(f"RML id sets differ between the two documents: {sorted(a ^ b)}")
    for p, expected in ((RML_FILES[0], "human_build"), (RML_FILES[1], "alien_build")):
        if expected not in rml_ids[p.name]:
            errors.append(f"{p.name}: body id '{expected}' missing (referenced by rocket.txt / util.lua)")

# ---------------------------------------------------------------- Lua
lua = read(LUA_FILE)
lua_nocomment = re.sub(r"--\[\[.*?\]\]--", "", lua, flags=re.S)

static_ids = set(re.findall(r'GetElementById\("([^"]+)"\)', lua_nocomment))
dynamic_prefixes = set(re.findall(r'GetElementById\("([^"]+)"\s*\.\.', lua_nocomment))
all_rml_ids = set().union(*rml_ids.values()) if rml_ids else set()
for i in sorted(static_ids):
    if i not in all_rml_ids:
        errors.append(f"Lua uses GetElementById('{i}') but no RML element has this id")
for p in sorted(dynamic_prefixes):
    if not re.search(r'id="%s%%d"' % re.escape(p), lua_nocomment):
        errors.append(f"Lua uses GetElementById('{p}' .. n) but never generates id=\"{p}%d\"")

lua_classes = set()
for value in re.findall(r'class="([^"]+)"', lua_nocomment):
    for tok in value.split():
        if not tok.startswith("%"):
            lua_classes.add(tok)
lua_classes |= set(re.findall(r'SetClass\("([^"]+)"', lua_nocomment))

# Globals: only BuildMenu_* allowed at top level
for name in re.findall(r"^function\s+([A-Za-z_]\w*)", lua_nocomment, flags=re.M):
    if not name.startswith("BuildMenu_"):
        errors.append(f"Lua global function '{name}' does not start with BuildMenu_")
for name in re.findall(r"^([A-Za-z_]\w*)\s*=", lua_nocomment, flags=re.M):
    if name != "BuildMenu_State":
        errors.append(f"Lua top-level global assignment '{name}' (only BuildMenu_State is allowed)")

luac = shutil.which("luac") or shutil.which("luac5.3") or shutil.which("luac5.4")
if luac:
    res = subprocess.run([luac, "-p", str(LUA_FILE)], capture_output=True, text=True)
    if res.returncode != 0:
        errors.append(f"luac -p failed: {res.stderr.strip()}")
else:
    warnings.append("luac not found in PATH: Lua syntax not checked (pacman -S mingw-w64-x86_64-lua)")

# ---------------------------------------------------------------- RCSS
rcss = read(RCSS_FILE)
rcss_nocomment = re.sub(r"/\*.*?\*/", "", rcss, flags=re.S)
if rcss_nocomment.count("{") != rcss_nocomment.count("}"):
    errors.append("RCSS: unbalanced braces")

for bad in FORBIDDEN:
    if bad in rcss_nocomment:
        errors.append(f"RCSS uses unsupported feature: {bad}")

spec = read(SPEC_FILE)
supported = set(re.findall(r'Register(?:Property|Shorthand)\(\s*(?:Property|Shorthand)Id::\w+,\s*"([a-z-]+)"', spec))
if len(supported) < 50:
    warnings.append(f"only {len(supported)} supported properties extracted from StyleSheetSpecification.cpp: check the regex")

rcss_classes = set()
used_props = set()
for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", rcss_nocomment):
    rcss_classes |= set(re.findall(r"\.([A-Za-z_][\w-]*)", selector))
    for prop in re.findall(r"([a-z-]+)\s*:", body):
        used_props.add(prop)
for prop in sorted(used_props):
    if prop not in supported:
        errors.append(f"RCSS property '{prop}' is not registered in StyleSheetSpecification.cpp")

# ---------------------------------------------------------------- classes: used vs defined
used_classes = rml_classes | lua_classes | DYNAMIC_CLASSES
for cls in sorted(used_classes - rcss_classes):
    errors.append(f"class '{cls}' is used (RML/Lua) but has no rule in buildmenu.rcss")
for cls in sorted(rcss_classes - used_classes):
    warnings.append(f"class '{cls}' has a rule in buildmenu.rcss but is never used")

# ---------------------------------------------------------------- report
for w in warnings:
    print("WARNING:", w)
for e in errors:
    print("ERROR:  ", e)
if errors:
    sys.exit(1)
print("OK")
