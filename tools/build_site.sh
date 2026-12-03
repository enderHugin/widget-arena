#!/usr/bin/env bash
# build_site.sh
# Monta en local el sitio que se publica en GitHub Pages:  tools/build_site.sh <URL base> [salida] [URL del repo]
# Los instaladores, update.json y la pagina los hace py-installer (py-installer.toml); lo demas, tools/site_extras.py.
# Necesita una copia de py-installer: PYI=/ruta/a/py-installer, o en _pyi o ../py-installer.
set -euo pipefail
BASE="${1:?Uso: build_site.sh https://usuario.github.io/repositorio [salida] [URL del repo]}"; BASE="${BASE%/}"
OUT="${2:-_site}"
REPO="${3:-https://github.com/${GITHUB_REPOSITORY:-enderHugin/widget-arena}}"
cd "$(dirname "$0")/.."
for d in "${PYI:-}" _pyi ../py-installer; do
  if [ -n "$d" ] && [ -f "$d/pyi.py" ]; then PYI="$d"; break; fi
done
[ -f "${PYI:-}/pyi.py" ] || { echo "Falta py-installer: git clone https://github.com/enderHugin/py-installer ../py-installer (o PYI=/ruta)" >&2; exit 1; }
python3 "$PYI/pyi.py" build --app . --base "$BASE" --out "$OUT" --repo "$REPO"
python3 tools/site_extras.py "$OUT" "$BASE"
echo "Sitio montado en $OUT (base $BASE)"
