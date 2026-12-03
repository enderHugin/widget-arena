#!/usr/bin/env bash
# Monta la carpeta que se publica en GitHub Pages:  tools/build_site.sh <URL base del sitio> [carpeta de salida]
# Sustituye __BASE_URL__ / __VERSION__ en la pagina y en los instaladores y copia el programa a /dl.
set -euo pipefail
BASE="${1:?Uso: build_site.sh https://usuario.github.io/repositorio [salida]}"; BASE="${BASE%/}"
OUT="${2:-_site}"
REPO="${3:-https://github.com/${GITHUB_REPOSITORY:-OWNER/REPO}}"
cd "$(dirname "$0")/.."
VER="$(tr -d '[:space:]' < VERSION)"
PACK="$(sed -n 's/^APP_PACK[[:space:]]*=[[:space:]]*\([0-9][0-9]*\).*/\1/p' widget_arena.py | head -1)"
[ -n "$PACK" ] || { echo "widget_arena.py no define APP_PACK" >&2; exit 1; }
APPVER="$(sed -n 's/^APP_VERSION[[:space:]]*=[[:space:]]*"\([0-9.]*\)".*/\1/p' widget_arena.py | head -1)"
[ -z "$APPVER" ] || [ "$APPVER" = "$VER" ] || { echo "APP_VERSION ($APPVER) no coincide con VERSION ($VER)" >&2; exit 1; }
rm -rf "$OUT"; mkdir -p "$OUT/dl"
sub() { sed -e "s|__BASE_URL__|$BASE|g" -e "s|__VERSION__|$VER|g" -e "s|__PACK__|$PACK|g" -e "s|__REPO_URL__|$REPO|g" "$1"; }
sub site/index.html > "$OUT/index.html"
cp site/favicon.png "$OUT/favicon.png"
cp -r site/img "$OUT/img"
touch "$OUT/.nojekyll"
cp site/google*.html "$OUT/" 2>/dev/null || true      # archivo de verificacion de Google Search Console (no borrar: sin el se pierde la verificacion)
# sitemap.xml para Search Console (se envia a mano una vez: $BASE/sitemap.xml)
printf '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>%s/</loc><lastmod>%s</lastmod></url>\n</urlset>\n' "$BASE" "$(date -u +%Y-%m-%d)" > "$OUT/sitemap.xml"
cp widget_arena.py herramientas.py pyi_update.py VERSION "$OUT/dl/"     # pyi_update.py: actualizador comun de py-installer
# update.json: lo que lee el boton "Buscar actualizaciones" (numero de pack, huellas sha256 y novedades)
python3 - "$OUT" "$VER" <<'PYEOF'
import hashlib, json, os, re, sys
out, ver = sys.argv[1], sys.argv[2]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
m = re.search(r'^APP_PACK\s*=\s*(\d+)', open('widget_arena.py', encoding='utf-8').read(), re.M)
if not m:
    sys.exit('widget_arena.py no define APP_PACK')
notes = open('NOVEDADES.md', encoding='utf-8').read()[:4000] if os.path.exists('NOVEDADES.md') else ''
files = {n: {'sha256': sha(n), 'size': os.path.getsize(n)} for n in ('widget_arena.py', 'herramientas.py', 'pyi_update.py')}
with open(os.path.join(out, 'dl', 'update.json'), 'w', encoding='utf-8') as f:
    upd = re.search(r"^PYI_VERSION = '([^']+)'", open('pyi_update.py', encoding='utf-8').read(), re.M)   # version del actualizador comun
    json.dump({'pack': int(m.group(1)), 'version': ver, 'notes': notes, 'updater': upd.group(1) if upd else None,
               'files': files}, f, ensure_ascii=False, indent=2)
