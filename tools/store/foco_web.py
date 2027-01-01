# foco_web.py - abre el reloj LED como con doble clic en su archivo, le da el foco a su pagina y mira que el programa siga vivo
#   python foco_web.py <carpeta del programa> <archivo.wawidget>      (WA_FILTRO=1: ademas, el filtro de eventos de antes del pack 283)
import sys, os, time
sys.path.insert(0, sys.argv[1]); ARCH = os.path.abspath(sys.argv[2]); sys.argv = [os.path.join(sys.argv[1], 'widget_arena.py')]
os.environ.setdefault('WA_NO_FONT_PROMPT', '1'); os.environ.setdefault('WA_OFFLINE', '1')
import faulthandler; faulthandler.enable()
import widget_arena as wa
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QObject, Qt, QEvent, QPointF
from PySide6.QtGui import QMouseEvent
app = QApplication.instance() or QApplication([])


def espera(s):
    t = time.monotonic()
    while time.monotonic() - t < s:
        app.processEvents(); time.sleep(0.01)


def clic(o):
    """Un clic: en Windows, del sistema (como el de una persona)."""
    p = o.rect().center(); g = o.mapToGlobal(p)
    if sys.platform == 'win32':
        import ctypes
        u, r = ctypes.windll.user32, o.devicePixelRatioF()
        u.SetCursorPos(int(g.x() * r), int(g.y() * r)); u.mouse_event(2, 0, 0, 0, 0); u.mouse_event(4, 0, 0, 0, 0)
        return
    for t, b in ((QEvent.MouseButtonPress, Qt.LeftButton), (QEvent.MouseButtonRelease, Qt.NoButton)):
        app.sendEvent(o, QMouseEvent(t, QPointF(p), QPointF(g), Qt.LeftButton, b, Qt.NoModifier))


class F(QObject):
    def eventFilter(self, o, e):
        return False


for n in ('warning', 'information', 'critical', 'question'):
    setattr(wa.QMessageBox, n, staticmethod(lambda *a, **k: wa.QMessageBox.Yes))
if os.environ.get('WA_FILTRO'):
    f = F(); app.installEventFilter(f)
mgr = wa.WidgetManager(app, None); mgr._osd = lambda *a, **k: None; espera(3)
antes = set(mgr.widgets)
mgr.open_from_shell(ARCH)
espera(5)
nuevos = [q for q in mgr.widgets if q not in antes]
assert len(nuevos) == 1, nuevos
w = mgr.widgets[nuevos[0]]
for _ in range(3):
    w.activateWindow(); w.layer2_web.setFocus(); espera(1)
    o = w.layer2_web.focusProxy() or w.layer2_web
    clic(o); espera(1)
    w.layer2_web.clearFocus(); espera(0.5)
print('FOCO WEB OK', flush=True)
os._exit(0)
