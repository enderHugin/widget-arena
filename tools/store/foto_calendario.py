# foto_calendario.py - abre de verdad el reloj y los dos calendarios LED del programa y los fotografia (lo usa probar.ps1)
import sys, os, json, time
sys.path.insert(0, sys.argv[1]); sal = sys.argv[2]; sys.argv = [os.path.join(sys.argv[1], 'widget_arena.py')]
os.environ.setdefault('WA_NO_FONT_PROMPT', '1'); os.environ.setdefault('WA_OFFLINE', '1')
import widget_arena as wa
from PySide6.QtWidgets import QApplication, QLabel
from PySide6.QtCore import Qt
app = QApplication.instance() or QApplication([])


def espera(s):
    t = time.monotonic()
    while time.monotonic() - t < s:
        app.processEvents(); time.sleep(0.01)


fo = QLabel(); fo.setStyleSheet('background:#24385a'); fo.setWindowFlags(Qt.FramelessWindowHint); fo.setGeometry(app.primaryScreen().geometry()); fo.show()
mgr = wa.WidgetManager(app, None); mgr._osd = lambda *a, **k: None; espera(3)
for q in list(mgr.widgets):
    mgr.remove_widget(q)
n = []
for nom, x, y in (('Reloj LED', 40, 80), ('Calendario LED (mes)', 480, 60), ('Calendario LED (d\u00eda)', 740, 60)):
    t = json.load(open(os.path.join(wa.TEMPLATES_DIR, nom + '.json'), encoding='utf-8')); a = set(mgr.widgets)
    mgr.add_new_widget(state={'enabled': True, 'always_on_top': True, 'template_name': nom + '.json', 'custom_name': '', 'template_data': t})
    n += [q for q in mgr.widgets if q not in a]; mgr.widgets[n[-1]].move(x, y)
espera(12)
app.primaryScreen().grabWindow(0).save(sal)
r = []
for q in n[1:]:
    mgr.widgets[q].layer2_web.page().runJavaScript("document.getElementById('sq').className+'|'+document.querySelectorAll('.cell .on').length+'|'+getComputedStyle(document.documentElement).getPropertyValue('--hue')", r.append)
espera(3); r.sort(key=lambda v: 'day' in str(v).split('|')[0]); print('CALENDARIOS', r, flush=True)          # las respuestas llegan en cualquier orden
os._exit(0 if len(r) == 2 and 'day' not in str(r[0]).split('|')[0] and 'day' in str(r[1]).split('|')[0] else 1)
