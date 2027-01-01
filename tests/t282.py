# t282.py
# [PACK282] "Usar en el movil": el menu y la ventana, el QR va a la puerta del movil (m/#codigo), y esa pagina: en Android abre la app
# con el codigo como dato aparte (y si no esta, vuelve y ofrece descargarla), y en el iPhone va a la pagina Mis widgets.
import sys, os, time, shutil, subprocess, tempfile, socket
D = sys.argv[1]
exec(open(D + '/head.py').read())


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def espera(s):
    t = time.monotonic()
    while time.monotonic() - t < s:
        app.processEvents()
        time.sleep(0.01)


mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
espera(0.5)
ok(wa.WEB_MOVIL_URL == 'https://enderhugin.github.io/widget-arena/m/', 'la puerta del movil: %s' % wa.WEB_MOVIL_URL)
ok(dict((c[0], c[1]) for c in wa.HOTKEY_COMMANDS)['ver_movil'] == 'Usar en el m\u00f3vil (QR)', 'el atajo se llama "Usar en el movil (QR)"')
src = open(D + '/widget_arena.py', encoding='utf-8').read()
ok(src.count('"Usar en el m\\u00f3vil..."') == 2 and 'Ver mis widgets en el m\\u00f3vil...' not in src, 'en los dos menus del icono: "Usar en el movil..."')

dlg = wa.VerEnMovilDialog(mgr, None)
link = mgr.disp_link()
cod = link.cfg['codigo']
ok(dlg.windowTitle() == 'Usar en el m\u00f3vil', 'la ventana se llama "Usar en el movil"')
ok(dlg.url == wa.WEB_MOVIL_URL + '#' + wa.disp_codigo_bonito(cod), 'el QR va a la puerta del movil con el codigo despues de "#": %s' % dlg.url)
ok(dlg.url_ver == wa.WEB_VER_URL + '#' + wa.disp_codigo_bonito(cod), 'y "Abrirla aqui", a la pagina: %s' % dlg.url_ver)
if shutil.which('zbarimg'):
    qp = tempfile.mktemp(suffix='.png')
    dlg.l_qr.pixmap().save(qp)
    leido = subprocess.run(['zbarimg', '-q', '--raw', qp], capture_output=True, text=True).stdout.strip()
    ok(leido == dlg.url, 'el QR se lee y es ese enlace')

# la puerta del movil (site/m/), en un navegador de verdad
R_ = os.environ.get('WA_REPO', '')
try:
    from playwright.sync_api import sync_playwright
except Exception:
    sync_playwright = None
if sync_playwright is not None and R_ and os.path.exists(os.path.join(R_, 'site', 'm', 'index.html')) and os.path.exists('/usr/bin/google-chrome'):
    sitio = tempfile.mkdtemp()
    shutil.copytree(os.path.join(R_, 'site'), os.path.join(sitio, 'widget-arena'))
    s_ = socket.socket(); s_.bind(('127.0.0.1', 0)); puerto = s_.getsockname()[1]; s_.close()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(puerto), '--bind', '127.0.0.1'], cwd=sitio, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    C = wa.disp_codigo_bonito(cod)
    M = 'http://127.0.0.1:%d/widget-arena/m/' % puerto
    AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
    IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            # Android: abre la app con el codigo como dato aparte; la direccion ya no lo lleva
            pg = b.new_context(user_agent=AND).new_page()
            pedidas = []
            pg.on('request', lambda r: pedidas.append(r.url))
            pg.goto(M + '#' + C)
            pg.wait_for_timeout(50)                  # antes de que intente abrir la app
            href = pg.get_attribute('#abrir', 'href')
            ok(href.startswith('intent://127.0.0.1:%d/widget-arena/ver/#Intent;scheme=https;package=io.github.enderhugin.widgetarena;' % puerto), 'Android: "Abrir en la app" es la app de Widget Arena')
            ok(('S.codigo=' + C + ';') in href, 'con el codigo como dato aparte')
            ok('S.browser_fallback_url=' + 'http%3A%2F%2F127.0.0.1%3A' + str(puerto) + '%2Fwidget-arena%2Fm%2F%23sinapp-' + C in href, 'y si no esta, vuelve aqui (#sinapp-...)')
            ok(pg.evaluate('location.hash') == '', 'el codigo ya no esta en la direccion')
            ok(not any(C in u for u in pedidas), 'el codigo no sale del movil en ninguna peticion')
            ok(pg.get_attribute('#bajar', 'href').startswith('../app/widget-arena.apk'), 'descargar: la app de Android')
            ok(pg.get_attribute('#web', 'href').endswith('/widget-arena/ver/#' + C), 'seguir en el navegador: la pagina con el codigo')
            # Android sin la app: Chrome vuelve con #sinapp-...: descargar va primero y no se intenta abrir otra vez
            pg2 = b.new_context(user_agent=AND).new_page()
            pg2.goto(M + '#sinapp-' + C)
            pg2.wait_for_timeout(600)
            ok('A\u00fan no tienes la app' in pg2.inner_text('#txt'), 'sin la app: "Aun no tienes la app..."')
            ok(pg2.evaluate("document.querySelector('.btn.prim').id") == 'bajar', 'y lo primero es descargarla')
            ok(pg2.url.startswith(M) and pg2.evaluate('location.hash') == '', 'se queda en la puerta, sin el codigo en la direccion')
            # iPhone (sin app): directo a la pagina, con el codigo
            pg3 = b.new_context(user_agent=IOS).new_page()
            pg3.goto(M + '#' + C)
            pg3.wait_for_timeout(800)
            ok('/widget-arena/ver/' in pg3.url, 'iPhone: va a la pagina Mis widgets')
            ok(pg3.evaluate("localStorage.getItem('wa-ver-codigo')") == '"%s"' % cod, 'ya con el codigo del grupo')
            b.close()
    finally:
        srv.terminate()
else:
    print('(sin playwright o sin site/m: la pagina no se prueba)')
print('FIN OK'); sys.stdout.flush(); os._exit(0)
