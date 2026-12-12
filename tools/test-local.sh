#!/bin/bash
# Test local d'une version du mod, AVANT de la mettre en ligne.
#
# Lance un serveur de test joignable seulement depuis ce PC (127.0.0.1) avec
# build/mod-anarchy_<version>.dpk, y connecte un client sans affichage
# (daemon-tty, joueur NON enregistré), tape des commandes de console,
# puis vérifie que le serveur a survécu.
#
# Usage : tools/test-local.sh <version> ["/commande 1" "/commande 2" ...]
#   sans commande : rejoue "/pubkey_identify a" (plantage corrigé en 0.5)
#
# Variables facultatives :
#   UNV_GAME_DIR : jeu officiel décompressé (défaut ~/Jeux/unvanquished_0.56.2)
#   UNV_TEST_DIR : dossier de travail du test (défaut ~/Jeux/test)
set -u

VERSION=${1:?"usage : tools/test-local.sh <version> [\"/commande\" ...]"}
shift
CMDS=("$@")
[ ${#CMDS[@]} -eq 0 ] && CMDS=("/pubkey_identify a")

REPO=$(cd "$(dirname "$0")/.." && pwd)
GAME=${UNV_GAME_DIR:-$HOME/Jeux/unvanquished_0.56.2}
T=${UNV_TEST_DIR:-$HOME/Jeux/test}
PORT=27961
DPK="$REPO/build/mod-anarchy_$VERSION.dpk"
SRV=unvtest-srv
CLI=unvtest-cli

die() { echo "ERREUR : $*" >&2; exit 2; }
[ -f "$DPK" ] || die "paquet absent : $DPK (lance d'abord : python3 package_mod.py $VERSION)"
[ -x "$GAME/daemonded" ] || die "jeu introuvable dans $GAME"

# --- Arrêter un éventuel test précédent -------------------------------------
stop_all() {
    tmux send-keys -t $CLI "/quit" Enter 2>/dev/null
    tmux send-keys -t $SRV "quit" Enter 2>/dev/null
    sleep 2
    tmux kill-session -t $CLI 2>/dev/null
    tmux kill-session -t $SRV 2>/dev/null
    # le moteur ignore parfois la fermeture de tmux : on termine ce qui reste
    pkill -f "$GAME/(daemonded|daemon-tty) -homepath $T/" 2>/dev/null
    sleep 1
    pkill -9 -f "$GAME/(daemonded|daemon-tty) -homepath $T/" 2>/dev/null
}
stop_all

# --- Paquets : le mod à tester + la base 0.56.0/0.56.1 dont il dépend --------
mkdir -p "$T/pkg" "$T/serveur" "$T/client"
rm -f "$T"/pkg/mod-anarchy_*.dpk
ln -s "$DPK" "$T/pkg/"
for base in unvanquished_0.56.0.dpk unvanquished_0.56.1.dpk; do
    [ -f "$T/pkg/$base" ] || curl -fsS -o "$T/pkg/$base" "http://dl.unvanquished.net/pkg/$base" \
        || die "téléchargement de $base impossible"
done

crashes_avant=$(ls "$T"/serveur/crashdump/*.dmp 2>/dev/null | wc -l)

# --- Serveur de test : 127.0.0.1 uniquement, non annoncé, sans bots ----------
echo "== Serveur de test (mod-anarchy_$VERSION, 127.0.0.1:$PORT)"
tmux new-session -d -s $SRV -x 200 -y 50 \
    "$GAME/daemonded -homepath $T/serveur -pakpath $T/pkg \
     -set net_ip 127.0.0.1 -set net_enabled 1 -set net_port $PORT \
     +set sv_networkScope 1 +set server.private 1 +set fs_extrapaks mod-anarchy \
     +set g_bot_defaultFill 0 +map plat23"

srv_log() { tmux capture-pane -p -S -3000 -t $SRV 2>/dev/null | sed -E 's/\^[0-9*]//g'; }
wait_for() {  # wait_for <motif> <secondes>
    for _ in $(seq 1 "$2"); do srv_log | grep -qaE "$1" && return 0; sleep 1; done
    return 1
}

wait_for "Loaded sgame VM module" 40 || { srv_log | tail -20; stop_all; die "le serveur n'a pas chargé le sgame du mod"; }
srv_log | grep -qa "Loading pak.*mod-anarchy_$VERSION" || { stop_all; die "le mod $VERSION n'a pas été chargé"; }
echo "   sgame du mod chargé"

# --- Client sans affichage, joueur non enregistré ----------------------------
echo "== Client de test (non enregistré)"
tmux new-session -d -s $CLI -x 200 -y 50 \
    "$GAME/daemon-tty -homepath $T/client -pakpath $T/pkg +set name Testeur +connect 127.0.0.1:$PORT"
wait_for "ClientBegin: 0" 60 || { stop_all; die "le client ne s'est pas connecté"; }
echo "   client connecté"

# --- Les commandes à tester --------------------------------------------------
for c in "${CMDS[@]}"; do
    echo "== Commande : $c"
    tmux send-keys -t $CLI "$c" Enter
    sleep 6
done

# --- Verdict -----------------------------------------------------------------
crashes_apres=$(ls "$T"/serveur/crashdump/*.dmp 2>/dev/null | wc -l)
if srv_log | grep -qaE "Server Shutdown|ShutdownGame" || [ "$crashes_apres" -gt "$crashes_avant" ]; then
    echo; echo "ÉCHEC : le serveur s'est arrêté (rapports de plantage : $crashes_avant -> $crashes_apres)"
    srv_log | grep -v '^\s*$' | tail -8
    stop_all
    exit 1
fi
echo; echo "OK : le serveur a survécu à ${#CMDS[@]} commande(s), aucun rapport de plantage."
stop_all
exit 0
