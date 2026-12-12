# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Règle obligatoire
À la fin de chaque session de travail, mettre à jour ce fichier
avec les décisions prises, bugs corrigés et nouvelles conventions.


## What This Is

Unvanquished is an arena FPS with RTS elements (buildable structures) where two factions fight. This repository contains only the **game logic** (cgame + sgame). The engine (Dæmon) lives in the `daemon/` submodule and is built together.

**This fork is a mod adding buildable stacking** — players can place structures on top of each other. The ghost preview correctly reflects the stacked position.

## Building

Out-of-source build is required. The build directory is `build/`. IDE: Visual Studio. Compilation: CMake + MinGW on Windows.

```sh
# Configure (Visual Studio)
cd build
cmake .. -G "Visual Studio 17 2022" -A x64

# Configure (MinGW/MSYS2)
cmake .. -G "MSYS Makefiles"
```

**Fast dev builds (compile only one module):**
```sh
cd build
make -j4 cgame-native-dll    # client only
make -j4 sgame-native-dll    # server only
```

**NaCl/nexe production build — use `-j1` only**, NaCl is very RAM-heavy and `-j4` can crash the machine:
```sh
make -j1
```

Outputs: `build/cgame-native-dll.dll`, `build/sgame-native-dll.dll`, `build/cgame-amd64.nexe`, `build/sgame-amd64.nexe`.

**Key CMake options:**
- `BUILD_CGAME` (default ON) — build client-side game logic
- `BUILD_SGAME` (default ON) — build server-side game logic

## Running / Testing

Two completely separate execution pipelines exist. Never mix them.

### Pipeline 1 — Local Dev (native DLLs)

Fast iteration: compile DLLs, sync data, run.

```bat
rem 1. Compile
cd C:\dev\Unvanquished\build
make -j4 cgame-native-dll sgame-native-dll

rem 2. Sync data files to client homepath
robocopy "C:\dev\Unvanquished\unvanquished_src.dpkdir" "C:\UnvClientHome\pkg\unvanquished_src.dpkdir" /e /purge

rem 3. Copy DLLs to game install
copy build\cgame-native-dll.dll "C:\Users\Loann\Desktop\Unvanquished\"
copy build\sgame-native-dll.dll "C:\Users\Loann\Desktop\Unvanquished\"

rem 4. Launch
cd C:\Users\Loann\Desktop\Unvanquished
daemon.exe -homepath "C:\UnvClientHome" +set vm.sgame.type 3 +set vm.cgame.type 3 +set g_instantBuild 1 +devmap atcshd
```

Reads data from: `C:\UnvClientHome\pkg\unvanquished_src.dpkdir\`

`build_and_launch.bat` runs these 4 steps. `make` is NOT in the Windows PATH: the script prepends `C:\msys64\mingw64\bin;C:\msys64\usr\bin` and sets `TMP`/`TEMP` to `%LOCALAPPDATA%\Temp` itself (fix 2026-11-05 for "'make' n'est pas reconnu").

### Pipeline 2 — Server (packaged nexe mod)

```bat
rem 1. Compile + package (see Mod Packaging section)
make -j1 && python package_mod.py

rem 2. Launch server
cd C:\dev\Unvanquished\build
daemonded.exe ^
  -libpath "C:\Users\Loann\Desktop\Unvanquished" ^
  -homepath "C:\dev\Unvanquished\build\home" ^
  -set fs_extrapaks "mod-anarchy" ^
  +set dedicated 2 ^
  +exec server.cfg
