# CLAUDE.md

Guidance for Claude Code when working in this repository.

**Mandatory rule:** at the end of every work session, update this file with the decisions taken, the bugs fixed and any new convention.

## What this is

A fork of Unvanquished (arena FPS with RTS elements, two factions) carrying the **Anarchy mod**: buildable stacking (structures can be placed on top of each other, with a matching ghost preview), new passive and active buildables, a redesigned build menu and gameplay tweaks. This repository holds only the game logic (cgame + sgame); the Dæmon engine lives in the `daemon/` submodule.

The mod ships as one package, `mod-anarchy_<version>.dpk`, loaded by servers and clients with `fs_extrapaks mod-anarchy`. The public server runs the official 0.56.1 engine and the mod code is based on upstream 0.56.1 (`DEPS`: `unvanquished 0.56.1`). The latest upstream release is 0.56.2 (same network protocol and engine ABI, so 0.56.2 clients connect fine).

Development happens on Linux only.

## Security

A crash a player can trigger (a console command, a buildable, a disconnect) is a remote way to take servers down. Until the public server runs the fix — and, when the bug also exists upstream, until the Unvanquished developers have been told privately — keep the trigger out of everything public: commit messages, pushed code, issues, in-game chat. Patch and deploy first, then push.

## Workflow: build → package → test → deploy

### One-time setup

```sh
python3 -m venv .venv-build                          # CBSE code generation needs jinja2 + PyYAML
.venv-build/bin/pip install -r tools/cbse/requirements.txt
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_CLIENT=OFF -DBUILD_SERVER=OFF -DBUILD_TTY_CLIENT=OFF \
  -DBUILD_GAME_NATIVE_DLL=OFF -DBUILD_GAME_NATIVE_EXE=OFF \
  -DBUILD_GAME_NACL=ON -DBUILD_GAME_NACL_TARGETS=amd64 \
  -DCBSE_PYTHON_PATH="$PWD/.venv-build/bin/python"
```

Configuring downloads the external dependencies (NaCl toolchain) from dl.unvanquished.net. Keep `.venv-build/` out of git: `echo .venv-build/ >> .git/info/exclude`. For local tests, extract the official Linux release zip to `~/Jeux/unvanquished_0.56.2` (or point `UNV_GAME_DIR` at it).

### 1. Build

```sh
ninja -C build -j8
```

Produces `build/{cgame,sgame}-amd64.nexe` (unstripped) and `*-stripped.nexe`. A full build takes about two minutes and under 1 GB of RAM. Ninja rebuilds only what a change touches: a server-only edit leaves the cgame nexe untouched, which is correct. `ninja -C build/nacl-vms -n` printing `no work to do` means every nexe is current.

### 2. Package

```sh
python3 package_mod.py <version>        # e.g. 0.7 -> build/mod-anarchy_0.7.dpk
```

- **A version number is never reused.** Clients cache paks by name: two different files with the same name break downloads. Already used: 0.1 to 0.8 (0.4 circulated in March without being kept). The script refuses to overwrite an existing `build/mod-anarchy_<version>.dpk`.
- The script checks each nexe against its own sources (`src/<module>` + `src/shared`) and stops on a stale build.
- It ships the **unstripped** nexe: their symbols are what make crash dumps readable (see "Debugging a server crash").
- Data is copied from `unvanquished_src.dpkdir/` **only** for the paths listed in `NEW_DATA_DIRS` / `NEW_DATA_FILES` (the per-buildable files come from the `BUILDABLES` list). A new data file must be added there, or it is silently left out of the package.

### 3. Test locally

```sh
tools/test-local.sh <version> ["/command" ...]
```

