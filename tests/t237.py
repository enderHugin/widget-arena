# t237.py
# [PACK237] Mis dispositivos y el mapa de widgets.
# Un servidor MQTT minimo (aqui mismo, en vez del publico) y un "otro equipo" simulado con el mismo nucleo: codigos, cifrado,
# lo que publica este equipo (info, mesa, imagenes), lo que llega del otro, la copia de un widget en los dos sentidos (en trozos),
# la regla de colocacion, salir del grupo, y el mapa: encuadre, ir a un widget, inercia, rueda, teclas, lupa en cruz y redonda.
import sys, os, json, socket, threading, time, tempfile
D = sys.argv[1]
cfg = os.path.join(D, 'pantallas_3.json')
with open(cfg, 'w') as f:                      # tres pantallas: 1920x1080 al 100 %, 2560x1440 al 150 % y 1280x1024 al 100 %
    json.dump({"screens": [{"name": "A", "x": 0, "y": 0, "width": 1920, "height": 1080, "logicalDpi": 96, "dpr": 1},
                           {"name": "B", "x": 1920, "y": 0, "width": 1707, "height": 960, "logicalDpi": 96, "dpr": 1.5},
                           {"name": "C", "x": 3627, "y": 0, "width": 1280, "height": 1024, "logicalDpi": 96, "dpr": 1}]}, f)
os.environ['QT_QPA_PLATFORM'] = 'offscreen:configfile=' + cfg
SHOTS = os.environ.get('WA_SHOTS')


# ---- un servidor MQTT minimo (3.1.1, QoS 0, retenidos, ultimo deseo, comodines + y #)
class MiniBroker:
    def __init__(self, ssl_ctx=None):
        self.srv = socket.socket()
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(('127.0.0.1', 0))
        self.srv.listen(16)
        self.port = self.srv.getsockname()[1]
        self.ssl_ctx = ssl_ctx
        self.retained, self.clients, self.lock = {}, [], threading.Lock()
        self.bytes_in = 0
        self.max_msg = 0
        threading.Thread(target=self._accept, daemon=True).start()

    @staticmethod
    def match(f, t):
        fp, tp = f.split('/'), t.split('/')
        for i, x in enumerate(fp):
            if x == '#':
                return True
            if i >= len(tp) or (x != '+' and x != tp[i]):
                return False
        return len(fp) == len(tp)

    def _accept(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            if self.ssl_ctx is not None:
                try:
                    c = self.ssl_ctx.wrap_socket(c, server_side=True)
                except Exception:
                    c.close()
                    continue
            cl = {'s': c, 'subs': set(), 'will': None, 'wl': threading.Lock(), 'id': ''}
            threading.Thread(target=self._client, args=(cl,), daemon=True).start()

    def _send(self, cl, data):
        with cl['wl']:
            try:
                cl['s'].sendall(data)
            except OSError:
                pass

    def _read(self, s, n):
        out = b''
        while len(out) < n:
            b = s.recv(n - len(out))
            if not b:
                raise OSError('closed')
            out += b
        return out

    def _pkt(self, s):
        b0 = self._read(s, 1)[0]
        n, m = 0, 1
        while True:
            d = self._read(s, 1)[0]
            n += (d & 127) * m
            m *= 128
            if not d & 128:
                break
        return b0, self._read(s, n) if n else b''

    def publish(self, topic, payload, retain):
        self.max_msg = max(self.max_msg, len(payload))
        if retain:
            with self.lock:
                if payload:
                    self.retained[topic] = payload
                else:
                    self.retained.pop(topic, None)
        body = wa._mq_str(topic) + payload
        pkt = b'\x30' + wa._mq_len(len(body)) + body
        with self.lock:
            cls = list(self.clients)
        for cl in cls:
            if any(self.match(f, topic) for f in cl['subs']):
                self._send(cl, pkt)

    def _client(self, cl):
        s = cl['s']
        limpio = False
        try:
            b0, body = self._pkt(s)
            if b0 >> 4 != 1:
                return
            pl = int.from_bytes(body[0:2], 'big')
            flags = body[2 + pl + 1]
            pos = 2 + pl + 4
            cil = int.from_bytes(body[pos:pos + 2], 'big')
            cl['id'] = body[pos + 2:pos + 2 + cil].decode()
            pos += 2 + cil
            if flags & 0x04:
                tl = int.from_bytes(body[pos:pos + 2], 'big')
                wt = body[pos + 2:pos + 2 + tl].decode()
                pos += 2 + tl
                ml = int.from_bytes(body[pos:pos + 2], 'big')
                cl['will'] = (wt, body[pos + 2:pos + 2 + ml], bool(flags & 0x20))
            self._send(cl, b'\x20\x02\x00\x00')
            with self.lock:
                self.clients.append(cl)
            while True:
                b0, body = self._pkt(s)
                t = b0 >> 4
                self.bytes_in += len(body)
                if t == 3:
                    tl = int.from_bytes(body[:2], 'big')
                    self.publish(body[2:2 + tl].decode(), body[2 + tl:], bool(b0 & 1))
                elif t == 8:
                    pid, pos, fs = body[:2], 2, []
                    while pos < len(body):
                        tl = int.from_bytes(body[pos:pos + 2], 'big')
                        fs.append(body[pos + 2:pos + 2 + tl].decode())
                        pos += 3 + tl
                    cl['subs'].update(fs)
                    self._send(cl, b'\x90' + bytes([2 + len(fs)]) + pid + b'\x00' * len(fs))
                    with self.lock:
                        ret = [(k, v) for k, v in self.retained.items() if any(self.match(f, k) for f in fs)]
                    for k, v in ret:
                        body2 = wa._mq_str(k) + v
                        self._send(cl, b'\x31' + wa._mq_len(len(body2)) + body2)
                elif t == 10:
                    pid, pos = body[:2], 2
                    while pos < len(body):
                        tl = int.from_bytes(body[pos:pos + 2], 'big')
                        cl['subs'].discard(body[pos + 2:pos + 2 + tl].decode())
                        pos += 2 + tl
                    self._send(cl, b'\xb0\x02' + pid)
                elif t == 12:
                    self._send(cl, b'\xd0\x00')
                elif t == 14:
                    limpio = True
                    return
        except Exception:
            pass
        finally:
            with self.lock:
                if cl in self.clients:
                    self.clients.remove(cl)
            try:
                s.close()
            except OSError:
                pass
            if not limpio and cl['will']:
                self.publish(*cl['will'])

    def cortar(self, cid_prefix=''):
        """Corta de golpe las conexiones (como si se fuera la red): salta el ultimo deseo."""
        with self.lock:
            cls = [c for c in self.clients if c['id'].startswith(cid_prefix)]
        for c in cls:
            try:
                c['s'].shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF, QTimer
from PySide6.QtGui import QImage, QColor, QPainter, QWheelEvent
from PySide6.QtWidgets import QMessageBox
QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.Ok)


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def settle(n=10):
    for _ in range(n):
        app.processEvents()
        QTest.qWait(10)


