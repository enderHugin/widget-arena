# site_extras.py
"""Lo propio de Widget Arena en el sitio publicado, despues de py-installer (que ya puso la pagina, los
instaladores, update.json y app.json):

    python3 tools/site_extras.py <carpeta del sitio> <URL base>

- dl/fonts/: fuentes libres (OFL). El programa las baja de aqui si no las encuentra (huella fijada en el codigo).
- dl/*.wapack y dl/packs.json: packs de ejemplo para descargar (la pagina los lista).
- dl/tienda/<producto>.wawidget y dl/tienda.json: widgets de la tienda (cifrados y firmados) y su catalogo,
  que lee "Canjear codigo" (y el aviso de versiones nuevas: version, y de tienda/<producto>.json, novedades y pack_minimo). Si hay un instalador con codigo para el producto ([[variant]] en
  py-installer.toml), el catalogo lo enlaza.
- dl/regalos/ y dl/sonidos/: el arbol de Navidad de regalo y los sonidos de Tim (de defaults/; su huella va en el programa).
- dl/instalar-widget-arena.desktop: el instalador de Linux para abrir con doble clic (sin escribir en una terminal):
  abre una terminal que descarga y ejecuta dl/install-linux.sh, y la deja abierta al terminar.
- sitemap.xml para Search Console."""
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# El Exec va entre comillas dobles sin $, `, \ ni " dentro (asi no hace falta escapar nada, ni para la especificacion de los
# .desktop ni para bash). bash <(...) y no "curl | bash": el instalador sigue leyendo del teclado (por si pide algo).
DESKTOP_LINUX = '''# instalar-widget-arena.desktop
[Desktop Entry]
Type=Application
Version=1.0
Name=Instalar Widget Arena
Name[en]=Install Widget Arena
Comment=Instala o actualiza Widget Arena para tu usuario
Comment[en]=Installs or updates Widget Arena for your user
Icon=system-software-install
Terminal=true
Exec=bash -c "if command -v curl >/dev/null 2>&1; then bash <(curl -fsSL {url}); elif command -v wget >/dev/null 2>&1; then bash <(wget -qO- {url}); else echo 'Hace falta curl o wget. Instala uno de los dos (por ejemplo: sudo apt install curl) y vuelve a abrir este archivo.'; fi; echo; read -r -p 'Pulsa Intro para cerrar esta ventana. ' _"
Categories=Utility;
'''


