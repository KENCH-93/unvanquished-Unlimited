#!/bin/bash
# Met en ligne build/mod-anarchy_<version>.dpk sur le serveur public.
#
#   1. envoie le paquet dans le dépôt du serveur (/srv/unvanquished/depot)
#   2. vérifie qu'il est arrivé intact (empreinte sha256 identique des deux côtés)
#   3. lance "sudo unv-publier <version>" sur le serveur : contrôle du paquet,
#      archivage de l'ancienne version, message aux joueurs, attente de 30 s,
#      redémarrage du serveur de jeu
#
# Usage : tools/deploy-mx.sh <version>
# Hôte SSH : alias "mx" de ~/.ssh/config (UNV_DEPLOY_HOST pour en changer)
#
# À faire AVANT : python3 package_mod.py <version> && tools/test-local.sh <version>
set -euo pipefail

VERSION=${1:?"usage : tools/deploy-mx.sh <version>"}
[[ $VERSION =~ ^[0-9]+(\.[0-9]+)*$ ]] || { echo "Version invalide : '$VERSION'"; exit 2; }
HOST=${UNV_DEPLOY_HOST:-mx}
REPO=$(cd "$(dirname "$0")/.." && pwd)
NAME=mod-anarchy_$VERSION.dpk
DPK=$REPO/build/$NAME

[ -f "$DPK" ] || { echo "Paquet absent : $DPK (lance d'abord : python3 package_mod.py $VERSION)"; exit 2; }
local_sum=$(sha256sum "$DPK" | cut -d' ' -f1)
echo "Paquet  : $NAME ($(du -h "$DPK" | cut -f1)), sha256 $local_sum"

read -r -p "Mettre en ligne $NAME sur '$HOST' ? Les joueurs seront déconnectés environ 1 minute. [o/N] " ok
[[ $ok == [oO] ]] || { echo "Annulé."; exit 1; }

echo "== Envoi vers $HOST"
scp -q "$DPK" "$HOST:/srv/unvanquished/depot/$NAME"
remote_sum=$(ssh "$HOST" sha256sum "/srv/unvanquished/depot/$NAME" | cut -d' ' -f1)
if [ "$remote_sum" != "$local_sum" ]; then
    echo "ERREUR : le fichier reçu est différent ($remote_sum) : mise en ligne annulée"
    exit 1
fi
echo "   reçu intact (sha256 identique)"

echo "== Mise en ligne sur $HOST"
ssh -t "$HOST" sudo /usr/local/sbin/unv-publier "$VERSION"
