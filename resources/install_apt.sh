#!/bin/bash
# Installs the Python virtual environment used by the boseSoundbar daemon.

PROGRESS_FILE=/tmp/jeedom/boseSoundbar/dependance
if [ -n "$1" ]; then
    PROGRESS_FILE=$1
fi
BASEDIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$BASEDIR/venv"

mkdir -p "$(dirname "$PROGRESS_FILE")"
touch "$PROGRESS_FILE"
echo 0 > "$PROGRESS_FILE"

finish() {
    rm -f "$PROGRESS_FILE"
    echo "*** Fin de l'installation des dépendances ($1) ***"
    exit "$2"
}

echo "*** Installation des paquets système ***"
apt-get update
echo 20 > "$PROGRESS_FILE"
apt-get install -y python3 python3-venv python3-pip
echo 40 > "$PROGRESS_FILE"

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
    echo "ERREUR : Python 3.10 ou plus récent est requis (Debian 12 ou plus). Version trouvée : $(python3 --version)"
    finish "échec" 1
fi

echo "*** Création de l'environnement Python ***"
rm -rf "$VENV"
python3 -m venv "$VENV" || finish "échec" 1
echo 60 > "$PROGRESS_FILE"

"$VENV/bin/pip" install --upgrade pip
echo 70 > "$PROGRESS_FILE"
"$VENV/bin/pip" install -r "$BASEDIR/requirements.txt" || finish "échec" 1
echo 95 > "$PROGRESS_FILE"

chown -R www-data:www-data "$VENV" 2>/dev/null
echo 100 > "$PROGRESS_FILE"
finish "succès" 0
