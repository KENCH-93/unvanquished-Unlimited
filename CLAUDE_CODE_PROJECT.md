# Unvanquished Mod — Ghost Stacking Project

## Context du projet

Ce document est un résumé technique complet du projet de mod C++ pour le jeu **Unvanquished** (moteur Daemon, fork Quake/idTech3). L'objectif est de permettre l'**empilement (stacking) des structures buildables** : les joueurs peuvent poser des bâtiments les uns sur les autres, et le **ghost de prévisualisation** reflète correctement cette position.

Le projet est développé avec **Visual Studio** (IDE) + **CMake/MinGW** (compilation) sur Windows.

---

## Historique du projet

### 1. Objectif initial

Le but était d'intégrer un système de stacking des structures inspiré du projet Cuboid / experiments, permettant de poser des buildables les uns sur les autres, en supprimant certaines restrictions du moteur et en modifiant la logique de placement tout en conservant la compatibilité avec le gameplay existant.

### 2. Mise en place du mod

Un mod séparé `unvanquished-buildable-stacking-mod` a été créé et publié sur GitHub. Le code n'est pas encore nettoyé, c'est une première implémentation par un débutant dans ce codebase.

### 3. Récupération du code expérimental

Des devs du Discord ont fourni plusieurs commits à étudier :
- `5f162e49380c85d5931f68eb723d0907e3c63b0c`
- `69fcd132893296d6e9ef28d8e032c04aadd04287`
- `9ac0b824869734765fa142c887a5114e134ef7db`

Ces commits contenaient des modifications du système de buildables, de la gestion de collision et de la logique de stacking.

### 4. Fichiers touchés lors de l'intégration initiale

**Gameplay partagé :** `bg_gameplay.cpp`, `bg_misc.cpp` (déclaration des buildables et propriétés)

**Serveur :** `sg_buildable.cpp`, `sg_spawn_shared.cpp`, `sg_cmds.cpp`, `Beacon.cpp` (validation de construction, spawn, logique serveur)

**Client :** `cg_buildable.cpp`, `cg_beacon.cpp`, `cg_draw.cpp` (affichage, HUD, interactions visuelles)

### 5. Compilation initiale

Compilé avec Visual Studio : `cmake .. -G "Visual Studio 17 2022" -A x64`. Binaires générés : `cgame-native-dll.dll` et `sgame-native-dll.dll`, copiés dans `C:\Users\Loann\Desktop\unvanquished_0.55.5`.

### 6. Premier problème majeur

En jeu, toutes les constructions étaient refusées ("Vous ne pouvez pas construire cette structure"). Le vanilla fonctionnait, le problème venait du code modifié. La cause identifiée : `G_CanBuild()` dans `sg_buildable.cpp` refusait toutes les constructions.

### 7. Résolution complète (session actuelle)

La session actuelle a résolu tous les problèmes restants. Voir les sections suivantes pour le détail technique complet.

---

## Architecture du jeu

### Séparation client/serveur

Le code est divisé en deux modules indépendants :

| Module | Dossier | Rôle | Fichier principal modifié |
|--------|---------|------|--------------------------|
| **sgame** (serveur) | `src/sgame/` | Logique de jeu, validation du placement, règles | `sg_buildable.cpp` |
| **cgame** (client) | `src/cgame/` | Affichage, ghost de prévisualisation, rendu | `cg_buildable.cpp` |
| **shared** | `src/shared/` | Code partagé (bounding boxes, positionnement) | `bg_misc.cpp`, `bg_pmove.cpp` |

### Formats de compilation

| Format | Extension | Usage | Chargement |
|--------|-----------|-------|-----------|
| **NaCl/nexe** | `.nexe` | Production (serveur public) | Automatique via `.dpk` |
| **DLL native** | `*-native-dll.dll` | Développement/debug | Manuel avec `vm.*.type 3` |

### Chargement des modules

