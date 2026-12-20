# t240.py
# [PACK240] Sincronizacion de verdad entre dos equipos: este proceso es el equipo A y arranca otro Widget Arena (el equipo B, otro
# proceso con sus propios datos) que se habla con el por un servidor MQTT minimo. Lo de cada uno llega al otro (con sus imagenes),
# un cambio en A llega a B, un cambio hecho en B a un widget de A se aplica en A (sin moverlo, y Ctrl+Z lo deshace), un equipo
# apagado se pone al dia al encenderse, las versiones se guardan en los dos y se puede volver a una, y la copia de verdad (al entrar
# en un widget de otro equipo con el navegador) cambia el widget en su casa.
import sys, os, json, socket, threading, time, shutil, subprocess, queue
D = sys.argv[1]
H = os.path.dirname(os.path.abspath(__file__))
os.environ['WA_SINCRO_ESCANEO'] = '400'
os.environ['WA_SINCRO_QUIETO'] = '0.5'
os.environ['WA_SINCRO_SUBIDA'] = '150'
exec(open(os.path.join(H, 't237.py')).read().split("exec(open(D + '/head.py').read())")[0].split("SHOTS = os.environ.get('WA_SHOTS')", 1)[1])   # MiniBroker
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF, QTimer
from PySide6.QtGui import QImage, QColor


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def esperar(cond, seg=20.0):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        try:
            if cond():
                return True
        except Exception:
            pass
        QTest.qWait(30)
    return bool(cond())


br = MiniBroker()
os.environ['WA_DISP_SERVIDOR'] = '127.0.0.1:%d' % br.port

# ---- el equipo B, en otro proceso
D2 = D + '_b'
os.makedirs(D2, exist_ok=True)
for f in ('widget_arena.py', 'herramientas.py', 'pyi_update.py', 'head.py'):
    if os.path.exists(os.path.join(D, f)):
        shutil.copy(os.path.join(D, f), D2)
B_SCRIPT = r'''
import sys, os, json, threading, queue, copy, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import QTimer
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
link = mgr.disp_link()
estado_f = os.path.join(D, 'b_estado.json')
if not os.path.exists(estado_f):
    for _ in range(2):
        mgr.add_new_widget()
    for k, wid in enumerate(list(mgr.widgets)):
        w = mgr.widgets[wid]
        td = copy.deepcopy(w.current_template_data)
        td['layer1']['content'] = 'B nota %d' % k
        w.load_template_data(td); w._save_changes_to_manager()
    mgr.save_global_state()
    json.dump({'hecho': True}, open(estado_f, 'w'))
if not link.enlazado():
    link.unirse(os.environ['WA_CODIGO_GRUPO'])
else:
    link.arrancar()
q = queue.Queue()
def leer():
    for line in sys.stdin:
        q.put(line.strip())
threading.Thread(target=leer, daemon=True).start()
def texto(st):
    return ((st or {}).get('template_data') or {}).get('layer1', {}).get('content')
def tick():
    while not q.empty():
        c = q.get().split(' ', 3)
        r = {}
        try:
            sy = mgr.disp_sync()
            if c[0] == 'estado':
                rep = {}
                if sy is not None:
                    for casa, ws in sy.idx['replica'].items():
                        for wid, m in ws.items():
                            rec = sy.estado(casa, wid)
                            st = sy.estado_de(rec) if rec else None
                            rep['%s/%s' % (casa, wid)] = {'v': m['v'], 'listo': m.get('listo'), 'texto': texto(st), 'activo': m.get('activo', True),
                                                          'n_versiones': len(sy.versiones(casa, wid)),
                                                          'img_ok': all(sy.tengo_asset(a[0]) for a in (rec or {}).get('assets', {}).values())}
                r = {'yo': link.yo, 'conectado': link.conectado(), 'widgets': {w: texto(mgr.global_state.get(w)) for w in mgr.widgets},
                     'replica': rep, 'propios': (sy.idx['propios'] if sy else {})}
            elif c[0] == 'texto':
                w = mgr.widgets[c[1]]
                td = copy.deepcopy(w.current_template_data); td['layer1']['content'] = c[2]
                w.load_template_data(td); w._save_changes_to_manager(); mgr.save_global_state()
                r = {'ok': True}
            elif c[0] == 'editar':
                st = sy.materializar(sy.estado(c[1], c[2]))
                st['template_data']['layer1']['content'] = c[3]
                r = {'ok': sy.editar(c[1], c[2], st)}
            elif c[0] == 'espejo':
                st = sy.materializar(sy.estado(c[1], c[2]))
                cambios = []
                e = wa.EspejoWindow(mgr, c[1], c[2], st, lambda w: cambios.append(1), lambda: None)
                e.show()
                td = copy.deepcopy(e.current_template_data); td['layer1']['content'] = c[3]
                e.load_template_data(td); e._save_changes_to_manager()
                r = {'ok': sy.editar(c[1], c[2], e.estado_actual()), 'avisos': len(cambios),
                     'en_set': ('espejo:%s:%s' % (c[1], c[2])) in mgr.global_state, 'widgets': len(mgr.widgets)}
                e.close()
            elif c[0] == 'salir':
                mgr.safe_quit()
                r = {'ok': True}
        except Exception as ex:
            import traceback; r = {'error': repr(ex), 'tb': traceback.format_exc()[-600:]}
        print('R ' + json.dumps(r), flush=True)
t = QTimer(); t.timeout.connect(tick); t.start(50)
app.exec()
'''
open(os.path.join(D2, 'b_script.py'), 'w').write(B_SCRIPT)


