# t247.py
# [PACK247] "Mis widgets" en el movil: la pagina site/ver/ y el QR de Widget Arena, de punta a punta, con un servidor de mensajes local
# (TCP para el programa, WebSocket para la pagina) y Chrome sin pantalla haciendo de movil:
# - el QR del programa se lee y lleva a la pagina con el codigo del grupo (despues de "#");
# - la pagina ve el ordenador, sus widgets y como se ve cada uno (aunque sea el unico equipo del grupo);
# - escribir en una nota desde la pagina cambia la nota de verdad (y la imagen de la pagina se pone al dia);
# - "Anadir otro dispositivo": QR y un codigo corto con el que otro ordenador se enlaza.
import sys, os, time, shutil, subprocess, tempfile, socket, threading, queue, re, json
D = sys.argv[1]
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(H)


def libre():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


tcp, wsp, web = libre(), libre(), libre()
os.environ['WA_DISP_SERVIDOR'] = '127.0.0.1:%d' % tcp
os.environ['WA_SINCRO_QUIETO'] = '0.6'
os.environ['WA_SINCRO_ESCANEO'] = '500'
os.environ['WA_WEB_VER'] = 'http://127.0.0.1:%d/ver/' % web
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt


def ok(c, msg):
    assert c, msg
    print('ok  ', msg, flush=True)


def settle(seg):
    t = time.time()
    while time.time() - t < seg:
        app.processEvents()
        QTest.qWait(20)


procs = []
try:
    import amqtt  # noqa
    from playwright.sync_api import sync_playwright  # noqa
except Exception as e:
    print('     (sin amqtt o playwright: %s)' % e)
    print('FIN OK')
    raise SystemExit(0)
if not os.path.exists('/usr/bin/google-chrome'):
    print('     (sin Chrome)')
    print('FIN OK')
    raise SystemExit(0)