def main(out, base):
    base = base.rstrip('/')
    dl = os.path.join(out, 'dl')
    if not os.path.isfile(os.path.join(dl, 'app.json')):
        sys.exit('no hay %s: primero py-installer (pyi.py build)' % os.path.join(dl, 'app.json'))
    app = json.load(open(os.path.join(dl, 'app.json'), encoding='utf-8'))
    # fuentes
    fd = os.path.join(dl, 'fonts')
    os.makedirs(fd, exist_ok=True)
    for f in glob.glob(os.path.join(ROOT, 'defaults', 'fonts', '*.ttf')) + glob.glob(os.path.join(ROOT, 'defaults', 'fonts', 'OFL-*.txt')):
        shutil.copyfile(f, os.path.join(fd, os.path.basename(f)))
    # packs de ejemplo
    packs = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'defaults', 'packs', '*.wapack'))):
        shutil.copyfile(f, os.path.join(dl, os.path.basename(f)))
        try:
            with zipfile.ZipFile(f) as z:
                m = json.loads(z.read('pack.json').decode('utf-8'))
            packs.append({'file': os.path.basename(f), 'name': m.get('name', ''), 'author': m.get('author', ''),
                          'version': m.get('version', ''), 'license': m.get('license', '')})
        except Exception as e:
            print('aviso: sin metadatos en', f, e, file=sys.stderr)
    json.dump(packs, open(os.path.join(dl, 'packs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # personajes de regalo (el arbol) y sonidos de los personajes: para las instalaciones de antes, que no los llevan
    for d, ext in (('regalos', '.wawidget'), ('sonidos', '.wav')):
        os.makedirs(os.path.join(dl, d), exist_ok=True)
        for f in glob.glob(os.path.join(ROOT, 'defaults', d, '*' + ext)):
            shutil.copyfile(f, os.path.join(dl, d, os.path.basename(f)))
    # tienda
    cat = {'v': 1, 'productos': {}}
    variants = app.get('variants') or {}
    src = os.path.join(ROOT, 'tienda')
    for f in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        if not f.endswith('.wawidget'):
            continue
        with zipfile.ZipFile(os.path.join(src, f)) as z:
            man = json.loads(z.read('tienda.json').decode('utf-8'))
        p = man['producto']
        if not re.match(r'^[a-z0-9]{1,32}$', p):
            sys.exit('producto con un nombre no valido: %s' % p)
        os.makedirs(os.path.join(dl, 'tienda'), exist_ok=True)
        dst = os.path.join(dl, 'tienda', p + '.wawidget')
        shutil.copyfile(os.path.join(src, f), dst)
        data = open(dst, 'rb').read()
        item = {'nombre': man.get('nombre') or p, 'autor': man.get('autor', ''), 'tienda': man.get('url', ''),
                'url': base + '/dl/tienda/' + p + '.wawidget', 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
                'version': str(man.get('version') or '1')}
        side = os.path.join(src, p + '.json')          # [PACK229] novedades de esta version y el Widget Arena que necesita (pack_minimo)
        if os.path.isfile(side):
            extra = json.load(open(side, encoding='utf-8'))
            for k in ('novedades', 'pack_minimo'):
                if extra.get(k) not in (None, ''):
                    item[k] = extra[k]
        if variants.get(p):
            item['instalador'] = variants[p]
        cat['productos'][p] = item
    json.dump(cat, open(os.path.join(dl, 'tienda.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # instalador de Linux con doble clic
    url = base + '/dl/install-linux.sh'
    if not re.match(r'^https?://[A-Za-z0-9._~:/@+-]+$', url):          # (nada que haya que escapar en el Exec; ni %)
        sys.exit('la URL del instalador de Linux no se puede poner tal cual en el .desktop: %s' % url)
    with open(os.path.join(dl, 'instalar-widget-arena.desktop'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(DESKTOP_LINUX.replace('{url}', url))
    if os.path.isfile(os.path.join(dl, 'instalar-arbol.sh')):            # el mismo, para el arbol de regalo
        t = DESKTOP_LINUX.replace('{url}', base + '/dl/instalar-arbol.sh').replace('# instalar-widget-arena.desktop', '# instalar-arbol.desktop')
        t = t.replace('Name=Instalar Widget Arena', 'Name=Instalar el árbol de Navidad').replace('Name[en]=Install Widget Arena', 'Name[en]=Install the Christmas tree')
        t = t.replace('Comment=Instala o actualiza Widget Arena para tu usuario', 'Comment=Valivan te lo regala (con Widget Arena)').replace('Comment[en]=Installs or updates Widget Arena for your user', 'Comment[en]=A gift from Valivan (with Widget Arena)')
        with open(os.path.join(dl, 'instalar-arbol.desktop'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(t)
    # sitemap (se envia a mano una vez a Search Console: <base>/sitemap.xml)
    with open(os.path.join(out, 'sitemap.xml'), 'w', encoding='utf-8') as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                 '  <url><loc>%s/</loc><lastmod>%s</lastmod></url>\n</urlset>\n' % (base, datetime.date.today().isoformat()))
    print('extras: %d fuentes, %d packs, tienda: %s' % (len(glob.glob(os.path.join(fd, '*.ttf'))), len(packs),
                                                          ', '.join('%s%s' % (k, ' (con instalador)' if v.get('instalador') else '')
                                                                    for k, v in sorted(cat['productos'].items())) or '(nada)'))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