```

Loads: `build/home/pkg/mod-anarchy_0.3.dpk`

**Game install path:** `C:\Users\Loann\Desktop\Unvanquished\` (0.56.1 — the old `unvanquished_0.55.5` folder no longer exists)

⚠️ **Start map**: `server.cfg` ends with `map atcshd`, which is NOT in any pak → server quits. Append `+map plat23` (or another map from `libpath\pkg`) after `+exec server.cfg`. On Windows, launch `daemonded.exe` via `Start-Process` (own console) — without a stdin it exits immediately.

⚠️ **Critical argument order**: In Daemon's cmdline parser, once a `+command` is encountered, ALL subsequent args (including `-set`, `-homepath`) are treated as parameters for that command, not as startup flags. All `-` flags MUST come before the first `+` command.

⚠️ **`-libpath` not `-basepath`**: Daemon uses `-libpath` for the game install directory (adds `libpath/pkg` as pak search path). There is no `-basepath` flag in Daemon — it's silently ignored as an unknown arg.

⚠️ **server.cfg location**: `exec server.cfg` reads from `homepath/config/server.cfg` (NOT from basepath). File is at `C:\dev\Unvanquished\build\home\config\server.cfg`.

**Important paths:**

| Path | Role |
|------|------|
| `C:\Users\Loann\Desktop\Unvanquished\` | libpath — game install, base game paks |
| `C:\dev\Unvanquished\unvanquished_src.dpkdir\` | **Source of truth** for all custom data files |
| `C:\dev\Unvanquished\build\home\` | Server homepath — server.cfg, mod dpk |
| `C:\dev\Unvanquished\build\home\config\server.cfg` | Server config (exec server.cfg reads from homepath/config/) |
| `C:\UnvClientHome\` | Client homepath for local dev pipeline |
| `C:\UnvClientHome\pkg\unvanquished_src.dpkdir\` | Data files for local dev (synced from repo) |

| Environment | Homepath | Data source |
|-------------|----------|-------------|
| Local dev (DLL) | `C:\UnvClientHome\` | `C:\UnvClientHome\pkg\unvanquished_src.dpkdir\` |
| Dedicated server | `C:\dev\Unvanquished\build\home\` | `mod-anarchy_0.3.dpk` |
| Default client | `Documents\My Games\Unvanquished\` | *(not used in dev)* |

**Warning:** `server.cfg` in `Documents\My Games\Unvanquished\config\` can silently override values from the basepath config.

## Mod Packaging

The mod is distributed as `mod-anarchy_0.3.dpk` (a ZIP renamed `.dpk`) containing:
- `cgame-amd64.nexe`
- `sgame-amd64.nexe`
- `DEPS` (content: `unvanquished 0.55.5`)
- All custom data from `unvanquished_src.dpkdir/` (configs, models, textures, shaders, icons, sounds)

Loaded by clients/servers via `-set fs_extrapaks mod-anarchy`.

**NEVER modify the original `unvanquished_0.55.5.dpk`** — causes infinite download loops for connecting players.

### Build + Package Pipeline

```bat
rem 1. Compile NaCl nexe (MUST be -j1)
cd C:\dev\Unvanquished\build
make -j1