class EquipoB:
    def __init__(self):
        env = dict(os.environ)
        env.update({'WIDGET_ARENA_DATA': os.path.join(D2, 'datos'), 'WIDGET_ARENA_CACHE_DIR': os.path.join(D2, 'cache'),
                    'WA_CODIGO_GRUPO': CODIGO, 'QT_QPA_PLATFORM': 'offscreen'})
        self.p = subprocess.Popen([sys.executable, '-u', os.path.join(D2, 'b_script.py'), D2], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, env=env, text=True, bufsize=1)
        self.q = queue.Queue()
        threading.Thread(target=self._leer, daemon=True).start()

    def _leer(self):
        for line in self.p.stdout:
            if line.startswith('R '):
                self.q.put(json.loads(line[2:]))

    def cmd(self, c, seg=30):
        self.p.stdin.write(c + '\n')
        self.p.stdin.flush()
        t = time.monotonic()
        while time.monotonic() - t < seg:
            app.processEvents()
            try:
                return self.q.get(timeout=0.05)
            except queue.Empty:
                pass
        raise AssertionError('B no contesta a %s' % c)

    def esperar(self, cond, seg=30.0):
        t = time.monotonic()
        last = None
        while time.monotonic() - t < seg:
            last = self.cmd('estado')
            try:
                if cond(last):
                    return last
            except Exception:
                pass
            esperar(lambda: False, 0.3)
        print('   (B dice: %s)' % json.dumps(last)[:600])
        return None

    def parar(self):
        try:
            self.cmd('salir', 10)
        except AssertionError:
            pass
        try:
            self.p.wait(10)
        except subprocess.TimeoutExpired:
            self.p.kill()


# ---- el equipo A: tres notas y una con imagen
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda t, *a, **k: None
while len(mgr.widgets) < 3:
    mgr.add_new_widget()
    esperar(lambda: False, 0.05)
ids = list(mgr.widgets)
img = QImage(120, 80, QImage.Format_ARGB32)
img.fill(QColor(200, 60, 90))
os.makedirs(os.path.join(wa.ROOT_DATA_DIR, 'images'), exist_ok=True)
img.save(os.path.join(wa.ROOT_DATA_DIR, 'images', 'foto_a.png'))


def poner_texto(wid, txt):
    w = mgr.widgets[wid]
    td = json.loads(json.dumps(w.current_template_data))
    td['layer1']['content'] = txt
    w.load_template_data(td)
    w._save_changes_to_manager()
    mgr.save_global_state()


for k, wid in enumerate(ids):
    poner_texto(wid, 'A nota %d' % k)
