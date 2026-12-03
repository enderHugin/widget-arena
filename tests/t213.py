import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(120, exit=True)
from PySide6.QtGui import QRegion
from PySide6.QtCore import QRect
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
grp = mgr.connector_overlay
ov = list(grp.overlays.values())[0]
ov.setGeometry(0, 0, 400, 300); ov.show(); settle(3)
calls = []
_up = wa.ConnectorOverlay.update
def up(self, *a):
    if self is ov: calls.append('entero' if not a else 'zona')
    return _up(self, *a)
wa.ConnectorOverlay.update = up
ov._paint_ms = 40.0; ov._sync_ms = 40.0            # pintar es caro: hueco de ~90 ms entre fotogramas
gap = max(0.033, min(0.25, 2.2 * 40.0 / 1000.0))
ov._last_req = 0.0
ov.request_update_region(QRegion(QRect(0, 0, 50, 50)))        # ahora
ov.request_update_region(QRegion(QRect(60, 0, 50, 50)))       # espera su hueco (temporizador)
time.sleep(gap + 0.02)
ov.request_update_region(QRegion(QRect(120, 0, 50, 50)))      # ya ha pasado el hueco: ahora (con lo que esperaba)
QTest.qWait(int(gap * 1000) + 120); settle(5)
ok(calls.count('entero') == 0 and calls.count('zona') == 2, 'repintados por zonas: el temporizador que esperaba no repinta la ventana entera despues (%s)' % calls)
calls.clear()
ov._last_req = 0.0
ov.request_update()                                          # entera, ahora
ov.request_update()                                          # espera su hueco
time.sleep(gap + 0.02)
ov.request_update()                                          # ahora otra vez
QTest.qWait(int(gap * 1000) + 120); settle(5)
ok(calls.count('entero') == 2, 'repintados enteros: dos, no tres (%s)' % calls)
calls.clear()
ov._last_req = time.monotonic()
ov.request_update_region(QRegion(QRect(0, 0, 10, 10)))       # espera...
ov.request_update()                                          # ...y se pide entero: cuando toca, entero (una vez)
QTest.qWait(int(gap * 1000) + 120); settle(5)
ok(calls == ['entero'], 'si mientras espera se pide entero, sale entero una vez (%s)' % calls)
wa.ConnectorOverlay.update = _up
print('FIN OK')
