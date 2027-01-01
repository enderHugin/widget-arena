# t283.py
# [PACK283] Una sola version, la de las tiendas: ningun filtro de eventos de toda la aplicacion que se quede puesto (tumbaba el programa con
# el reloj LED), lo abierto desde fuera sale delante igual, y en la Store no se baja ni se cambia codigo del programa.
import sys, os, time
D = sys.argv[1]
open(os.path.join(D, 'store.txt'), 'w').write('prueba\n')
from PySide6.QtWidgets import QApplication as _QA
puestos = []
_bueno = _QA.installEventFilter
_QA.installEventFilter = lambda self, f: (puestos.append(type(f).__name__), _bueno(self, f))[1]
exec(open(D + '/head.py').read())


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def espera(s):
    t = time.monotonic()
    while time.monotonic() - t < s:
        app.processEvents()
        time.sleep(0.01)


ok(wa.STORE, 'modo Store')
import urllib.request
pedidas = []
urllib.request.OpenerDirector.open = lambda self, r, *a, **k: pedidas.append(getattr(r, 'full_url', r)) or (_ for _ in ()).throw(OSError('no'))
for nom, fn in (('bajar el actualizador', lambda: (sys.modules.__setitem__('pyi_update', None), wa._pyi_update_module())),
                ('instalar una version', lambda: wa.update_apply({})), ('volver a la anterior', wa.update_rollback)):
    try:
        fn()
        raise SystemExit('FALLO: ' + nom)
    except RuntimeError as e:
        ok('Microsoft Store' in str(e), 'en la Store no se puede: ' + nom)
sys.modules.pop('pyi_update', None)
ok(not pedidas, 'y no se pide nada a internet')

mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
espera(0.5)
delante = []
wa.bring_to_front = lambda w, f=True: delante.append((w, f))
mgr._shell_front_until = time.monotonic() + 1.5
mgr.load_anything = lambda p, place=True: None
mgr.open_from_shell(__file__)
d = wa.QDialog(); d.show()
espera(0.4)
ok(any(x is d and f for x, f in delante), 'una pregunta que sale al abrir un archivo: delante y con el teclado')
n = len(delante)
mgr._shell_front_until = 0.0
espera(0.2)
ok(not mgr._front_filter._t.isActive(), 'pasado el rato, deja de mirar')
d2 = wa.QDialog(); d2.show(); espera(0.3)
ok(len(delante) == n, 'y lo que se abre despues no se toca')

# fuera de la Store: el atajo secreto, sin filtro
wa.STORE = False
ctl = mgr._updates_ctl()
ok(not [f for f in ctl.ui._keep if type(f).__name__ == '_Secret'], 'el filtro del actualizador se ha quitado')
ok(mgr._upd_secret.key() == wa.QKeySequence('Ctrl+Shift+Alt+F12') and mgr._upd_secret.context() == wa.Qt.ApplicationShortcut, 'su atajo sigue, como atajo normal')
ok([p for p in puestos if p != '_Secret'] == [], 'ningun otro filtro de toda la aplicacion: %s' % puestos)
print('FIN OK'); sys.stdout.flush(); os._exit(0)