W_IMG = ids[2]
w = mgr.widgets[W_IMG]
td = json.loads(json.dumps(w.current_template_data))
td['layer2'] = dict(td['layer2'], type='png', content=wa.DATA_DIRNAME + '/images/foto_a.png')
w.load_template_data(td)
w._save_changes_to_manager()
mgr.save_global_state()
link = mgr.disp_link()
CODIGO = wa.disp_codigo_nuevo()
link.unirse(CODIGO)
ok(esperar(link.conectado, 8), 'A en el grupo')
sy = mgr.disp_sync()
ok(sy is not None, 'A tiene la sincronizacion en marcha')
ok(esperar(lambda: all(int(sy.idx['propios'].get(w_, {}).get('v', 0)) >= 1 for w_ in ids), 15), 'A guarda la primera version de sus 3 widgets')
ok(not any('/w/' in k_ for k_ in br.retained), 'y no manda nada mientras no haya otro equipo en el grupo')
geo_antes = dict(mgr.global_state[ids[0]]['template_data']['geometry'])
B = EquipoB()
sb = B.esperar(lambda s: s['conectado'] and len(s['widgets']) >= 2, 40)
ok(sb is not None, 'B arranca (otro proceso, con sus datos) y se une al grupo')
YB = sb['yo']
NB = len(sb['widgets'])
ok(esperar(lambda: len([w_ for w_, m in (sy.idx['replica'].get(YB) or {}).items() if m.get('listo')]) == NB, 30), 'a A le llegan los %d widgets de B' % NB)
textos_b = sorted(wa.SincroMotor.estado_de(sy, sy.estado(YB, w_))['template_data']['layer1']['content'] for w_ in sy.idx['replica'][YB])
ok(textos_b == ['B nota %d' % k for k in range(NB)], 'con su contenido: %s' % textos_b)
YA = link.yo
sb = B.esperar(lambda s: len([k for k, v in s['replica'].items() if k.startswith(YA) and v['listo']]) == 3, 40)
ok(sb is not None, 'a B le llegan los 3 widgets de A')
ok(sb['replica']['%s/%s' % (YA, W_IMG)]['img_ok'], 'y la imagen de la nota que tiene una (por su huella, en trozos)')
ok(sorted(v['texto'] for k, v in sb['replica'].items() if k.startswith(YA)) == ['A nota 0', 'A nota 1', 'A nota 2'], 'con su contenido')
ok(len(B.cmd('estado')['widgets']) == NB, 'en B no aparecen como widgets de su escritorio (viven en el mapa)')

# ---- un cambio en A llega a B
poner_texto(ids[0], 'A cambiada')
sb = B.esperar(lambda s: s['replica']['%s/%s' % (YA, ids[0])]['texto'] == 'A cambiada', 30)
ok(sb is not None, 'un cambio en A llega a B')
ok(sb['replica']['%s/%s' % (YA, ids[0])]['n_versiones'] >= 2, 'y B guarda las dos versiones (copia de seguridad)')

# ---- un cambio hecho en B a un widget de A se aplica en A
r = B.cmd('editar %s %s Escrito desde B' % (YA, ids[1]))
ok(r.get('ok'), 'B cambia su copia de un widget de A')
ok(esperar(lambda: mgr.global_state[ids[1]]['template_data']['layer1']['content'] == 'Escrito desde B', 30), 'y el cambio se aplica en A, en el widget de verdad')
ok(mgr.widgets[ids[1]].current_template_data['layer1']['content'] == 'Escrito desde B', 'se ve en su ventana')
g1 = mgr.global_state[ids[1]]['template_data']['geometry']
ok(g1 == mgr.widgets[ids[1]].current_template_data['geometry'], 'sin moverlo de su sitio')
vs_a = sy.versiones(YA, ids[1])
ok(len(vs_a) >= 2 and any(p == YB for _v, p, _t, _r in vs_a), 'A guarda tambien la version que vino de B')
esperar(lambda: False, 1.5)
ok(sy.idx['propios'][ids[1]]['h'] == wa._sincro_h(mgr.global_state[ids[1]]), 'y no la vuelve a publicar como un cambio suyo')
mgr.widgets[ids[1]]._undo_widget_changes()
mgr.save_global_state()
ok(mgr.global_state[ids[1]]['template_data']['layer1']['content'] == 'A nota 1', 'en A, Ctrl+Z deshace el cambio que vino de fuera')
sb = B.esperar(lambda s: s['replica']['%s/%s' % (YA, ids[1])]['texto'] == 'A nota 1', 30)
ok(sb is not None, 'y deshacerlo tambien llega a B')

# ---- B apagado: se pone al dia al encenderse
B.parar()
ok(esperar(lambda: not link.equipo_en_linea(YB), 10), 'B se apaga (A lo ve desconectado)')
poner_texto(ids[2], 'Cambio con B apagado')
ok(esperar(lambda: sy.idx['propios'][ids[2]]['pub'] == sy.idx['propios'][ids[2]]['v'] and not sy._cola, 15), 'A publica el cambio')
B = EquipoB()
sb = B.esperar(lambda s: s['conectado'] and s['replica'].get('%s/%s' % (YA, ids[2]), {}).get('texto') == 'Cambio con B apagado', 40)
ok(sb is not None, 'al encender B, le llega lo que cambio mientras estaba apagado')