- Le jeu charge par défaut les `.nexe` depuis les fichiers `.dpk` (archives ZIP renommées)
- Pour forcer le chargement des DLL natives : `+set vm.cgame.type 3 +set vm.sgame.type 3 +devmap <map>`
- Les DLL natives doivent être copiées dans le dossier d'installation du jeu (ex: `C:\Users\Loann\Desktop\unvanquished_0.55.5\`)
- `devmap` est nécessaire car `vm.*.type` est cheat-protected

---

## Fonctions clés modifiées

### Côté serveur (`sg_buildable.cpp`)

#### `G_CanBuild()` — Validation du placement (ligne ~1211)

C'est la fonction principale qui décide si un buildable peut être placé. Elle retourne un `itemBuildError_t` (`IBE_NONE` si OK).

**Modifications apportées :**
- Ajout d'un système de stacking par **trace-based detection** (`startsolid`)
- Suppression du `BG_PositionBuildableRelativeToPlayer` dupliqué (était appelé 2 fois)
- Suppression du `trap_Trace` dupliqué pour `tr2`
- **Suppression de `tr3`** qui était déclaré mais **jamais initialisé** (bug majeur causant `IBE_NOROOM` aléatoire)
- Le check `tr2` ne bloque que sur `ENTITYNUM_WORLD` (murs/sol), pas sur les autres buildables

**Logique de stacking serveur :**
```
1. BG_PositionBuildableRelativeToPlayer() — position de base via trace
2. Trace avec bounding box pour détecter startsolid
3. Si startsolid → on est dans un buildable existant
4. Itérer tous les gentity_t buildables
5. Vérifier overlap XY (bounding box strict + fallback distance horizontale)
6. Trouver le sommet le plus haut (bestTopZ)
7. Repositionner : entity_origin[2] = bestTopZ - mins[2]
```

### Côté client (`cg_buildable.cpp`)

#### `CG_StackGhostLikeServer()` — Stacking du ghost (ligne ~1132)

Miroir de la logique serveur, adaptée au client.

**Différences avec le serveur :**
- Utilise `cg_entities[]` avec `cent->valid` au lieu de `g_entities[]` avec `other->inuse`
- Utilise `CG_Trace` au lieu de `trap_Trace`
- Utilise `cg.predictedPlayerState.clientNum` comme entité à ignorer

#### `CG_GhostBuildable()` — Rendu du ghost (ligne ~2489)

**Modifications apportées :**
- Stacking appelé **avant** le `zOffset` (sinon le ghost est trop haut)
- Suppression du check `clipped` local (toujours `true` à cause du buildable en dessous)
- Couleur basée uniquement sur le `reason` du serveur (`IBE_NONE` = vert, sinon rouge)
- Ajout de l'initialisation du **skeleton MD5** avec `CG_TransformSkeleton` (sans ça le modèle est invisible)
- Suppression de `RF_DEPTHHACK` du `renderfx`

**Ordre des opérations (CRITIQUE) :**
```
1. BG_PositionBuildableRelativeToPlayer() — position de base
2. CG_PositionAndOrientateBuildable() — orientation + position dans ent.origin
3. CG_StackGhostLikeServer() — repositionnement vertical
4. VectorMA(zOffset) — offset du modèle APRÈS le stacking
5. Scale + rotation du modèle
6. trap_R_BuildSkeleton() + CG_TransformSkeleton() — skeleton pour rendu MD5
7. trap_R_AddRefEntityToScene() — ajout à la scène
```

#### `CG_DistanceToBase()` — Fonction manquante ajoutée

Déclarée dans `cg_local.h` mais jamais définie. Implémentée en miroir de `G_DistanceToBase()` côté serveur :
```cpp
float CG_DistanceToBase() {
    const centity_t* main = CG_LookupMainBuildable();
    if (main) return Distance(cg.predictedPlayerState.origin, main->lerpOrigin);
    return 1E+37;
}
```

---

## Bugs identifiés et résolus