PYEOF
cp assets/icon.png assets/icon.ico assets/icon.icns "$OUT/dl/"
# notas de bienvenida y perfil de ejemplo (se copian en el primer arranque): defaults.zip con carpeta "defaults/" en la raiz
zip -qrX "$OUT/dl/defaults.zip" defaults
cp defaults/packs/*.wapack "$OUT/dl/" 2>/dev/null || true       # packs de ejemplo para descargar
# dl/packs.json: nombre, autor, version y licencia de cada pack de ejemplo (la pagina los muestra junto a la descarga)
python3 - "$OUT/dl" <<'PYEOF2'
import json, os, sys, zipfile
d, out = sys.argv[1], []
for f in sorted(os.listdir(d)):
    if f.endswith('.wapack'):
        try:
            with zipfile.ZipFile(os.path.join(d, f)) as z:
                m = json.loads(z.read('pack.json').decode('utf-8'))
            out.append({'file': f, 'name': m.get('name', ''), 'author': m.get('author', ''), 'version': m.get('version', ''), 'license': m.get('license', '')})
        except Exception as e:
            print('aviso: sin metadatos en', f, e, file=sys.stderr)
json.dump(out, open(os.path.join(d, 'packs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
PYEOF2
# fuentes libres (OFL): el programa las descarga solo desde aqui si no las encuentra (con su huella sha256 fijada en el codigo)
mkdir -p "$OUT/dl/fonts"; cp defaults/fonts/*.ttf defaults/fonts/OFL-*.txt "$OUT/dl/fonts/"
sub installers/install-windows.cmd | sed -e 's/\r$//' -e 's/$/\r/' > "$OUT/dl/install-windows.cmd"
# [PACK226] widgets de la tienda (cifrados y firmados: sin su codigo de compra no se abren): dl/tienda/<producto>.wawidget,
# el catalogo dl/tienda.json (lo lee "Canjear codigo") y un instalador por producto, dl/instalar-<producto>.cmd (pide el codigo)
python3 - "$OUT" "$BASE" <<'PYEOF3'
import hashlib, json, os, re, shutil, sys, zipfile
out, base = sys.argv[1], sys.argv[2]
src = 'site/tienda'
cat = {'v': 1, 'productos': {}}
inst = open(os.path.join(out, 'dl', 'install-windows.cmd'), 'rb').read().decode('utf-8')
for f in sorted(os.listdir(src)) if os.path.isdir(src) else []:
    if not f.endswith('.wawidget'):
        continue
    with zipfile.ZipFile(os.path.join(src, f)) as z:
        man = json.loads(z.read('tienda.json').decode('utf-8'))
    p = man['producto']
    if not re.match(r'^[a-z0-9]{1,32}$', p):
        sys.exit('producto con un nombre no valido para un instalador: %s' % p)
    os.makedirs(os.path.join(out, 'dl', 'tienda'), exist_ok=True)
    dst = os.path.join(out, 'dl', 'tienda', p + '.wawidget')
    shutil.copyfile(os.path.join(src, f), dst)
    data = open(dst, 'rb').read()
    nombre = re.sub(r"[^A-Za-z0-9 ._-]", '', man.get('nombre') or p) or p
    cmd = inst.replace("$Producto = ''", "$Producto = '%s'" % nombre, 1).replace("$Prefijo  = ''", "$Prefijo  = '%s'" % p.upper(), 1)
    cmd = cmd.replace('title Widget Arena - instalador', 'title Instalar %s (Widget Arena)' % nombre, 1)
    assert "$Producto = '%s'" % nombre in cmd and "$Prefijo  = '%s'" % p.upper() in cmd
    open(os.path.join(out, 'dl', 'instalar-%s.cmd' % p), 'wb').write(cmd.encode('utf-8'))
    cat['productos'][p] = {'nombre': man.get('nombre') or p, 'autor': man.get('autor', ''), 'tienda': man.get('url', ''),
                           'url': base + '/dl/tienda/' + p + '.wawidget', 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
                           'instalador': base + '/dl/instalar-%s.cmd' % p}
json.dump(cat, open(os.path.join(out, 'dl', 'tienda.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('tienda:', ', '.join(sorted(cat['productos'])) or '(nada)')
PYEOF3
sub installers/install-unix.sh > "$OUT/dl/install-linux.sh"
sub installers/install-unix.sh > "$OUT/dl/Widget Arena.command"
chmod +x "$OUT/dl/install-linux.sh" "$OUT/dl/Widget Arena.command"
( cd "$OUT/dl" && zip -qX install-macos.zip "Widget Arena.command" && rm "Widget Arena.command" )
echo "Sitio montado en $OUT (base $BASE, pack $PACK, version $VER)"