# ---- versiones: volver a una anterior
vs = sy.versiones(YA, ids[0])
ok(len(vs) >= 2, 'A tiene %d versiones de su primera nota' % len(vs))
vieja = next(v for v in vs if (sy.estado_de(sy.leer_version(v[3])) or {}).get('template_data', {}).get('layer1', {}).get('content') == 'A nota 0')
sy.volver_a(YA, ids[0], vieja[3])
ok(mgr.global_state[ids[0]]['template_data']['layer1']['content'] == 'A nota 0', 'volver a una version anterior la pone en el widget')
sb = B.esperar(lambda s: s['replica']['%s/%s' % (YA, ids[0])]['texto'] == 'A nota 0', 30)
ok(sb is not None, 'y llega a B como un cambio mas')
dlg = wa.SincroVersionesDialog(mgr, YA, ids[0], 'Nota', None)
ok(dlg.lista.count() == len(sy.versiones(YA, ids[0])), 'la ventana de versiones las lista (%d)' % dlg.lista.count())
dlg.close()

# ---- la copia de verdad en B (EspejoWindow) cambia el widget en A
r = B.cmd('espejo %s %s Desde la copia de verdad' % (YA, ids[0]))
ok(r.get('ok') and r.get('avisos', 0) >= 1, 'en B, cambiar la copia de verdad avisa a la sincronizacion')
ok(r.get('en_set') is False and r.get('widgets') == NB, 'la copia de verdad no entra en el set de B')
ok(esperar(lambda: mgr.global_state[ids[0]]['template_data']['layer1']['content'] == 'Desde la copia de verdad', 30), 'y el cambio llega al widget de verdad en A')

# ---- en A, entrar en un widget de B con el navegador abre su copia de verdad; lo que se cambie va a B
win = mgr.show_mapa()
win.resize(1200, 760)
esperar(lambda: link.equipos.get(YB, {}).get('mesa'), 10)
win.ver_equipo(YB)
lz = win.lienzo
lz.set_nav_params({'suave': 0.0})
lz.set_lupa(True)
esperar(lambda: not lz._timer.isActive(), 3)
wb = sorted(sy.idx['replica'][YB])[0]
ok(lz.item(wb) is not None, 'el widget de B esta en el mapa de A')
lz.entrar(wb)
ok(esperar(lambda: win._espejo is not None, 5), 'entrar en el abre su copia de verdad')
e = win._espejo
ok(isinstance(e, wa.EspejoWindow) and e.isVisible() and wb not in mgr.widgets and ('espejo:%s:%s' % (YB, wb)) not in mgr.global_state, 'encima del mapa, sin entrar en el set de A')
rr = lz.rect_dentro()
gp = lz.mapToGlobal(QPoint(int(round(rr.x())), int(round(rr.y()))))
ok(abs(e.pos().x() - gp.x()) <= 1 and abs(e.pos().y() - gp.y()) <= 1, 'justo donde se ve en el mapa')
td = json.loads(json.dumps(e.current_template_data))
td['layer1']['content'] = 'Escrito en A dentro del mapa'
e.load_template_data(td)
e._save_changes_to_manager()
lz.salir()
ok(esperar(lambda: win._espejo is None, 5), 'al salir se cierra')
sb = B.esperar(lambda s: s['widgets'].get(wb) == 'Escrito en A dentro del mapa', 30)
ok(sb is not None, 'y lo escrito llega al widget de verdad en B')

# ---- copia de seguridad en disco
d_a = os.path.join(wa.SINCRO_DIR, 'versiones')
d_b = os.path.join(D2, 'datos', 'data', 'sincro', 'versiones')
n_a = sum(len(f) for _r, _d, f in os.walk(d_a))
n_b = sum(len(f) for _r, _d, f in os.walk(d_b))
ok(n_a >= 8 and n_b >= 8, 'las versiones estan guardadas en los dos equipos (A: %d, B: %d archivos)' % (n_a, n_b))
B.parar()
print('   servidor: %d mensajes retenidos, el mas grande %d KB' % (len(br.retained), br.max_msg // 1024))
print('FIN OK')
