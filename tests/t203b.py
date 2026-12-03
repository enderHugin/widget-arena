import sys
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(120, exit=True)
from PySide6.QtWidgets import QApplication, QListWidget, QPushButton
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
td = mgr.global_state[wid]['template_data']
td['layer2'] = dict(td.get('layer2', {}), type='png', content=os.path.join(os.environ['WA_REPO'], 'assets', 'icon.png'))
mgr.widgets[wid].load_template_data(td); settle()
L = lambda: mgr.global_state[wid]['template_data']['layer2']
ok('base_hue' not in L(), 'imagen sin color base')
res = {}
loads = [0]; _ld = mgr.widgets[wid].load_template_data
mgr.widgets[wid].load_template_data = lambda d: (loads.__setitem__(0, loads[0] + 1), _ld(d))[1]
def during():
    d = QApplication.activeModalWidget(); settle(3)
    lst = d.findChild(QListWidget)
    for i in range(lst.count()):
        if lst.item(i).data(Qt.UserRole) == wid: lst.item(i).setCheckState(Qt.Checked)
    btn = [b for b in d.findChildren(QPushButton) if b.text().startswith('Elegir color')][0]
    def in_color():
        cd = QApplication.activeModalWidget(); cd.setCurrentColor(QColor('#3080ff')); QTest.qWait(250)
        res['live'] = L().get('base_hue'); res['loads'] = loads[0]
        cd.reject()
    QTimer.singleShot(100, in_color)
    btn.click(); QTest.qWait(50)
    res['after'] = L().get('base_hue')
    d.reject()
QTimer.singleShot(150, during); mgr._bulk_edit_base_hue(); settle()
ok(res['live'] == QColor('#3080ff').hsvHue() and res['loads'] >= 1, 'color base: la imagen marcada cambia mientras se elige el color (tono %s)' % res['live'])
ok(res['after'] is None and 'base_hue' not in L(), 'cancelar el color: la imagen queda como estaba')
print('FIN OK')