### Bug 1 : `tr3` non initialisé (CRITIQUE)
- **Fichier** : `sg_buildable.cpp`, `G_CanBuild()`
- **Symptôme** : `IBE_NOROOM` aléatoire, placement refusé de façon intermittente
- **Cause** : `trace_t tr3` déclaré mais jamais initialisé par un `trap_Trace`, contenait des données aléatoires de la pile
- **Fix** : Suppression complète du bloc `tr3`

### Bug 2 : Ghost invisible après stacking
- **Fichier** : `cg_buildable.cpp`, `CG_GhostBuildable()`
- **Symptôme** : Le ghost disparaît complètement quand stacké
- **Cause** : Les modèles buildables sont en format MD5/IQM et nécessitent un skeleton pour être rendus. `CG_GhostBuildable` n'initialisait pas de skeleton.
- **Fix** : Ajout de `trap_R_BuildSkeleton()` + `CG_TransformSkeleton()` avant le rendu

### Bug 3 : Ghost trop haut
- **Fichier** : `cg_buildable.cpp`, `CG_GhostBuildable()`
- **Symptôme** : Le ghost se positionne trop haut au-dessus de la structure
- **Cause** : `bmc->zOffset` était appliqué AVANT le stacking, biaisant le calcul de `ourBottomZ`
- **Fix** : Déplacer `VectorMA(ent.origin, bmc->zOffset, ...)` APRÈS `CG_StackGhostLikeServer()`

### Bug 4 : Ghost toujours rouge/clippé
- **Fichier** : `cg_buildable.cpp`, `CG_GhostBuildable()`
- **Symptôme** : Le ghost est toujours rouge même quand le serveur accepte le placement
- **Cause** : Le check `clipped` faisait un trace à la position du ghost et détectait toujours le buildable en dessous comme collision
- **Fix** : Suppression du check `clipped`, couleur basée uniquement sur `reason` du serveur

### Bug 5 : `CG_DistanceToBase()` undefined
- **Fichier** : `cg_local.h` (déclaration), `cg_buildable.cpp` (définition manquante)
- **Symptôme** : Erreur de linkage `undefined reference to CG_DistanceToBase()`
- **Cause** : Fonction déclarée dans le header mais jamais implémentée côté client
- **Fix** : Implémentation miroir de la version serveur `G_DistanceToBase()`

### Bug 6 : `BG_PositionBuildableRelativeToPlayer` appelé 2 fois
- **Fichier** : `sg_buildable.cpp`, `G_CanBuild()`
- **Symptôme** : Bugs subtils de positionnement
- **Cause** : Copier-coller, la fonction était appelée à la ligne 1228 ET 1231
- **Fix** : Suppression du doublon

### Bug 7 : XY overlap non détecté (overlaps=0)
- **Fichier** : `cg_buildable.cpp`, ancien `CG_StackGhostLikeServer`
- **Symptôme** : `overlaps=0` dans les logs malgré la présence de buildables
- **Cause** : `cg.snap->entities` ne contenait pas toutes les entités ; itérer sur `cg_entities[]` avec `MAX_GENTITIES` résout le problème
- **Fix** : Remplacement de `for (entityState_t &es : cg.snap->entities)` par `for (int i = 0; i < MAX_GENTITIES; i++)`

### Bug 8 : Construction initialement bloquée pour tous les buildables
- **Fichier** : `sg_buildable.cpp`, `G_CanBuild()`
- **Symptôme** : "Vous ne pouvez pas construire cette structure" pour tous les buildables
- **Cause** : L'intégration initiale des commits expérimentaux avait cassé la logique de `G_CanBuild()`. Plusieurs conditions de validation étaient mal configurées.
- **Fix** : Réécriture progressive de `G_CanBuild()` avec la nouvelle logique de stacking

---

## Approche alternative identifiée