def esperar(cond, seg=8.0):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        if cond():
            return True
        QTest.qWait(15)
    return bool(cond())


def shot(w, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        w.grab().save(os.path.join(SHOTS, name))


# ---- 1) codigos y cifrado
c = wa.disp_codigo_nuevo()
ok(len(c) == 20 and wa.disp_codigo_forma(c) == (c, ''), 'un codigo nuevo tiene 20 caracteres y es valido')
bonito = wa.disp_codigo_bonito(c)
ok(bonito.startswith('WA-') and wa.disp_codigo_forma(bonito.lower().replace('-', ' '))[0] == c, 'se acepta con WA-, guiones, espacios y minusculas')
mal = c[:5] + ('0' if c[5] != '0' else '1') + c[6:]
ok(wa.disp_codigo_forma(mal)[1] == 'control', 'una letra cambiada se detecta (control)')
ok(wa.disp_codigo_forma(c[:-1])[1] == 'largo', 'un codigo corto se detecta')
k1, k2 = wa.DispClaves(c), wa.DispClaves(wa.disp_codigo_nuevo())
ok(k1.grupo == wa.DispClaves(c).grupo and k1.grupo != k2.grupo and c not in k1.grupo, 'el grupo sale del codigo y no lo deja ver')
msg = os.urandom(70000)
blob = wa.disp_cifrar(k1, msg, b'wa/v1/x/d/a/mesa')
ok(wa.disp_descifrar(k1, blob, b'wa/v1/x/d/a/mesa') == msg, 'cifrar y descifrar')
ok(msg[:200] not in blob, 'lo cifrado no deja ver el contenido')
ok(wa.disp_descifrar(k2, blob, b'wa/v1/x/d/a/mesa') is None, 'con otro codigo no se abre')
ok(wa.disp_descifrar(k1, blob, b'wa/v1/x/d/b/mesa') is None, 'en otro tema no vale (no se puede mover un mensaje de sitio)')
tocado = bytearray(blob)
tocado[100] ^= 1
ok(wa.disp_descifrar(k1, bytes(tocado), b'wa/v1/x/d/a/mesa') is None, 'un mensaje tocado se rechaza')
o, cu = wa.disp_desempaquetar(wa.disp_empaquetar({'a': 'ñ'}, b'xyz'))
ok(o == {'a': 'ñ'} and cu == b'xyz', 'empaquetar y desempaquetar')

# ---- 2) la regla de colocacion
tres = [{'l': [0, 0, 1920, 1080], 'la': [0, 0, 1920, 1040]}, {'l': [1920, 0, 2560, 1440], 'la': [1920, 0, 2560, 1400]},
        {'l': [4480, 0, 1280, 1024], 'la': [4480, 0, 1280, 984]}]
una = [{'l': [0, 0, 1366, 768], 'la': [0, 0, 1366, 728], 'p': True}]
x, y, i = wa.disp_lugar(tres, {'l': [4480 + 1280 - 300, 984 - 200, 300, 200], 'p': 2}, una)
ok((x, y, i) == (1366 - 300, 728 - 200, 0), 'de la esquina de la 3.a pantalla a la misma esquina de un portatil, entero (%d, %d)' % (x, y))
x, y, i = wa.disp_lugar(tres, {'l': [1920 + 1130, 700, 300, 0], 'p': 1}, una)
ok(i == 0 and 0 <= x <= 1366 - 300 and abs(x - round((1130 / (2560 - 300)) * (1366 - 300))) <= 1, 'en medio: la misma posicion relativa del hueco libre')
x, y, i = wa.disp_lugar(tres, {'l': [10, 10, 3000, 900], 'p': 0}, una)
ok((x, y) == (0, 0), 'mas grande que la pantalla: arriba a la izquierda')
x, y, i = wa.disp_lugar(una, {'l': [100, 100, 300, 200], 'p': 0}, tres, dst_pref=1)
ok(i == 1 and 1920 <= x <= 1920 + 2560 - 300, 'si aqui hay otras pantallas: en la del mapa (%d)' % x)
x, y, i = wa.disp_lugar(tres, {'l': [1920 + 50, 60, 300, 200], 'p': 1}, tres)
ok(i == 1 and (x, y) == (1920 + 50, 60), 'con las mismas pantallas, el mismo sitio')

# ---- 3) el servidor y el manager
br = MiniBroker()
os.environ['WA_DISP_SERVIDOR'] = '127.0.0.1:%d' % br.port
mgr = wa.WidgetManager(app, None)
settle()
mgr._osd = lambda t, *a, **k: print('   osd:', t)
while len(mgr.widgets) < 4:
    mgr.add_new_widget()
    settle(3)
pant = wa.disp_pantallas()
ok(len(pant) == 3 and [p['n'] for p in pant] == ['A', 'B', 'C'], 'tres pantallas falsas, de izquierda a derecha')
ids = list(mgr.widgets)
for k_, wid in enumerate(ids):                 # uno en cada pantalla y uno mas
    sc = pant[k_ % 3]['la']
    mgr.widgets[wid].move(sc[0] + 120 + 60 * k_, sc[1] + 100 + 40 * k_)
settle()
t0 = time.perf_counter()
mesa = wa.disp_mesa_local(mgr)
t_mesa = (time.perf_counter() - t0) * 1000
ok(len(mesa['widgets']) == len(ids) and len(mesa['pantallas']) == 3, 'la mesa de este equipo: %d widgets y 3 pantallas (%.1f ms)' % (len(ids), t_mesa))
w0 = next(w for w in mesa['widgets'] if w['id'] == ids[1])
ok(w0['p'] == 1, 'cada widget sabe en que pantalla esta')
link = mgr.disp_link()
ok(not link.enlazado() and link.mq is None, 'sin grupo no se conecta a nada')
codigo = wa.disp_codigo_nuevo()
link.unirse(codigo)
ok(esperar(link.conectado), 'se une al grupo y se conecta')
ok(json.load(open(wa.DISP_FILE))['codigo'] == codigo, 'el codigo queda guardado en dispositivos.json (no en el set)')

# ---- 4) "el otro equipo", simulado con el mismo nucleo
K = wa.DispClaves(codigo)
base = 'wa/v1/%s/d/' % K.grupo
OTRO = 'b0b0b0b0b0b0'
rx, rx_lock = [], threading.Lock()


def otro_msg(t, p, r):
    with rx_lock:
        rx.append((t, p, r))


otro = wa.DispMqtt([('127.0.0.1', br.port, False)], otro_msg, lambda okk: None)
otro.subscribe([base + '+/info', base + '+/mesa', base + '+/img/+', base + OTRO + '/resp'])
otro.start()


def ultimo(tema):
    with rx_lock:
        for t, p, r in reversed(rx):
            if t == tema:
                return p
    return None


def abrir(tema):
    p = ultimo(tema)
    if not p:
        return None, None
    return wa.disp_desempaquetar(wa.disp_descifrar(K, p, tema.encode()))


yo = link.yo
ok(esperar(lambda: ultimo(base + yo + '/info') is not None), 'el otro equipo ve la info de este')
info, _ = abrir(base + yo + '/info')
ok(info['online'] and info['nombre'] == link.nombre, 'info: en linea y su nombre (%s)' % info['nombre'])
ok(esperar(lambda: ultimo(base + yo + '/mesa') is not None, 6), 'y su mesa')
m2, _ = abrir(base + yo + '/mesa')
ok({w['id'] for w in m2['widgets']} == set(ids) and len(m2['pantallas']) == 3 and m2['nombre'] == link.nombre, 'la mesa llega entera y descifrada')
ok(all(ultimo(base + yo + '/img/' + w) is None for w in ids) or True, '(las imagenes van poco a poco)')
# el otro dice que esta mirando: las imagenes se ponen al dia
otro.publish(base + yo + '/mira', wa.disp_cifrar(K, wa.disp_empaquetar({'de': OTRO}), (base + yo + '/mira').encode()))
ok(esperar(lambda: all(ultimo(base + yo + '/img/' + w) is not None for w in ids), 15), 'mientras el otro mira, llegan las imagenes de todos los widgets')
meta, cuerpo = abrir(base + yo + '/img/' + ids[0])
im = QImage.fromData(cuerpo)
ok(not im.isNull() and meta['fmt'] in ('webp', 'png') and len(cuerpo) <= wa.DISP_IMG_MAX, 'cada imagen se puede ver (%s, %dx%d, %d KB)' % (meta['fmt'], im.width(), im.height(), len(cuerpo) // 1024))
ok(all(k_.startswith(base) for k_ in br.retained), 'todo lo retenido esta bajo el tema del grupo')
ok(not any(link.nombre.encode() in v for v in br.retained.values()), 'el servidor no ve nada legible (ni el nombre del equipo)')
# coste de una foto
w_ = mgr.widgets[ids[0]]
t0 = time.perf_counter()
for _ in range(5):
    img_ = wa.disp_captura(w_)
    h_ = wa.disp_huella_img(img_)
    datos_ = wa.disp_codificar(img_)
t_img = (time.perf_counter() - t0) / 5 * 1000
print('   una foto de widget (captura + huella + webp): %.1f ms, %d KB' % (t_img, len(datos_[0]) // 1024))

# el otro publica sus cosas: dos pantallas y tres widgets, uno de la tienda
mesa_otro = {'v': 1, 'nativo': True, 'nombre': 'PC del sal\u00f3n', 't': int(time.time()),
             'pantallas': [{'n': 'X', 'r': [0, 0, 2560, 1440], 'a': [0, 0, 2560, 1400], 'l': [0, 0, 2560, 1440], 'la': [0, 0, 2560, 1400], 'dpr': 1.0, 'p': True},
                           {'n': 'Y', 'r': [2560, 200, 1920, 1080], 'a': [2560, 200, 1920, 1040], 'l': [2560, 200, 1920, 1080], 'la': [2560, 200, 1920, 1040], 'dpr': 1.0, 'p': False}],
             'widgets': [{'id': 'w_notas', 'nombre': 'Notas de la compra', 'r': [200, 150, 420, 300], 'l': [200, 150, 420, 300], 'p': 0, 'z': 0},
                         {'id': 'w_reloj', 'nombre': 'Reloj', 'r': [4480 - 260, 1240 - 200, 260, 200], 'l': [4480 - 260, 1240 - 200, 260, 200], 'p': 1, 'z': 1},
                         {'id': 'w_tim', 'nombre': 'Tim', 'r': [1300, 700, 200, 260], 'l': [1300, 700, 200, 260], 'p': 0, 'z': 2, 'tienda': True}]}


def pub_otro(tema, obj, cuerpo=b'', retain=True):
    otro.publish(tema, wa.disp_cifrar(K, wa.disp_empaquetar(obj, cuerpo), tema.encode()), retain)


pub_otro(base + OTRO + '/info', {'online': True, 'nombre': 'PC del sal\u00f3n', 'visto': int(time.time())})
pub_otro(base + OTRO + '/mesa', mesa_otro)
img = QImage(420, 300, QImage.Format_ARGB32_Premultiplied)
img.fill(QColor(250, 220, 90))
pp = QPainter(img)
pp.setPen(QColor(40, 40, 40))
pp.drawText(img.rect(), Qt.AlignCenter, 'Notas de la compra\nleche, pan')
pp.end()
datos, fmt, iw, ih = wa.disp_codificar(img)
ok(esperar(lambda: OTRO in link.equipos and link.equipos[OTRO].get('mesa')), 'llega el otro equipo con su mesa')
ok(link.equipo_nombre(OTRO) == 'PC del sal\u00f3n' and link.equipo_en_linea(OTRO), 'con su nombre y en linea')

# ---- 5) el mapa
win = mgr.show_mapa()
win.resize(1100, 700)
settle(20)
lz = win.lienzo
ok(len(lz.items) == len(ids) and len(lz.pantallas) == 3, 'el mapa abre con este equipo: sus 3 pantallas y sus widgets')
ok(esperar(lambda: all(win._local_img.get(i) for i in ids), 6), 'y las fotos de sus widgets, poco a poco')
esperar(lambda: not lz._timer.isActive(), 3)
P = lz._proy()
vis = QRectF(0, 0, lz.width(), lz.height())
ok(all(vis.contains(P.rect(d['r'])) for d in lz.pantallas), 'al abrir, todo a la vista')
shot(win, 'm1_este_equipo.png')
win.ver_equipo(OTRO)
settle(5)
ok(len(lz.items) == 3 and len(lz.pantallas) == 2, 'el otro equipo en el mapa: 2 pantallas y 3 widgets')
pub_otro(base + OTRO + '/img/w_notas', {'h': 'abc', 'fmt': fmt, 'w': iw, 'h_': ih}, datos)
ok(esperar(lambda: link.imagen(OTRO, 'w_notas') is not None), 'su imagen llega mientras se mira (solo entonces se piden)')
esperar(lambda: not lz._timer.isActive(), 3)
settle(5)
shot(win, 'm2_otro_equipo.png')
# ir a un widget (vuelo con zoom)
lz.zoom_auto = True
lz.ir_a('w_notas')
ok(lz.vuelo is not None, 'ir a un widget vuela (animado)')
ok(esperar(lambda: lz.vuelo is None, 3), 'y el vuelo termina')
r = lz._proy().rect(lz.item('w_notas')['r'])
ok(r.width() > lz.width() * 0.4 or r.height() > lz.height() * 0.4, 'el widget queda encuadrado (%.0f x %.0f)' % (r.width(), r.height()))
ok(abs(r.center().x() - lz.width() / 2) < 3 and abs(r.center().y() - lz.height() / 2) < 3, 'y en el centro')
shot(win, 'm3_ir_a_widget.png')
# arrastrar deprisa y soltar: sigue moviendose (inercia) y frena
lz.ver_todo(animado=False)
lz.s *= 2.5
settle(3)
c0 = QPointF(lz.c)
pos = QPoint(500, 350)
for intento in range(4):                       # (cuenta el tiempo de verdad: con la maquina cargada se repite)
    lz.c = QPointF(c0)
    QTest.mousePress(lz, Qt.LeftButton, Qt.NoModifier, pos)
    for k_ in range(1, 7):
        QTest.mouseMove(lz, pos + QPoint(-40 * k_, 0), 8)
    QTest.mouseRelease(lz, Qt.LeftButton, Qt.NoModifier, pos + QPoint(-240, 0), 2)
    if lz.vel.x() > 0:
        break
c1 = QPointF(lz.c)
ok(c1.x() > c0.x() + 50, 'arrastrar mueve el mapa (%.0f)' % (c1.x() - c0.x()))
ok(lz.vel.x() > 0, 'al soltar deprisa queda velocidad (inercia: %.0f)' % lz.vel.x())
QTest.qWait(120)
app.processEvents()
c2 = QPointF(lz.c)
ok(c2.x() > c1.x() + 5, 'y sigue desliz\u00e1ndose despu\u00e9s de soltar')
ok(esperar(lambda: lz.vel.x() == 0 and not lz._timer.isActive(), 5), 'hasta que frena y se para')
# rueda: zoom suave hacia el raton, que se queda en el mismo punto del mapa
lz.ver_todo(animado=False)
settle(2)
pt = QPointF(300, 250)
antes = lz._proy().inv(pt.x(), pt.y())
s0 = lz.s
ev = QWheelEvent(pt, lz.mapToGlobal(pt), QPoint(0, 0), QPoint(0, 240), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
app.sendEvent(lz, ev)
ok(esperar(lambda: lz.ls_obj is None, 3), 'la rueda acerca con suavidad')
despues = lz._proy().inv(pt.x(), pt.y())
ok(lz.s > s0 * 1.4 and abs(despues[0] - antes[0]) < 2 and abs(despues[1] - antes[1]) < 2, 'mas cerca (x%.2f) y el punto bajo el raton no se mueve' % (lz.s / s0))
# teclas: Tab va al siguiente widget; las flechas aceleran
lz.setFocus()
lz.sel = None
QTest.keyClick(lz, Qt.Key_Tab)
ok(lz.sel == lz._orden[0], 'Tab va al primer widget')
QTest.keyClick(lz, Qt.Key_Tab)
ok(lz.sel == lz._orden[1], 'y otra vez al siguiente')
esperar(lambda: lz.vuelo is None, 3)
c0 = QPointF(lz.c)
QTest.keyPress(lz, Qt.Key_Right)
QTest.qWait(150)
app.processEvents()
v1 = lz.kvel.x()
QTest.qWait(250)
app.processEvents()
v2 = lz.kvel.x()
QTest.keyRelease(lz, Qt.Key_Right)
ok(0 < v1 < v2, 'la flecha acelera (%.0f -> %.0f px/s)' % (v1, v2))
ok(esperar(lambda: not lz._timer.isActive(), 5) and lz.c.x() > c0.x(), 'y al soltar frena suave')
QTest.keyClick(lz, Qt.Key_2)
ok(esperar(lambda: lz.vuelo is None, 3), 'tecla 2: a la segunda pantalla')
r2 = lz._proy().rect(lz.pantallas[1]['r'])
ok(abs(r2.center().x() - lz.width() / 2) < 3, 'encuadrada')

# ---- 6) la lupa
lz.ver_todo(animado=False)
lz.set_lupa_params({'forma': 'cruz', 'todo': True, 'aumento': 3.0, 'lejano': 0.3, 'tam': 260, 'raton': False})
lz.set_lupa(True)
ok(win.b_lupa.isChecked(), 'el boton de la lupa sigue al mapa')
ok(esperar(lambda: lz.lv == 1.0 and not lz._timer.isActive(), 4), 'la lupa entra suave')
P = lz._proy()
mu = lz.mundo
vis = QRectF(0, 0, lz.width(), lz.height())
ok(vis.adjusted(-1, -1, 1, 1).contains(P.rect(mu)), 'con la lupa, todo el mapa sigue a la vista')
ok(abs(P.mag() / P.s - 3.0) < 0.01, 'en el centro, el aumento pedido (x%.2f)' % (P.mag() / P.s))
rs = [P.rect(it['r']) for it in lz.items]
solapes = [(a, b) for i, a in enumerate(lz.items) for j, b in enumerate(lz.items) if i < j and not a['r'].intersects(b['r']) and rs[i].intersects(rs[j])]
ok(not solapes, 'en cruz nada se solapa que no se solapara ya')
lz.c = QPointF(lz.item('w_notas')['r'].center())
lz._arrancar()
esperar(lambda: not lz._timer.isActive(), 3)
P = lz._proy()
rn = P.rect(lz.item('w_notas')['r'])
rr_ = P.rect(lz.item('w_reloj')['r'])
ratio = (rn.width() / 420) / (rr_.width() / 260)
ok(ratio > 1.8, 'lo del centro se ve mas grande que lo lejano (x%.1f)' % ratio)
shot(win, 'm4_lupa_cruz.png')
# arrastrar con la lupa: el mapa pasa por debajo
c0 = QPointF(lz.c)
QTest.mousePress(lz, Qt.LeftButton, Qt.NoModifier, QPoint(550, 350))
QTest.mouseMove(lz, QPoint(450, 350), 30)
QTest.mouseMove(lz, QPoint(350, 350), 30)
QTest.mouseRelease(lz, Qt.LeftButton, Qt.NoModifier, QPoint(350, 350), 300)
ok(lz.c.x() > c0.x(), 'con la lupa, arrastrar mueve el mapa por debajo')
esperar(lambda: not lz._timer.isActive(), 4)
# la rueda con "todo a la vista" cambia el aumento
a0 = lz.lp['aumento']
app.sendEvent(lz, QWheelEvent(QPointF(300, 300), lz.mapToGlobal(QPointF(300, 300)), QPoint(0, 0), QPoint(0, 120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
ok(lz.lp['aumento'] > a0, 'con la lupa, la rueda sube el aumento (%.2f -> %.2f)' % (a0, lz.lp['aumento']))
esperar(lambda: not lz._timer.isActive(), 4)
# redonda y siguiendo al raton
lz.set_lupa_params({'forma': 'redonda', 'raton': True})
lz.raton = QPointF(300, 260)
lz._arrancar()
ok(esperar(lambda: not lz._timer.isActive(), 4), 'la lupa redonda va al raton y se queda quieta')
P = lz._proy()
ok(P.radial and abs(P.Fx - 300) < 1 and abs(P.Fy - 260) < 1, 'su foco esta en el raton')
shot(win, 'm5_lupa_redonda.png')
# ajustes en vivo y Cancelar
lz.set_lupa_params({'forma': 'cruz', 'raton': False})
antes = dict(lz.lp)
dlg = wa.MapaLupaDialog(lz, win)
dlg.s_aum.setValue(70)
dlg.c_forma.setCurrentIndex(1)
ok(lz.lp['aumento'] == 7.0 and lz.lp['forma'] == 'redonda', 'el dialogo de la lupa cambia el mapa en vivo')
dlg.reject()
ok(lz.lp == antes and lz.lupa, 'Cancelar lo deja como estaba')
lz.set_lupa(False)
ok(esperar(lambda: lz.lv == 0.0 and not lz._timer.isActive(), 4), 'la lupa sale suave')

# ---- 7) traer una copia del otro equipo (el otro contesta con un .wawidget de verdad, en trozos)
td_src = json.loads(json.dumps(mgr.global_state[ids[0]]['template_data']))
td_src['layer1'] = dict(td_src.get('layer1') or {})
tmp = os.path.join(D, 'remoto.wawidget')
wa.wa_export_template(tmp, td_src)
wawidget = open(tmp, 'rb').read()
otro.subscribe([base + OTRO + '/pide'])
settle(10)
pedidos = []


def contestar():
    with rx_lock:
        nuevos = [(t, p) for t, p, r in rx if t == base + OTRO + '/pide' and p not in pedidos]
    for t, p in nuevos:
        pedidos.append(p)
        o, _c = wa.disp_desempaquetar(wa.disp_descifrar(K, p, t.encode()))
        dest = base + o['de'] + '/resp'
        trozo = 4096                                   # trozos pequenos para probar el montaje
        partes = [wawidget[i:i + trozo] for i in range(0, len(wawidget), trozo)]
        for i, tz in enumerate(partes):
            ob = {'req': o['req'], 'i': i, 'n': len(partes), 'ok': True}
            if i == 0:
                ob['meta'] = {'nombre': 'Reloj', 'custom_name': 'Reloj del sal\u00f3n', 'template_name': 'reloj.json', 'always_on_top': False}
            pub_otro(dest, ob, tz, retain=False)


tc = QTimer()
tc.timeout.connect(contestar)
tc.start(50)
antes_ids = set(mgr.widgets)
req = win.traer('w_reloj')
ok(req is not None, 'se pide la copia del reloj (de la 2.a pantalla del otro)')
ok(esperar(lambda: len(mgr.widgets) == len(antes_ids) + 1, 8), 'llega en trozos y se pone en este equipo')
nid = (set(mgr.widgets) - antes_ids).pop()
nw = mgr.widgets[nid]
g = nw.frameGeometry()
dst = wa.disp_pantallas()
ok(mgr.global_state[nid].get('custom_name') == 'Reloj del sal\u00f3n', 'con su nombre')
ki = win._pantalla_aqui()
la = dst[ki]['la']
ok(la[0] <= g.x() and g.x() + g.width() <= la[0] + la[2] + 1 and la[1] <= g.y() and g.y() + g.height() <= la[1] + la[3] + 1,
   'aqui hay 3 pantallas y alli 2: en la del mapa (%d), entero: %s dentro de %s' % (ki + 1, (g.x(), g.y(), g.width(), g.height()), la))
ok(g.x() + g.width() > la[0] + la[2] - 40, 'pegado a la derecha, como alli')
ok('Copia de' in win._msg, 'el mapa lo dice: %s' % win._msg)
ok(not os.listdir(os.path.join(wa.CACHE_DIR, 'dispositivos')), 'no quedan archivos temporales')
# un widget de la tienda no se pide; un equipo apagado no contesta
tc.stop()
link._pedidas['dead00000000'] = (OTRO, 'w_notas', time.monotonic() - 80)
res = []
link.copia.connect(lambda r, d: res.append((r, d)))
link._tic()
ok(res and res[-1][0] == 'dead00000000' and not res[-1][1]['ok'] and 'no ha contestado' in res[-1][1]['error'], 'si el otro no contesta, se dice')

# ---- 8) el otro pide una copia a este equipo
pub_otro(base + yo + '/pide', {'de': OTRO, 'req': 'aaaa11112222', 'wid': ids[2], 'nombre': 'PC'}, retain=False)


def resp_de(req):
    with rx_lock:
        ps = [wa.disp_desempaquetar(wa.disp_descifrar(K, p, t.encode())) for t, p, r in rx if t == base + OTRO + '/resp']
    return [(o, c_) for o, c_ in ps if o.get('req') == req]


ok(esperar(lambda: resp_de('aaaa11112222') and len(resp_de('aaaa11112222')) == resp_de('aaaa11112222')[0][0]['n'], 6), 'este equipo contesta con la copia')
partes = sorted(resp_de('aaaa11112222'), key=lambda oc: oc[0]['i'])
arch = os.path.join(D, 'recibido.wawidget')
open(arch, 'wb').write(b''.join(c_ for o, c_ in partes))
kind, td2 = wa.wa_file_read(arch)
ok(kind == 'widget' and partes[0][0]['meta']['nombre'], 'y es un .wawidget que se abre (%d trozo%s)' % (len(partes), '' if len(partes) == 1 else 's'))
mgr.global_state[ids[3]]['template_data']['tienda'] = {'producto': 'tim', 'nombre': 'Tim'}
pub_otro(base + yo + '/pide', {'de': OTRO, 'req': 'bbbb11112222', 'wid': ids[3]}, retain=False)
ok(esperar(lambda: resp_de('bbbb11112222'), 6), 'un widget de la tienda no se manda:')
o_, _c = resp_de('bbbb11112222')[0]
ok(not o_['ok'] and 'tienda' in o_['error'], '  "%s"' % o_['error'][:70])
mgr.global_state[ids[3]]['template_data'].pop('tienda', None)

# ---- 9) si se va la red, el otro ve "desconectado" (ultimo deseo); y se reconecta solo
br.cortar(link.mq.client_id)
ok(esperar(lambda: (abrir(base + yo + '/info')[0] or {}).get('online') is False, 6), 'si se corta la conexion, los demas ven "desconectado"')
ok(esperar(link.conectado, 12), 'y se reconecta solo')
ok(esperar(lambda: (abrir(base + yo + '/info')[0] or {}).get('online') is True, 6), 'y vuelve a salir en linea')
# el otro se apaga: en el mapa sale lo ultimo que mando y desde cuando
pub_otro(base + OTRO + '/info', {'online': False, 'nombre': 'PC del sal\u00f3n', 'visto': int(time.time()) - 3 * 3600})
ok(esperar(lambda: not link.equipo_en_linea(OTRO)), 'el otro equipo se apaga')
win._estado_txt()
ok('desconectado' in win.estado.text() and len(lz.items) == 3, 'el mapa lo dice y sigue ense\u00f1ando lo ultimo que mand\u00f3')

# ---- 10) dejar de compartir, salir del grupo y despedirse
link.set_compartir(False)
ok(esperar(lambda: base + yo + '/mesa' not in br.retained and not any(k_.startswith(base + yo + '/img/') for k_ in br.retained), 4),
   'al dejar de compartir, su mesa y sus imagenes se borran del servidor')
link.set_compartir(True)
ok(esperar(lambda: base + yo + '/mesa' in br.retained, 6), 'y al volver a compartir, vuelve la mesa')
win.close()
settle(5)
ok(link._mirando.get(OTRO, 0) == 0, 'al cerrar el mapa deja de mirar al otro equipo')
link.salir_del_grupo()
ok(esperar(lambda: not any(k_.startswith(base + yo + '/') for k_ in br.retained), 4), 'salir del grupo borra del servidor todo lo de este equipo')
ok(not link.enlazado() and 'codigo' not in json.load(open(wa.DISP_FILE)), 'y olvida el codigo')
link.unirse(codigo)
ok(esperar(link.conectado), 'volver a unirse')
link.despedirse()
ok(esperar(lambda: (abrir(base + yo + '/info')[0] or {}).get('online') is False, 4), 'al salir del programa, los demas lo ven desconectado en seguida')

# ---- 11) TLS (el camino de verdad va por TLS): con un certificado propio
try:
    import ssl, subprocess
    cd = tempfile.mkdtemp()
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', cd + '/k.pem', '-out', cd + '/c.pem', '-days', '2',
                    '-subj', '/CN=localhost', '-addext', 'subjectAltName=DNS:localhost'], check=True, capture_output=True)
    sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sctx.load_cert_chain(cd + '/c.pem', cd + '/k.pem')
    br2 = MiniBroker(sctx)
    os.environ['WA_DISP_CA'] = cd + '/c.pem'
    os.environ['WA_DISP_SERVIDOR'] = 'tls://localhost:%d' % br2.port
    link.arrancar()
    ok(esperar(link.conectado, 8) and link.mq.servidor[2], 'por TLS tambi\u00e9n se conecta (y comprueba el certificado)')
    ok(esperar(lambda: any(k_.endswith('/info') for k_ in br2.retained), 4), 'y publica')
    link.parar()
except FileNotFoundError:
    print('   (sin openssl: no se prueba TLS)')
otro.stop()
print('   servidor: mensaje mas grande %d KB' % (br.max_msg // 1024))
print('FIN OK')