rem 2. Package mod (verifies nexe freshness, creates dpk, deploys)
cd C:\dev\Unvanquished
python package_mod.py
```

`package_mod.py` outputs `build/mod-anarchy_0.3.dpk` and auto-deploys to:
- `build/home/pkg/` — server homepath
- `C:\Users\Loann\Desktop\mon_mod\modpack\` — HTTP pak server

**Data source of truth:** `C:\dev\Unvanquished\unvanquished_src.dpkdir\`
Only custom additions go into the dpk — base game data already in `unvanquished_0.55.5.dpk` is not duplicated.

The mod HTTP download server (Python): `C:\Users\Loann\Desktop\mon_mod\modpack` must contain the `.dpk` and a `PAKSERVER` file (containing `ALLOW_UNRESTRICTED_DOWNLOAD` with a trailing newline).

## Code Architecture

### Module Split

Game logic is split into three modules compiled as separate shared libraries or NaCl modules:

- **`src/sgame/`** — Server-side game logic. All gameplay simulation, physics, AI, buildable placement validation, combat.
- **`src/cgame/`** — Client-side game logic. Rendering, HUD, UI (via RmlUi/Rocket), ghost preview, client-side prediction.
- **`src/shared/`** — Shared code compiled into both. Files prefixed `bg_` ("both games"): player movement (`bg_pmove.cpp`), entity/buildable/weapon definitions (`bg_misc.cpp`, `bg_public.h`).

### Key Files for the Buildable Stacking Mod

| File | Role |
|------|------|
| `src/sgame/sg_buildable.cpp` | `G_CanBuild()` — server-side placement validation + stacking logic |
| `src/cgame/cg_buildable.cpp` | `CG_GhostBuildable()`, `CG_StackGhostLikeServer()` — client ghost preview |
| `src/cgame/cg_local.h` | `CG_DistanceToBase()` declaration and `buildableInfo_t` struct |
| `src/shared/bg_misc.cpp` | `BG_BuildableBoundingBox()`, buildable properties |
| `src/shared/bg_public.h` | Shared entity/buildable type definitions |
| `src/sgame/sg_cmds.cpp` | Player build commands |

### Stacking Architecture

**Server (`G_CanBuild()` in `sg_buildable.cpp`):**
1. `BG_PositionBuildableRelativeToPlayer()` — base position via trace
2. Trace with bounding box to detect `startsolid` (= we're inside an existing buildable)
3. If `startsolid`: iterate all `g_entities[]` buildables, check XY overlap (bounding box strict + horizontal distance fallback)
4. Find highest top Z (`bestTopZ`), reposition: `origin[2] = bestTopZ - mins[2]`
5. `tr2` check blocks only on `ENTITYNUM_WORLD` (walls/floor), not on other buildables

**Client (`CG_StackGhostLikeServer()` in `cg_buildable.cpp`):**
- Mirror of server logic, but uses `cg_entities[]` with `cent->valid` (not `g_entities[]`)
- Uses `CG_Trace` instead of `trap_Trace`
- Iterate over all `MAX_GENTITIES` entries (not `cg.snap->entities` which is incomplete)

**Critical order of operations in `CG_GhostBuildable()`:**
```
1. BG_PositionBuildableRelativeToPlayer()  — base position
2. CG_PositionAndOrientateBuildable()      — orientation
3. CG_StackGhostLikeServer()              — vertical repositioning
4. VectorMA(zOffset)                       — model offset AFTER stacking (not before!)
5. trap_R_BuildSkeleton() + CG_TransformSkeleton()  — MD5 skeleton (required or model is invisible)
6. trap_R_AddRefEntityToScene()
```

Ghost color is based solely on the server's `reason` (`IBE_NONE` = green, else red). The local `clipped` check is removed because it always detects the buildable underneath as a collision.

### Crate Buildable (`BA_H_CRATE`)

New buildable added for the stacking mod. A passive platform structure (no active behavior, reuses `DrillEntity`).

**Files touched:**
- `src/shared/bg_public.h` — `BA_H_CRATE` added to `buildable_t` enum (after `BA_H_REACTOR`, before `BA_NUM_BUILDABLES`)
- `src/shared/bg_misc.cpp` — entry `{ BA_H_CRATE, "crate", "team_human_crate" }` in `bg_buildableNameList`
- `src/sgame/sg_buildable.cpp` — spawn case (`BUILDABLE_ENTITY_CREATE(DrillEntity)`) + included in removal precedence list
- `src/cgame/cg_main.cpp` — added to `buildables_human` and `buildables_support` bitmasks (range marker masks)
- `unvanquished_src.dpkdir/configs/buildables/crate.attr.cfg` — attributes (team, health, buildPoints…)
- `unvanquished_src.dpkdir/configs/buildables/crate.model.cfg` — model (`crate.md3`), bounding box `mins -20 -20 0 / maxs 20 20 40`, zOffset 0
- `unvanquished_src.dpkdir/models/buildables/crate/crate.md3` — model (from Buildable RCZ pack)
- `unvanquished_src.dpkdir/models/buildables/crate/animation.cfg` — 16 entries (one per BANIM_*), all `0 1 0 1`
- `unvanquished_src.dpkdir/sound/buildables/crate/sound.cfg` — 16 entries, all `0 0` (silent)
- `unvanquished_src.dpkdir/textures/niveus/crate_128.jpg` — placeholder texture (generated, brown wood crate pattern)
- `unvanquished_src.dpkdir/scripts/crate.shader` — PBR shader mapping `textures/niveus/crate_128` to armoury diffuse
- `unvanquished_src.dpkdir/DEPS` — content: `unvanquished 0.55.5` (**critical**: without this the dpkdir loads before `unvanquished_0.55.5.dpk` and `sound/null.wav` is unfindable → fatal crash)

**Status: ✓ WORKING** — crate appears in human build menu, is buildable, renders with texture.

**zOffset rule:** RCZ models have their base at Z=0 in model space → `zOffset 0`. The crate model has its center at Z=0 → `zOffset 20` (half-height). Always check MD3 geometry origin before setting zOffset.

**animation.cfg format:** Daemon expects exactly `MAX_BUILDABLE_ANIMATIONS - 1 = 16` entries (one per `BANIM_IDLE1`..`BANIM_DESTROYED_UNPOWERED`), each with 4 values: `firstFrame numFrames loopFrames fps`. The old Tremulous/RCZ format only had 14 entries — wrong, causes parse error.

**sound.cfg format:** Same — 16 entries, each `enabled looped`. Old format had different ordering and count.

### 14 New Passive Buildables (RCZ Pack)

All reuse `DrillEntity` (no active behavior). Added in two sessions.

**Human buildables** (`BA_H_*`): container, pillar, plank, brickh, flagh
**Alien buildables** (`BA_A_*`): bridge, bamboo, bricka, bush, flower, grass, rock, tree, flaga

**Files touched (in addition to crate files listed above):**
- `src/shared/bg_public.h` — 14 new enum values after `BA_H_CRATE`, before `BA_NUM_BUILDABLES` (= 32 total)
- `src/shared/bg_misc.cpp` — 14 entries in `bg_buildableNameList[]`
- `src/sgame/sg_buildable.cpp` — all 15 passive buildables in a single `case` cascade → `BUILDABLE_ENTITY_CREATE(DrillEntity)`
- `unvanquished_src.dpkdir/configs/buildables/*.attr.cfg` — one per buildable (team, health, buildPoints, icon…)
- `unvanquished_src.dpkdir/configs/buildables/*.model.cfg` — one per buildable (model path, mins/maxs, zOffset)
- `unvanquished_src.dpkdir/models/buildables/*/` — MD3 models + textures (from RCZ pack at `C:\Users\Loann\Desktop\Buildable RCZ`)
- `unvanquished_src.dpkdir/models/buildables/*/animation.cfg` — 16-entry format (see above)
- `unvanquished_src.dpkdir/sound/buildables/*/sound.cfg` — 16-entry format, all `0 0` (silent)
- `unvanquished_src.dpkdir/scripts/buildables.shader` — shader redirects for all human buildable textures + alpha shaders for plants
- `unvanquished_src.dpkdir/scripts/shaderlist.txt` — lists `crate` and `buildables`
- `unvanquished_src.dpkdir/textures/karith/`, `textures/tremor/`, `textures/nexus6/`, `textures/niveus/` — CRN textures extracted from `res-tremulous_1.2.3.dpk`

**Status: ✓ WORKING** — all 14 buildables appear in build menus, are placeable, render correctly.

**Range marker bitmasks (`cg_main.cpp`):** The 14 decoration buildables are NOT included in `buildables_human`/`buildables_alien`/`buildables_support`/`buildables_offensive`. Only `BA_H_CRATE` was added (as a support structure). Pure decoration buildables should not be range-marker targets.

**Data files — source of truth and sync:**

Source of truth: `C:\dev\Unvanquished\unvanquished_src.dpkdir\` (tracked in git)

| Destination | Active when |
|-------------|-------------|
| `C:\UnvClientHome\pkg\unvanquished_src.dpkdir\` | Local dev pipeline (`-homepath "C:\UnvClientHome"`) |
| Inside `mod-anarchy_0.3.dpk` | Server pipeline (packaged by `package_mod.py`) |

After any data file change, sync to local dev homepath:
```bat
robocopy "C:\dev\Unvanquished\unvanquished_src.dpkdir" "C:\UnvClientHome\pkg\unvanquished_src.dpkdir" /e /purge
```

**Build menu architecture:** `humanBuildList` / `alienBuildList` (RmlUi datasources, `cg_rocket_datasource.cpp`) are auto-generated from `BA_NONE+1..BA_NUM_BUILDABLES` filtered by `BG_Buildable(i)->team`. A new buildable appears automatically in the menu, but it lands in the LAST category unless its `cmdName` is added to the category table in `ui/lua/buildmenu.lua` (see "Build menu redesign" below).

### Texture System — Key Rules

**Shader redirect pattern** (for models referencing `.jpg`/`.tga` when only `.crn` exists):
```
textures/X.jpg { { map textures/X   rgbGen lightingDiffuse } }
textures/X.tga { { map textures/X   rgbGen lightingDiffuse } }
```
The redirect MUST use the **same base path** (strip extension only). Cross-directory redirects (`tremor/ → karith/`) silently fail. Defined in `scripts/buildables.shader`, listed in `scripts/shaderlist.txt`.

**CRN files must live in dpkdir** at the path `map` points to. Extract from `res-tremulous_1.2.3.dpk` with Python zipfile. Do NOT add `res-tremulous` to DEPS (causes audio regression).

**Corrupted CRN files in `res-tremulous_1.2.3.dpk`** (near-zero bytes, useless):
- `textures/karith/metal_panels.crn` (26 bytes) — replaced with `textures/niveus/metal_panels.crn` content
- `textures/niveus/blackwall.crn` (23 bytes) — replaced with `textures/niveus/base_flat_dark.crn` content
- Many others in the same pack — always verify file size after extraction (valid CRN = several KB minimum)

**Transparent/plant shaders** need `cull none` + `alphaFunc GE128` at the stage level, otherwise:
- One side is invisible (backface culled)
- Alpha areas render white instead of transparent
```
models/buildables/grass/grass { cull none { map ... alphaFunc GE128 rgbGen lightingDiffuse } }
```
Apply to any buildable using a TGA with alpha channel (grass, tree leaves, etc.).

**res-tremulous_1.2.3.dpk** is present in homepath and gets loaded by Daemon. Its `scripts/tremulous_compat.shader` defines compatibility aliases (`textures/tremor/metal_panels`, `textures/niveus/blackwall`, etc.) **without the file extension**. Our shader defines the same names **with** the extension (`.jpg`). These are different shader keys — no conflict.

### Growth Animations — Key Rules

Several RCZ alien models are multi-frame **growth animations** (frame 0 = seed/invisible, last frame = fully grown). With `BANIM_IDLE1 = 0 1 0 1` (frame 0), the buildable is invisible after construction.

**Fix:** Set `BANIM_IDLE1` to the last frame. Set `BANIM_CONSTRUCT` to animate from frame 0 to last.

| Buildable | Frames | BANIM_IDLE1 | BANIM_CONSTRUCT |
|-----------|--------|-------------|-----------------|
| grass     | 44     | `6 16 16 8` (wind loop) | `0 6 0 8` |
| bush      | 2      | `1 1 1 10`  | `0 2 0 2`       |
| rock      | 2      | `1 1 1 10`  | `0 2 0 2`       |
| flower    | 3      | `2 1 1 10`  | `0 3 0 3`       |
| tree      | 23     | `22 1 1 10` | `0 23 0 5`      |

**Custom grass (2026-11-05):** replaced by Kench's Blender model (`C:\Users\Loann\Desktop\Buildable RCZ\blender\grass.blend`, exported to `Buildable RCZ\models\buildables\grass\grass.md3` + 512² `grass.tga`). 44 frames, 2 surfaces (`grass_short`, `grass_tall`): 0-5 grow, 6-21 wind loop, 22-35 parts/returns (attack+pain), 36-43 lies down (destroy), 43 dead. Model base is at Z=-20 → `zOffset 17` (roots sunk 3u, matches `preview_ground` at Z=-17 in the .blend). Hitbox unchanged (`-15 -15 0 / 15 15 20`). The animation.cfg exported next to the .blend uses the old 14-entry format — always convert it to the 16-entry BANIM order before copying.
**Grass = no collision (2026-11-05):** `BA_A_GRASS` gets `r.contents = CUSTOM_CONTENTS_NOCOLLIDE_BUILDABLE` (`BIT(9)`, `src/sgame/CustomSurfaceFlags.h`) instead of `CONTENTS_BODY` → `s.solid = 0`, players/aliens/bullets/bots pass through. Only the deconstruct trace (`G_GetDeconstructibleBuildable`, mask `MASK_PLAYERSOLID | CUSTOM_CONTENTS_NOCOLLIDE_BUILDABLE`) still hits it. Grass is skipped as a stacking support in `G_CanBuild`, `SpawnBuildable` and `CG_StackGhostLikeServer`, and in `CG_BuildSolidList` (cg_predict.cpp). Client: `CG_HideGrassForLocalAlien()` (cg_buildable.cpp) skips drawing a grass patch for an alien whose view origin is within 96u horizontally / -32..128u vertically of it. Note: passive alien buildables spawn as `AlienPassiveEntity` (not `DrillEntity`).

⚠️ **NaCl stale objects**: the nacl-vms sub-build does not reliably rebuild after shared header edits (e.g. `bg_public.h`). After header changes, delete `build/nacl-vms/CMakeFiles/**/src/{sgame,cgame,shared}/*.obj` before `make`. If make fails with `Cannot create temporary file in C:\WINDOWS\`, set `TMP`/`TEMP` to the user temp dir.
**To detect growth frames:** parse the MD3 binary — `numFrames` is at offset 76 (little-endian int32 after magic+version+name+flags).

### Known Bugs Fixed (do not reintroduce)

- **`tr3` uninitialized** in `G_CanBuild()`: was declared but never filled by `trap_Trace`, causing random `IBE_NOROOM`. Removed entirely.
- **`BG_PositionBuildableRelativeToPlayer` called twice** in `G_CanBuild()`: removed the duplicate call.
- **Ghost invisible when stacked**: MD5 models require a skeleton — `trap_R_BuildSkeleton()` + `CG_TransformSkeleton()` must be called before rendering.
- **Ghost too high**: `bmc->zOffset` must be applied AFTER `CG_StackGhostLikeServer()`, not before.
- **`CG_DistanceToBase()` undefined**: declared in `cg_local.h` but never implemented. Added as a mirror of `G_DistanceToBase()`.
- **`overlaps=0` in stacking loop**: `cg.snap->entities` is incomplete; iterate `cg_entities[0..MAX_GENTITIES]` instead.
- **Crate half-buried in ground**: `zOffset` was 0; crate model center is at Z=0 → needed `zOffset 20`.
- **Crate icon showing drill**: icon path was a 3D PBR shader path (`textures/niveus/crate_128`). Build menu requires a plain 2D image in `icons/`. Fixed: created `icons/iconb_crate.jpg` (since replaced by `iconb_crate.png`, see "Buildable icons" below), updated attr.cfg.
- **Audio crash after DEPS change**: DEPS must contain exactly `unvanquished 0.55.5`. Any other content (pak list, res-tremulous reference) causes audio failure at startup ("Couldn't load the default resource for N5Audio6SampleE").
- **New buildables floating mid-air**: RCZ models have base at Z=0, not center. `zOffset 0` is correct for all RCZ models (except crate which is a special case).
- **Alien plants invisible after construction** (grass, bush, rock, flower, tree): frame 0 is seed/empty state. BANIM_IDLE1 was pointing to frame 0. Fixed by setting BANIM_IDLE1 to last frame (see table above).
- **Grass white/no texture one side**: shader missing `cull none` and `alphaFunc GE128`. TGA with alpha channel requires both.
- **Container top, plank no texture**: CRN files corrupted in source pak (26/23 bytes). Replaced with valid content from same pak under same path names. Redirect must use identity pattern (same directory).
- **Bridge front face missing**: `textures/karith/palette_front.crn` existed in pak but was never extracted. Added to dpkdir, shader corrected to `map textures/karith/palette_front`.

### Build menu redesign (2026-11-05)

The circular build menus (`alien_build.rml` / `human_build.rml`) were replaced by a centered panel shared by both teams.

**Files:**
- `unvanquished_src.dpkdir/ui/human_build.rml`, `alien_build.rml` — thin static skeleton (header, tabs, grid, details pane, footer) + 3 handlers on `<body>`. Document ids stay `human_build` / `alien_build` (referenced by `ui/rocket.txt` with `passthrough` and `circlemenu_documents` in `util.lua`).
- `unvanquished_src.dpkdir/ui/lua/buildmenu.lua` — shared logic: `BuildMenu_Show/HandleKey/Click/Hover/SetTab(document, team, ...)`, per-document state in global `BuildMenu_State` (global on purpose: the script is executed once per document in the same Lua state). Category tables per team live at the top of the file (`BM_TEAMS`).
- `unvanquished_src.dpkdir/ui/shared/buildmenu.rcss` — shared stylesheet; accent color per team through `body.human` / `body.alien` overrides (RCSS has no variables). No flexbox (RmlUi warns on nested flexboxes): absolute positioning + `float:left` tiles.
- `src/cgame/cg_rocket_datasource.cpp` — datasource rows now carry `unlockThreshold`, `momentum` (= `PERS_MOMENTUM / 10`, same unit as the threshold), `budgetAvailable`, `budgetTotal`; `availability` is now `available | expensive | locked | disabled` (`disabled` = `BG_BuildableDisabled`, previously folded into `locked`).
- `package_mod.py` — `buildmenu.lua` / `buildmenu.rcss` added to `NEW_DATA_FILES`; `cg_rocket_datasource.cpp` added to `check_nexe` key sources (stale-nexe detection).
- `util.lua` circlemenu helpers are untouched (still used by alien_evo, human_buy, beacon, bottactic menus).

**Categories** (max 10 per tab so keys 1-9,0 stay usable; empty tabs hidden; unknown `cmdName` -> last tab):
- Humans: Base = reactor, telenode, drill, arm, medistat · Defense = mgturret, rocketpod, tesla · Construction = crate, container, pillar, plank, brickh, flagh, springboard.
- Aliens: Base = overmind, eggpod, leech, booster · Defense = barricade, acid_tube, trapper, hive, spiker, spike_trap · Decor = springboard_alien, bridge, bamboo, bricka, bush, flower, grass, rock, tree, flaga.
- Exact cmdNames come from `bg_buildableNameList` in `bg_misc.cpp` (`acid_tube`, not `acidtube`; `bridge` is an ALIEN buildable, `BA_A_BRIDGE`).

**Behavior kept:** digit key or tile click -> `Cmd.exec("build "..cmdName)` then `Events.pushcmd("hide <docid>")` only if availability == "available" (datasource rebuilt and re-read once per click); Esc via `detectEscape`; right-click via `RightClickClose`; `CloseOtherCirclemenus(event)` on show. Added: Tab cycles categories; arrows move the highlight, Enter builds the highlighted item; details pane follows hover and keyboard highlight.

**Gotchas:**
- `pkg/unvanquished_src.dpkdir/` is a stale duplicate used only by `tools/translation/*.sh`; it is NOT part of the build/package/sync pipeline and was not updated.
- Dynamic strings (category labels, status lines) are English constants in `buildmenu.lua`, not translatable; static strings use `<translate>` in the .rml files.
- `tree` has `buildPoints 1000` -> always "expensive" (to confirm with the owner).
- Verify RML/RCSS/Lua statically with `python -I tools/check_buildmenu.py` after any change to these files.

### Buildable icons (2026-11-05)

The 19 custom buildable icons now match the base game icons (`iconb_arm.png`, `iconb_eggpod.png`…): **white flat silhouette on transparent background, 150x150, grey+alpha PNG (`LA`), ~96% opacity, details as transparent cut-outs or grey bands**. Humans are geometric/man-made, aliens organic.

- Generator: `tools/make_buildable_icons.py` (Pillow, drawn at 4x then downscaled). One function per buildable; run `python tools/make_buildable_icons.py [out_dir]` (default: `unvanquished_src.dpkdir/icons`). To add a buildable icon: add a function, append it to `ICONS`, and add the name to the icon list in `package_mod.py`.
- `attr.cfg` `icon` paths have no extension (`icons/iconb_crate`); the renderer tries `webp, png, tga, jpg…` in that order (`daemon/src/engine/renderer/tr_image.cpp` `imageLoaders`). **Never leave a `.jpg`/`.tga` next to a `.png` of the same name** — that is why grass/tree used to show photo-like TGA icons.
- The old coloured JPG/TGA icons and the old `generate_icons.py` were moved (not deleted) to `tools/legacy_icons/` (not packaged).
- Base `iconb_hive.png` / `iconb_spiker.png` are 64px grey renders from upstream; left as is.

### CBSE (Component-Based Software Engineering)

The sgame uses a code-generated component system. Entities are defined as sets of components rather than via inheritance.

- **Definition file:** `src/sgame/entities.yaml` — defines all messages and which components/entities exist.
- **Components:** `src/sgame/components/` — each `FooComponent.cpp/.h` implements a behavior.
- **Generated code:** `src/sgame/backend/` — auto-generated during the CMake build, do not edit manually.
- **Usage pattern:** `entity->Get<HealthComponent>()`, `entity->Damage(...)`, `ForEntities<FireComponent>(...)`.

To manually regenerate CBSE files: `src/sgame/generate-entities.sh` (requires Python 3 + PyYAML).

### Key Third-Party Libraries (in `libs/`)

- **RmlUi** — UI framework used by cgame. UI elements in `src/cgame/rocket/`.
- **recastnavigation** — Pathfinding (Recast + Detour) used by bot AI.
- **glm** — Header-only math library. `GLM_FORCE_EXPLICIT_CTOR` is set.
- **tinygettext** — Gettext-based translations.

### Engine Interface

- `src/cgame/cg_api.cpp` — cgame entry point / engine↔cgame IPC.
- `src/sgame/sg_api.cpp` — sgame entry point / engine↔sgame IPC.
- Engine headers: `daemon/src/engine/client/cg_api.h`, `daemon/src/engine/server/sg_api.h`.

## Submodule Policy

Do not commit submodule pointer changes in pull requests. When a feature spans multiple repositories, submodule updates are committed after all relevant PRs are merged.