Un commit externe ([codeberg.org/unvmods](https://codeberg.org/unvmods/Unvanquished/commit/d0c889b1a4ac89387ea007cfad46718e55010c68)) propose une approche plus simple :
- **Commenter `SetBuildableLinkState(false/true)`** — les buildables restent solides pendant le trace, le ghost se pose naturellement dessus
- **Changer `MASK_DEADSOLID` en `MASK_ALL`** dans `BG_PositionBuildableRelativeToPlayer`
- **Commenter le check `tr1.entityNum != ENTITYNUM_WORLD`** — permet de construire sur des buildables

Cette approche est plus élégante mais moins précise pour le positionnement vertical. Les deux approches peuvent être combinées.

---

## Structure des fichiers du projet

```
C:\dev\Unvanquished\
├── src\
│   ├── cgame\
│   │   ├── cg_buildable.cpp    ← Ghost + stacking client
│   │   ├── cg_local.h          ← Déclarations (buildableInfo_t, etc.)
│   │   └── cg_ents.cpp         ← Gestion des entités client
│   ├── sgame\
│   │   ├── sg_buildable.cpp    ← Placement + stacking serveur
│   │   ├── sg_cmds.cpp         ← Commandes joueur
│   │   ├── sg_spawn_shared.cpp ← Spawn des structures
│   │   └── Beacon.cpp          ← Système de beacons
│   └── shared\
│       ├── bg_gameplay.cpp     ← Propriétés des buildables
│       ├── bg_misc.cpp         ← BG_BuildableBoundingBox, etc.
│       └── bg_public.h         ← Définitions partagées
├── build\                      ← Dossier de compilation
│   ├── cgame-native-dll.dll
│   ├── sgame-native-dll.dll
│   ├── cgame-amd64.nexe
│   ├── sgame-amd64.nexe
│   └── home\                   ← Homepath serveur
│       └── pkg\                ← DPK du mod
└── daemon\                     ← Moteur Daemon (sous-module)
```

---

## Workflow de développement

### Compilation rapide (développement)
```bash
cd /c/dev/Unvanquished/build
make -j4 cgame-native-dll    # Client seulement
make -j4 sgame-native-dll    # Serveur seulement
```

### Compilation nexe (production)
```bash
make -j1    # -j1 car NaCl consomme beaucoup de RAM, -j4 peut crash le PC
```

### Test rapide avec DLL natives
```bash
cd /c/Users/Loann/Desktop/unvanquished_0.55.5
./daemon.exe +set vm.sgame.type 3 +set vm.cgame.type 3 +devmap atcshd
```

### Déploiement (script deploy.sh)
```bash
cd /c/Users/Loann/Desktop/mon_mod
bash deploy.sh
```

Le script :
1. Compile les nexe
2. Copie les nexe dans le dossier mod
3. Crée le dpk à partir du backup original + nouveaux nexe
4. Déploie dans les 3 dossiers pkg (basepath, homepath client, homepath serveur)

### Packaging du mod

Le mod est distribué comme un **dpk séparé** (`mod-anarchy_0.1.dpk`) contenant :
- `cgame-amd64.nexe` (client modifié)
- `sgame-amd64.nexe` (serveur modifié)
- `DEPS` (fichier de dépendances contenant : `unvanquished 0.55.5`)

Chargé via `-set fs_extrapaks mod-anarchy` dans la ligne de commande serveur.

**IMPORTANT : NE JAMAIS modifier le `unvanquished_0.55.5.dpk` original** — cela cause des boucles de téléchargement infinies pour les joueurs qui se connectent.

---

## Configuration serveur

### Chemins importants

| Chemin | Rôle |
|--------|------|
| `C:\Users\Loann\Desktop\unvanquished_0.55.5\` | fs_basepath — installation du jeu, binaires |
| `C:\dev\Unvanquished\build\home\` | fs_homepath serveur — configs, pkg |
| `C:\UnvClientHome\` | Homepath client |
| `C:\Users\Loann\Documents\My Games\Unvanquished\` | Homepath par défaut du jeu |
| `C:\Users\Loann\Desktop\unvanquished_0.55.5\server.cfg` | Config serveur (dans basepath) |
| `C:\Users\Loann\Documents\My Games\Unvanquished\game\admin.dat` | Fichier admin |

**Attention :** Le jeu cherche les configs dans plusieurs endroits. Le `server.cfg` effectivement chargé est dans le **basepath** (`C:\Users\Loann\Desktop\unvanquished_0.55.5\server.cfg`), mais certaines valeurs peuvent être écrasées par des configs dans le homepath par défaut (`Documents\My Games\Unvanquished\config\server.cfg`).

### Lancement du serveur (batch)
```bat
@echo off

rem Lancer le serveur HTTP pour les downloads du mod
start "Unv HTTP Mod" cmd /k "cd /d C:\Users\Loann\Desktop\mon_mod\modpack && python -m http.server 80 --bind 0.0.0.0"

timeout /t 2 /nobreak >nul

rem Lancer le serveur Unvanquished moddé
cd /d "C:\dev\Unvanquished\build"
daemonded.exe ^
 +set dedicated 2 ^
 +set fs_basepath "C:\Users\Loann\Desktop\unvanquished_0.55.5" ^
 +set fs_homepath "C:\dev\Unvanquished\build\home" ^
 +set fs_extrapaks "mod-anarchy" ^
 +set sv_wwwBaseURL "90.25.252.95" ^
 +set sv_wwwDownload 1 ^
 +set sv_wwwFallbackURL "" ^
 +exec server.cfg

pause
```

### Téléchargement HTTP du mod

Un serveur HTTP Python sert les fichiers du mod aux joueurs. Le dossier `C:\Users\Loann\Desktop\mon_mod\modpack` doit contenir :
- `mod-anarchy_0.1.dpk`
- `PAKSERVER` (fichier sans extension contenant `ALLOW_UNRESTRICTED_DOWNLOAD` avec retour à la ligne final)

Port 80/TCP doit être ouvert dans le pare-feu Windows et redirigé sur la box internet.

Config server.cfg correspondante :
```
set sv_allowDownload "1"
set sv_dl_maxRate "1000"
set sv_wwwBaseURL "90.25.252.95"
set sv_wwwDownload "1"
set sv_wwwFallbackURL ""
```

**Problème en cours :** Le client retombe parfois en téléchargement UDP au lieu du HTTP. Les pistes : vérifier que `sv_wwwBaseURL` n'est pas écrasé par un autre fichier de config, et le nom exact du fichier demandé par le client (qui peut inclure un hash comme `mod-anarchy_0.1_35022893.dpk`).

### Administration

- Mot de passe rcon : `set rcon.server.password "xxx"` dans server.cfg
- Se connecter comme admin en jeu : `/set rcon.client.password "xxx"` puis `/rcon login xxx`
- Donner les droits admin depuis la console serveur : `setlevel NomJoueur 5`
- Le fichier `admin.dat` contient les admins avec leur GUID. Si un admin a un mauvais GUID, il faut éditer ce fichier manuellement.
- Pour supprimer un admin : `setlevel <numéro> 0` dans la console serveur, puis éditer `admin.dat` si nécessaire.

---

## Pistes d'amélioration futures

1. **Combiner avec l'approche SetBuildableLinkState** pour un stacking plus naturel
2. **Supprimer les Log::Notice de debug** une fois le développement stabilisé
3. **Passer à un vrai serveur HTTP** (nginx) au lieu de Python pour la production
4. **Tester le stacking multi-niveaux** (3+ buildables empilés)
5. **Vérifier le comportement avec tous les types de buildables** (aliens + humains)
6. **Optimiser la boucle `MAX_GENTITIES`** côté client (potentiellement lourd)
7. **Gérer le cas du stacking sur surfaces inclinées** (tr.plane.normal != up)
8. **Résoudre le problème de téléchargement HTTP** — le client retombe parfois en UDP au lieu d'utiliser le serveur HTTP custom
9. **Nettoyer le code** et publier une version propre sur GitHub
10. **Documenter l'API de stacking** pour que d'autres moddeurs puissent la réutiliser
