#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
DESKTOP_DIR="${HOME}/.local/share/applications"
DESKTOP_FILE="${DESKTOP_DIR}/StorySplitter.desktop"

mkdir -p "${DESKTOP_DIR}"
chmod +x "${APP_DIR}/start.sh"

cat > "${DESKTOP_FILE}" <<EOF
[Desktop Entry]
Type=Application
Name=Story Splitter
Comment=Cortar vídeos em partes de 1 minuto para Stories do Instagram
Exec=python3 ${APP_DIR}/app.py
Icon=${APP_DIR}/icon.svg
Terminal=false
Categories=AudioVideo;Video;
EOF

chmod +x "${DESKTOP_FILE}"
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "${DESKTOP_DIR}" >/dev/null 2>&1 || true
fi

echo "Atalho instalado em: ${DESKTOP_FILE}"