br = subprocess.Popen([sys.executable, os.path.join(H, 'broker_ws.py'), str(tcp), str(wsp)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
procs.append(br)
ok('BROKER LISTO' in br.stdout.readline(), 'servidor de mensajes local (TCP y WebSocket)')
sitio = tempfile.mkdtemp(prefix='wa_sitio_')
shutil.copytree(os.path.join(R, 'site', 'ver'), os.path.join(sitio, 'ver'))
shutil.copy(os.path.join(R, 'site', 'favicon.png'), sitio)
procs.append(subprocess.Popen([sys.executable, '-m', 'http.server', str(web), '--bind', '127.0.0.1'], cwd=sitio, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
try:
    mgr = wa.WidgetManager(app, None)
    mgr._osd = lambda *a, **k: None
    settle(1.0)
    for k_, w_ in list(mgr.widgets.items()):
        mgr.remove_widget(k_)
    settle(0.5)

    def note(i, texto, x, y):
        p = dict(wa.BASE_NOTE_DEFAULTS)
        p['corners'] = list(p['corners'])
        p.update(dict(color=['#ffe58a', '#b3d9ff'][i % 2], w=240, h=170))
        wid = mgr.create_base_note(p)
        settle(0.2)
        w = mgr.widgets[wid]
        td = w.current_template_data
        td.setdefault('layer1', {})['content'] = '<p>%s</p>' % texto
        w.load_template_data(td)
        w.move(x, y)
        w._save_changes_to_manager()
        return wid
    N1 = note(0, 'Lista de la compra', 200, 200)
    N2 = note(1, 'Otra nota', 600, 260)
    settle(1.0)
    dlg = wa.VerEnMovilDialog(mgr, None)
    link = mgr.disp_link()
    ok(link.enlazado(), 'sin grupo, "Ver mis widgets en el movil" crea uno')
    url = dlg.url_ver                                          # [PACK282] el QR va a la puerta del movil (dlg.url); la pagina, a dlg.url_ver
    ok(url.startswith(os.environ['WA_WEB_VER'] + '#WA-') and wa.disp_codigo_forma(url.split('#')[1])[0] == link.cfg['codigo'], 'el enlace lleva el codigo del grupo despues de "#": %s' % url)
    qp = tempfile.mktemp(suffix='.png')
    dlg.l_qr.pixmap().save(qp)
    if shutil.which('zbarimg'):
        leido = subprocess.run(['zbarimg', '-q', '--raw', qp], capture_output=True, text=True).stdout.strip()
        ok(leido == dlg.url, 'el QR del programa se lee y es ese enlace')
    t0 = time.time()
    while not link.conectado() and time.time() - t0 < 15:
        settle(0.2)
    ok(link.conectado(), 'el programa, conectado')
    settle(2.0)
    SHOTS = os.environ.get('WA_SHOTS', '')
    web_p = subprocess.Popen([sys.executable, os.path.join(H, 'escena247_web.py'), url.replace('/ver/#', '/ver/?servidor=ws://127.0.0.1:%d/mqtt#' % wsp), N1, SHOTS],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    procs.append(web_p)
    lineas = queue.Queue()
    threading.Thread(target=lambda: [lineas.put(l.rstrip('\n')) for l in web_p.stdout], daemon=True).start()
    vistas = {}

    def esperar_linea(clave, seg):
        t = time.time()
        while time.time() - t < seg:
            settle(0.1)
            while not lineas.empty():
                l = lineas.get()
                if l.startswith(('CONSOLA', 'ERROR_PAGINA')):
                    print('     web: ' + l[:220], flush=True)
                k = l.split(' ', 1)[0]
                vistas[k] = l[len(k) + 1:]
            if clave in vistas:
                return vistas[clave]
            if web_p.poll() is not None and lineas.empty():
                return vistas.get(clave)
        return None
    u = esperar_linea('URL_TRAS_ENTRAR', 30)
    ok(u is not None and '#' not in u, 'la pagina guarda el codigo y lo quita de la barra de direcciones (%s)' % u)
    e = json.loads(esperar_linea('ESTADO', 90) or 'null')
    ok(e and e['n'] == 2 and e['i'] >= 2, 'la pagina ve el ordenador y como se ve cada widget, siendo el unico equipo del grupo (%s)' % e)
    ok(e['nombre'] == link.nombre and e['online'], 'con su nombre, y en linea')
    ok(e['guardado'] and wa.disp_codigo_forma(json.loads(e['guardado']))[0] == link.cfg['codigo'], 'y recuerda el grupo en ese navegador')
    v = esperar_linea('VISTA', 40)
    ok(v and v.startswith('True'), 'tocar la nota la abre, y se puede escribir en ella (%s)' % v)
    _ta = esperar_linea('TEXTO_ANTES', 20) or ''
    ok('Lista de la compra' in _ta, 'el editor trae su texto (%r)' % _ta)
    g = esperar_linea('GUARDADO', 20)
    ok(g is not None and 'Guardado' in g, 'guardar: %s' % g)
    w1 = mgr.widgets[N1]
    t0 = time.time()
    while time.time() - t0 < 25 and 'Comprar pan y leche' not in (w1.current_template_data.get('layer1') or {}).get('content', ''):
        settle(0.2)
    c = (w1.current_template_data.get('layer1') or {}).get('content', '')
    ok('Comprar pan y leche' in c and 'y fruta' in c, 'la nota de verdad cambia en el ordenador')
    ok('Comprar pan y leche' in mgr.global_state[N1]['template_data']['layer1']['content'], 'y se guarda')
    sy = mgr.disp_sync()
    vs = sy.versiones(link.yo, N1)
    ok(any(p_.startswith('web-') for _v, p_, _t, _r in vs), 'el cambio de la pagina queda entre sus versiones (%s)' % [(v_, p_) for v_, p_, _t, _r in vs[:3]])
    ok(esperar_linea('IMAGEN_NUEVA', 60) == 'True', 'y la pagina recibe como se ve ahora')
    q = json.loads(esperar_linea('QR', 20) or 'null')
    ok(q and q[0] > 100 and q[1] > 1000, 'anadir otro dispositivo: la pagina dibuja su QR')
    cod = esperar_linea('CITA', 40)
    ok(cod and re.fullmatch(r'[0-9A-Z]{8}', cod), 'y da un codigo corto para otro ordenador (%s)' % cod)
    dB = tempfile.mkdtemp(prefix='wa_t247_b_')
    appB = tempfile.mkdtemp(prefix='wa_t247_bapp_')
    for f in os.listdir(D):
        if f.endswith('.py'):
            shutil.copy(os.path.join(D, f), appB)
    bp = subprocess.Popen([sys.executable, os.path.join(H, 'escena247_b.py'), appB, cod], env=dict(os.environ, WIDGET_ARENA_DATA=dB),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    procs.append(bp)
    en = esperar_linea('ENLAZADO', 90)
    ok(en and 'Enlazado' in en, 'el otro ordenador escribe el codigo y queda enlazado; la pagina lo dice: %s' % en)
    ok(esperar_linea('FIN_WEB', 30) is not None, 'la pagina, sin errores de JavaScript' if 'ERROR_PAGINA' not in vistas else 'ERROR: ' + vistas['ERROR_PAGINA'])
    ok('ERROR_PAGINA' not in vistas, 'sin errores de la pagina')
finally:
    for p_ in procs:
        try:
            p_.terminate()
        except Exception:
            pass
print('FIN OK')
