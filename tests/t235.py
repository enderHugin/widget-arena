# t235.py
# [PACK235] Al abrir un archivo desde fuera (doble clic, o el programa ya abierto que recibe el archivo), lo que sale se pone delante.
# En Windows: el arranque que pasa el archivo deja al otro ponerse delante (AllowSetForegroundWindow), y la ventana nueva sube con
# SetWindowPos (arriba del todo y otra vez normal). Aqui se comprueba la logica (y las llamadas al sistema, con un user32 de mentira).
import sys, os, tempfile, json, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtWidgets import QMessageBox, QDialog, QLabel, QVBoxLayout
from PySide6.QtCore import Qt
from ctypes import wintypes
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
mgr._osd = lambda t, *a, **k: None
avisos = []
QMessageBox.warning = staticmethod(lambda parent, title, text, *a, **k: avisos.append((title, text)) or QMessageBox.Ok)
tmp = tempfile.mkdtemp(prefix='t235_')

llamadas = []
_real_btf = wa.bring_to_front
def espia(w, focus=True):
    llamadas.append((w, focus))
    return _real_btf(w, focus)
wa.bring_to_front = espia

# un .wawidget de un widget normal (exportado de uno de fabrica)
wid0 = list(mgr.widgets)[0]
td = json.loads(json.dumps(mgr.global_state[wid0]['template_data']))
waw = os.path.join(tmp, 'Mi widget.wawidget')
wa.wa_export_template(waw, mgr._sample_td(td), 'widget', wa.WA_FILTER['widget'])
ok(os.path.exists(waw), 'un .wawidget para abrir')

# 1) doble clic (o pasado al programa abierto): el widget nuevo, delante, sin quitar el teclado
antes = set(mgr.widgets)
mgr.open_from_shell(waw)
settle(10)
nv = [w for w in mgr.widgets if w not in antes]
ok(len(nv) == 1, 'sale el widget')
w = mgr.widgets[nv[0]]
mias = [f for (o, f) in llamadas if o is w]
ok(mias and not any(mias), 'el widget nuevo se pone delante, sin quitarle el teclado a nadie (%d veces)' % len(mias))

# 2) una ventana que pregunta, mientras se abre: delante y con el teclado
llamadas.clear()
d = QDialog()
d.setWindowTitle('pregunta')
QVBoxLayout(d).addWidget(QLabel('hola'))
d.show()
settle(5)
ok((d, True) in llamadas, 'una ventana que sale mientras se abre el archivo: delante y con el teclado')
d.close()

# 3) pasado ese momento, ya no se toca nada
llamadas.clear()
mgr._shell_front_until = 0.0
d2 = QDialog()
d2.show()
settle(5)
ok(not llamadas, 'luego, las ventanas salen como siempre')
d2.close()

# 4) Windows (con un user32 de mentira): las llamadas al sistema
class FakeFn:
    def __init__(self, name, log): self.name, self.log, self.argtypes, self.restype = name, log, None, None
    def __call__(self, *a):
        self.log.append((self.name, tuple(getattr(x, 'value', x) for x in a)))
        return 1
class FakeU32:
    def __init__(self): self.log = []
    def __getattr__(self, n):
        f = FakeFn(n, self.log)
        setattr(self, n, f)
        return f
fake = FakeU32()
_plat, _u32 = sys.platform, wa._user32_cached
sys.platform = 'win32'
wa._user32_cached = lambda: fake
try:
    ok(wa._win_allow_foreground() and fake.log[-1] == ('AllowSetForegroundWindow', (0xFFFFFFFF,)),
       'Windows: quien pasa el archivo deja al programa abierto ponerse delante (AllowSetForegroundWindow(ASFW_ANY))')
    TOP, NOTOP = wintypes.HWND(-1).value, wintypes.HWND(-2).value
    fake.log.clear()
    d3 = QDialog(); d3.show(); settle(3)
    _real_btf(d3, True)
    pos = [a[1] for a in fake.log if a[0] == 'SetWindowPos']
    ok([p[1] for p in pos] == [TOP, NOTOP] and pos[0][0] == int(d3.winId()) and any(a[0] == 'SetForegroundWindow' for a in fake.log),
       'Windows: una ventana normal sube arriba del todo y vuelve a normal (queda delante), y se lleva el teclado')
    fake.log.clear()
    d3.setWindowFlag(Qt.WindowStaysOnTopHint, True); d3.show(); settle(3)
    _real_btf(d3, False)
    pos = [a[1] for a in fake.log if a[0] == 'SetWindowPos']
    ok([p[1] for p in pos] == [TOP] and not any(a[0] == 'SetForegroundWindow' for a in fake.log),
       'Windows: una "siempre encima" sigue siempre encima; sin teclado, no se lo quita a nadie')
    fake.log.clear()
    d3.setWindowFlag(Qt.WindowStaysOnTopHint, False); d3.setWindowFlag(Qt.WindowStaysOnBottomHint, True); d3.show(); settle(3)
    fake.log.clear()
    r = _real_btf(d3, True)
    ok(not r and not fake.log, 'Windows: las que viven abajo (pegadas al escritorio) se quedan abajo %s' % fake.log)
    d3.close()
finally:
    sys.platform = _plat
    wa._user32_cached = _u32
ok(not wa._win_allow_foreground(), 'fuera de Windows no hace nada')
wa.bring_to_front = _real_btf
ok(not avisos, 'sin avisos: %s' % avisos)
print('FIN OK')