Starts a server reachable only from 127.0.0.1 (port 27961) with the package, connects a headless client as an unregistered player, types the commands (default: `/pubkey_identify a`, the first crash fixed) and fails if the server stopped or wrote a new crash dump. It downloads `unvanquished_0.56.0.dpk` and `unvanquished_0.56.1.dpk` into `~/Jeux/test/pkg` (the mod's `DEPS` chain needs both).

For gameplay checks, use the same server by hand in one terminal (its console takes server commands such as `bot add Name aliens` / `bot del Name`) and connect the graphical client from another: `$UNV_GAME_DIR/daemon -pakpath ~/Jeux/test/pkg +connect 127.0.0.1:27961`. The command line of the server is in `tools/test-local.sh`.

### 4. Deploy

```sh
tools/deploy-mx.sh <version>
```

Asks for confirmation, uploads the package to the server through the SSH alias `mx` (`UNV_DEPLOY_HOST` to change it), checks the sha256 on both sides, then runs `sudo unv-publier <version>` on the server. That command validates the package, archives the previous mod version, installs the new one, warns players in chat, waits 30 s, restarts the game service and checks that the new pak and sgame loaded.

Server layout (set up outside this repo): engine in `/opt/unvanquished/current`, mod paks in `/srv/unvanquished/pkg` (also served over plain HTTP for client downloads — the engine cannot download over HTTPS or follow redirects), uploads in `/srv/unvanquished/depot`, old versions in `/srv/unvanquished/archives`. The server config (`server.cfg`, bots, rotation, download URL) lives on the server, not in this repo. The game service restarts by itself about 10 s after an sgame crash.

### 5. Commit

- Commit `src/sgame/backend/CBSEBackend.cpp` only when `entities.yaml` changed: the build regenerates it with the same functions in a different order, so it always shows as modified. Stage files by name.
- Commits are signed `Kench` (repository-local `user.name`).
- Keep a fix in its own commit, separate from tooling or data, so it can be reviewed or picked upstream alone.

## Debugging a server crash

The server writes `crashdump/crash-nacl-SGame-<n>.dmp` in its homepath (minidump format). To find the function:

1. Read the crashing thread's instruction pointer: in the minidump, the Exception stream (type 6) holds the context location at offset 160; `RIP` sits at offset `0xF8` of that `MINIDUMP_CONTEXT_AMD64`. In a NaCl dump, `RIP` is directly an address inside the nexe (module base `0x20000`).
2. Take `sgame-amd64.nexe` from **the exact package version that crashed** (`build/` or the server's archives) and run `addr2line -C -f -e sgame-amd64.nexe 0x<RIP>`. Function names are reliable; the file:line part is not (PNaCl translation).
3. For a rough call chain, read the thread's stack memory, keep the 8-byte values inside the nexe's text range and pass each value minus 1 to `addr2line`. `objdump -d -C --start-address=…` around `RIP` shows the faulting load.
4. Two dumps of the same build with the same `RIP` are the same bug. Reproduce it locally with `tools/test-local.sh` before fixing.

## Code architecture

### Module split

- **`src/sgame/`** — server-side game logic: simulation, physics, AI, buildable placement validation, combat.
- **`src/cgame/`** — client-side game logic: rendering, HUD, UI (RmlUi), ghost preview, prediction.
- **`src/shared/`** — compiled into both. `bg_` files ("both games"): player movement (`bg_pmove.cpp`), entity/buildable/weapon definitions (`bg_misc.cpp`, `bg_public.h`), gameplay constants (`bg_gameplay.cpp`).

### Key files for the mod

| File | Role |
|------|------|
| `src/sgame/sg_buildable.cpp` | `G_CanBuild()` (placement + stacking), buildable spawn cases, think/touch of the active buildables |
| `src/cgame/cg_buildable.cpp` | `CG_GhostBuildable()`, `CG_StackGhostLikeServer()` — ghost preview |
| `src/cgame/cg_local.h` | `CG_DistanceToBase()` declaration, `buildableInfo_t` |
| `src/shared/bg_misc.cpp` | `BG_BuildableBoundingBox()`, `bg_buildableNameList` |
| `src/shared/bg_public.h` | `buildable_t` enum, `itemBuildError_t` |
| `src/sgame/sg_cmds.cpp` | player commands |

### Stacking

**Server (`G_CanBuild()`):**
1. `BG_PositionBuildableRelativeToPlayer()` — base position via trace.
2. Trace with the bounding box to detect `startsolid` (= inside an existing buildable).
3. If `startsolid`: iterate the buildables in `g_entities[]`, check XY overlap (strict bounding box + horizontal distance fallback).
4. Take the highest top Z (`bestTopZ`) and reposition: `origin[2] = bestTopZ - mins[2]`.
5. The `tr2` check blocks only on `ENTITYNUM_WORLD` (walls, floor), not on other buildables.

**Client (`CG_StackGhostLikeServer()`):** mirror of the server logic using `cg_entities[]` with `cent->valid`, `CG_Trace`, and all `MAX_GENTITIES` entries (`cg.snap->entities` is incomplete).

**Order of operations in `CG_GhostBuildable()`:**
```
1. BG_PositionBuildableRelativeToPlayer()  — base position
2. CG_PositionAndOrientateBuildable()      — orientation
3. CG_StackGhostLikeServer()               — vertical repositioning
4. VectorMA(zOffset)                       — model offset AFTER stacking
5. trap_R_BuildSkeleton() + CG_TransformSkeleton()  — MD5 skeleton (the model is invisible without it)
6. trap_R_AddRefEntityToScene()
```

Ghost color comes only from the server's `reason` (`IBE_NONE` = green, otherwise red); a local `clipped` check would always hit the buildable underneath.

Alternative approach, not adopted: an external commit (codeberg.org/unvmods/Unvanquished `d0c889b1a4ac89387ea007cfad46718e55010c68`) keeps buildables solid during the trace (`SetBuildableLinkState` commented out), uses `MASK_ALL` in `BG_PositionBuildableRelativeToPlayer` and drops the `tr1.entityNum != ENTITYNUM_WORLD` check. Simpler, less precise vertically.

### Client slots after a disconnect

`ClientDisconnect()` (`sg_client.cpp`) frees the entity and then puts `ent->client` back, so a disconnected slot keeps a `client` pointer, a stale `pers.team` and `ent->entity == nullptr`. Any loop over `g_entities[0 .. MAX_CLIENTS)` must skip slots without `ent->entity` before calling CBSE helpers such as `Entities::IsDead()`. Iterating with `ForEntities<SomeComponent>` (as `ReactorComponent::Think` does with `AlienClassComponent`) only visits live entities and avoids the issue.

### CBSE (Component-Based Software Engineering)

Entities are sets of components, code-generated from `src/sgame/entities.yaml` into `src/sgame/backend/` during the build (do not edit the generated files). Components live in `src/sgame/components/`. Usage: `entity->Get<HealthComponent>()`, `entity->Damage(...)`, `ForEntities<FireComponent>(...)`. Manual regeneration: `src/sgame/generate-entities.sh` (Python 3 + PyYAML).

### Engine interface and libraries

- `src/cgame/cg_api.cpp` / `src/sgame/sg_api.cpp` — engine↔VM entry points; engine headers in `daemon/src/engine/{client,server}/`.
- `libs/`: RmlUi (UI), recastnavigation (bot pathfinding), glm (`GLM_FORCE_EXPLICIT_CTOR`), tinygettext.

## Custom buildables

### Entity types

- Human passive buildables (crate, container, pillar, plank, brickh, flagh), the Tesla and the human springboard spawn as `DrillEntity`. In `entities.yaml` a Drill requires `Mining`: **each of them mines build points like a real drill**.
- Alien passive buildables, the alien springboard and the spike trap spawn as `AlienPassiveEntity`.
- Active behavior is attached in the spawn switch of `sg_buildable.cpp`: Tesla → `Tesla_Think` (see "Tesla" in the gameplay rules), springboards → `HSpringboard_Touch`, spike trap → `SpikeTrap_Touch`.

### Adding a buildable

1. `src/shared/bg_public.h` — new value in `buildable_t`, before `BA_NUM_BUILDABLES`.
2. `src/shared/bg_misc.cpp` — `{ BA_X, "cmdname", "team_..._cmdname" }` in `bg_buildableNameList`.
3. `src/sgame/sg_buildable.cpp` — spawn case (`BUILDABLE_ENTITY_CREATE(...)`) and, for humans, the removal precedence list.
4. `unvanquished_src.dpkdir/configs/buildables/<name>.attr.cfg` and `.model.cfg`, model under `models/buildables/<name>/`, `sound/buildables/<name>/sound.cfg`.
5. `package_mod.py` — add the name to `BUILDABLES`; `ui/lua/buildmenu.lua` — add the `cmdName` to a category; `tools/make_buildable_icons.py` — add an icon.
6. `src/cgame/cg_main.cpp` — range marker bitmasks only for real support/defense structures (of the decorations, only `BA_H_CRATE` is in `buildables_human`/`buildables_support`).

### Model and animation rules

- **zOffset:** RCZ models have their base at Z=0 → `zOffset 0`. The crate model is centered on Z=0 → `zOffset 20` (half height). Check the MD3 geometry origin before setting it.
- **`animation.cfg`:** exactly 16 entries (`BANIM_IDLE1` … `BANIM_DESTROYED_UNPOWERED`), each `firstFrame numFrames loopFrames fps`. The old Tremulous/RCZ 14-entry format causes a parse error. **`sound.cfg`:** 16 entries of `enabled looped`.
- **Only idle and destroyed entries loop.** `loopFrames` is 0 or equal to `numFrames`; it must be 0 on the one-shot entries (POWERDOWN, POWERUP, ATTACK, SPAWN, PAIN, DESTROY): a looping one-shot never ends, so the client never goes back to the idle animation. A negative `numFrames` plays the frames backwards.
- **Tesla (`tesla.md3`, 35 frames):** 0-7 the head rises, 7-30 spark loop around the ball (frame 31 = frame 7), 32 ball without spark, 33 big arc (ATTACK1), 34 rubble. IDLE1 is `7 24 24 15`, CONSTRUCT `0 8 0 10`.
- **Growth animations:** several alien models go from frame 0 (seed, invisible) to a fully grown last frame. `BANIM_IDLE1` must point at the grown frame and `BANIM_CONSTRUCT` animate from 0:

| Buildable | Frames | BANIM_IDLE1 | BANIM_CONSTRUCT |
|-----------|--------|-------------|-----------------|
| rock      | 2      | `1 1 1 10`  | `0 2 0 2`       |
| flower    | 3      | `2 1 1 10`  | `0 3 0 3`       |
| tree      | 23     | `22 1 1 10` | `0 23 0 5`      |

  The MD3 frame count is the little-endian int32 at offset 76.
- **Grass and bush:** custom Blender models (sources `.blend` kept outside the repo, exported to `.md3` + `.tga`), 54 frames each: 0-15 staged growth, 16-31 wind loop (IDLE1 `16 16 16 8` for grass, `16 16 16 4` for bush), 32-45 rustle (ATTACK1/PAIN), 46-53 lies down (DESTROY), 53 dead. `zOffset` 17 (grass) and 15 (bush). The growth does not follow the server's one-shot BANIM_CONSTRUCT: the client maps the build progress (`es->time` + build time) onto the CONSTRUCT frame range read from animation.cfg. An animation.cfg exported next to a .blend may use the old 14-entry format: convert it before copying.
- **Grass and bush have no collision:** `G_IsNoCollideDecor()` (`sg_buildable.cpp`) gives `BA_A_GRASS` and `BA_A_BUSH` `r.contents = CUSTOM_CONTENTS_NOCOLLIDE_BUILDABLE` (`BIT(9)`, `src/sgame/CustomSurfaceFlags.h`), so players, bullets and bots pass through; only the deconstruct trace (`G_GetDeconstructibleBuildable`) hits them. They are skipped as stacking supports in `G_CanBuild`, `SpawnBuildable`, `CG_StackGhostLikeServer` and `CG_BuildSolidList`.
- **Grass and bush client effects** (`cg_buildable.cpp`, `cg_weapons.cpp`): a living player moving inside one plays ATTACK1 client-side (rustle); a local alien inside sees it through the translucent `bush_inside` / `grass_inside` shaders; a bullet crossing one emits `particles/buildables/decor/{bush_leaves,grass_blades}` (`scripts/decor.particle`, sprites in `gfx/decor/`), for shotgun pellets and the hitscan weapons listed in `CG_IsHitscanWeapon()` (aim axis only: the client does not know the spread).

## Gameplay rules in code

- **Build points:** `g_BPInitialBudget`, `g_BPInitialBudgetHumans`, `g_BPInitialBudgetAliens`, `g_BPBudgetPerMiner` and the recovery half-life are reset to their code defaults at every map load (`sg_spawn.cpp`, "BP cvars are controlled by the mod"). A value set in `server.cfg` or the console lasts only until the next map. Default initial budget: `DEFAULT_BP_INITIAL_BUDGET` (100) in `src/shared/bg_gameplay.cpp`.
- **Tesla:** zaps every alien in line of sight within 300u twice per second (`Tesla_Think`, `sg_buildable.cpp`); kills are logged as `MOD_REACTOR`. Damage per zap at point blank comes from `Tesla_ZapDamage()` by class (dretch 30, granger and mantis 25, marauder 10, goon 6, tyrant 5, unknown class 25) and falls to 30% at the edge of the range. Every alien hit gets `SS2_TESLASLOW`: speed ×`TESLA_SLOW_MOD` (0.7) in `PM_CmdScale`, cleared `TESLA_SLOW_TIME` (1 s) after the last zap in `ClientThink_real`. Cost: 10 BP.
- **Sudden death:** no building after 20 minutes of match time (`level.suddenDeathTime`, `sg_main.cpp`; `G_CanBuild` returns `IBE_TIMELIMIT`). The server command `extend_suddendeath <minutes>` pushes it back.

## Data files

`unvanquished_src.dpkdir/` is the source of truth for the mod's data (tracked in git). `pkg/unvanquished_src.dpkdir/` is an upstream duplicate used only by `tools/translation/*.sh`; it is not part of the package.

- **`DEPS`** must name the base game version the mod is built against (`unvanquished 0.56.1`, written by `package_mod.py`). A wrong or extra entry either leaves the mod unloaded ("Missing dependency") or breaks audio at startup ("Couldn't load the default resource for N5Audio6SampleE"). Never add `res-tremulous` to it.
- Never modify or redistribute the official `unvanquished_*.dpk`: players then loop on downloads.

### Textures

- **Shader redirect** for models referencing `.jpg`/`.tga` when only `.crn` exists, in `scripts/buildables.shader` (listed in `scripts/shaderlist.txt`); the redirect keeps the **same base path** (cross-directory redirects fail silently):
  ```
  textures/X.jpg { { map textures/X   rgbGen lightingDiffuse } }
  ```
- CRN files live in the dpkdir at the path `map` points to; they were extracted from `res-tremulous_1.2.3.dpk` with Python `zipfile`. Many CRN files in that pak are corrupted (a few bytes): check sizes after extraction (a valid CRN is several KB). `karith/metal_panels.crn` and `niveus/blackwall.crn` were replaced with `niveus/metal_panels` and `niveus/base_flat_dark` content.
- `res-tremulous_1.2.3.dpk`'s `tremulous_compat.shader` defines aliases without extension; ours use the extension, so the keys do not collide.
- **Transparent textures** (TGA with alpha: grass, tree leaves) need `cull none` and a stage-level `alphaFunc GE128`, otherwise one side is invisible and alpha renders white.

### Build menu

The circular menus were replaced by a centered panel shared by both teams.

- `ui/human_build.rml`, `ui/alien_build.rml` — thin skeletons; document ids stay `human_build` / `alien_build` (referenced by `ui/rocket.txt` and `circlemenu_documents` in `util.lua`).
- `ui/lua/buildmenu.lua` — shared logic and the category tables per team (`BM_TEAMS`); per-document state in the global `BuildMenu_State` (the script runs once per document in the same Lua state).
- `ui/shared/buildmenu.rcss` — shared stylesheet, team accent through `body.human` / `body.alien`. No flexbox (RmlUi warns on nested flexboxes).
- `src/cgame/cg_rocket_datasource.cpp` — rows carry `unlockThreshold`, `momentum` (`PERS_MOMENTUM / 10`), `budgetAvailable`, `budgetTotal`; `availability` is `available | expensive | locked | disabled`.
- Categories hold at most 10 items (keys 1-9, 0); empty tabs are hidden; an unknown `cmdName` lands in the last tab. Exact `cmdName`s come from `bg_buildableNameList` (`acid_tube`, not `acidtube`; `bridge` is an alien buildable).
- Digit key or click builds when `availability == "available"`, Tab cycles categories, arrows + Enter build the highlighted item, Esc / right-click close.
- Dynamic strings are English constants in `buildmenu.lua`; static strings use `<translate>`.
- After any change to these files: `python -I tools/check_buildmenu.py`.

### Icons

Custom icons follow the base game style: white flat silhouette on a transparent background, 150×150 grey+alpha PNG. They are generated by `tools/make_buildable_icons.py [out_dir]` (one function per buildable, listed in `ICONS`). `attr.cfg` icon paths have no extension and the renderer tries `webp, png, tga, jpg` in that order, so a `.jpg`/`.tga` next to a `.png` of the same name wins over it: keep one file per icon. Old icons are kept in `tools/legacy_icons/` (not packaged).

## Known bugs fixed (do not reintroduce)

- **`/pubkey_identify` crash** (also upstream): `Cmd_Pubkey_Identify_f` read `pers.admin` of an unregistered player (null). The `!admin` test comes first in the condition.
- **Tesla crash when an alien leaves**: `Tesla_Think` hit a disconnected client slot (see "Client slots after a disconnect"). It now iterates with `ForEntities<AlienClassComponent>`, which never visits such slots.
- **`tr3` uninitialized** in `G_CanBuild()` caused random `IBE_NOROOM`; removed.
- **`BG_PositionBuildableRelativeToPlayer` called twice** in `G_CanBuild()`; duplicate removed.
- **Ghost invisible when stacked**: missing MD5 skeleton (`trap_R_BuildSkeleton()` + `CG_TransformSkeleton()`).
- **Ghost too high**: `bmc->zOffset` applied before `CG_StackGhostLikeServer()`.
- **`CG_DistanceToBase()` undefined**: implemented as a mirror of `G_DistanceToBase()`.
- **`overlaps=0` in the client stacking loop**: iterate `cg_entities[0..MAX_GENTITIES)`, not `cg.snap->entities`.
- **Crate half-buried / buildables floating**: wrong `zOffset` (see model rules).
- **Crate icon showing a drill**: the icon path pointed at a 3D shader; icons must be 2D images in `icons/`.
- **Alien plants invisible after construction**: `BANIM_IDLE1` on the seed frame.
- **Grass white or one-sided**: missing `cull none` / `alphaFunc GE128`.
- **Container top / plank / bridge front without texture**: corrupted or missing CRN files (see Textures).
- **Tesla spark frozen around the ball**: `animation.cfg` held IDLE1 on one frame (14) and made every one-shot entry loop (see the Tesla frame map in the model rules).

## Ideas not done yet

- The second stage of the `tesla_main` shader uses `models/tremulous/buildables/overmind/ref2`, which is in the dpkdir but not in `package_mod.py`, nor in the base game paks: the reflection is missing in game.
- Other `animation.cfg` files (bush, grass, rock, flower, tree) still have looping one-shot entries (POWERDOWN, POWERUP, SPAWN, sometimes PAIN); harmless while those entries show the idle loop or frame.
- The client stacking loop over all `MAX_GENTITIES` entries may be heavy.
- Stacking on sloped surfaces (`tr.plane.normal` not vertical) and 3+ levels are untested.
- Merge upstream 0.56.2 (66 commits, 120 files since 0.56.1).

## Submodule policy

Do not commit submodule pointer changes in pull requests. When a feature spans several repositories, submodule updates are committed after all the relevant PRs are merged.
