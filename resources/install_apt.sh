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

PYTHON=python3
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
    # pybose needs Python >= 3.10 (Debian 11 ships 3.9): install a standalone
    # Python 3.11 reserved to this plugin, with uv. The system Python is untouched.
    echo "*** $(python3 --version) est trop ancien : installation d'un Python 3.11 dédié au plugin ***"
    BOOT="$BASEDIR/uvboot"
    export UV_PYTHON_INSTALL_DIR="$BASEDIR/python"
    rm -rf "$BOOT" "$UV_PYTHON_INSTALL_DIR"
    python3 -m venv "$BOOT" || finish "échec" 1
    "$BOOT/bin/pip" install --upgrade pip
    "$BOOT/bin/pip" install uv || finish "échec" 1
    echo 45 > "$PROGRESS_FILE"
    "$BOOT/bin/uv" python install 3.11 || finish "échec" 1
    PYTHON="$("$BOOT/bin/uv" python find 3.11)"
    rm -rf "$BOOT"
    if [ -z "$PYTHON" ] || ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
        echo "ERREUR : impossible d'installer Python 3.11"
        finish "échec" 1
    fi
    echo "Python dédié : $PYTHON ($("$PYTHON" --version))"
    chown -R www-data:www-data "$UV_PYTHON_INSTALL_DIR" 2>/dev/null
fi

echo "*** Création de l'environnement Python ***"
rm -rf "$VENV"
"$PYTHON" -m venv "$VENV" || finish "échec" 1
echo 60 > "$PROGRESS_FILE"

"$VENV/bin/pip" install --upgrade pip
echo 70 > "$PROGRESS_FILE"
"$VENV/bin/pip" install -r "$BASEDIR/requirements.txt" || finish "échec" 1
echo 95 > "$PROGRESS_FILE"

chown -R www-data:www-data "$VENV" 2>/dev/null
echo 100 > "$PROGRESS_FILE"
finish "succès" 0
