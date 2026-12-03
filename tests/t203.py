import sys, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
from PySide6.QtWidgets import QColorDialog, QApplication
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
wid2 = mgr.add_new_widget(); wid3 = mgr.add_new_widget(); settle()
A, B, C = (mgr.widgets[w] for w in (wid, wid2, wid3))
A.move(40, 60); B.move(500, 80); C.move(250, 500); settle()
a1 = mgr.add_arrow(wid, wid2); a2 = mgr.add_arrow(wid, wid3); settle()
mgr._note_hit_at = lambda pos: None                 # nadie con el cursor encima: en modo "como los cables" estan ocultas
def items(): return {i['id']: i for i in mgr.arrow_items()}
ok(mgr.arrow_style_general()['mode'] == 'hover' and not items(), 'de partida: flechas ocultas (nadie encima)')
res = {}
def later(ms, fn):
    QTimer.singleShot(ms, fn)
def modal(): return QApplication.activeModalWidget()
# ---- 1) aspecto general, en vivo
def g_during():
    d = modal(); settle(3)
    res['g_shown'] = set(items())
    d._ctl['w_near'].setValue(9.5); d._ctl['dash'].setCurrentIndex(d._ctl['dash'].findData('dot')); QTest.qWait(120)
    it = items()
    res['g_live'] = (it[a1]['style']['dash'], it[a2]['style']['dash'])
    res['g_saved'] = mgr.global_state.get('arrow_style')
    d.reject()
before = mgr.global_state.get('arrow_style')
later(150, g_during); mgr.edit_arrow_style(); settle()
ok(res['g_shown'] == {a1, a2}, 'al abrir el aspecto general se ven todas las flechas aunque esten en modo "al pasar el raton"')
ok(res['g_live'] == ('dot', 'dot'), 'cada cambio se ve en las flechas en el momento (trazo a puntos)')
ok(res['g_saved'] == before, '... sin guardar nada todavia')
ok(not items() and mgr.arrow_style_general()['dash'] == 'solid', 'Cancelar: todo como estaba (y vuelven a ocultarse)')
# ---- 2) una flecha, en vivo
def o_during():
    d = modal(); settle(3)
    res['o_shown'] = set(items())
    d._ctl['glow'].setValue(77); QTest.qWait(120)
    it = items()
    res['o_live'] = (it[a1]['style']['glow'], it.get(a2, {}).get('style', {}).get('glow'))
    d.accept()
later(150, o_during); mgr.edit_arrow_style_of(wid, a1); settle()
ok(res['o_shown'] == {a1}, 'al retocar una flecha se ve esa flecha')
ok(res['o_live'][0] == 77 and res['o_live'][1] in (None, 0), 'su cambio se ve en el momento, solo en ella')
ok(mgr.arrow_get(wid, a1)['style'].get('glow') == 77, 'Aceptar: queda guardado')
# ---- 3) selector de color en vivo (y cancelar el color)
def c_during():
    d = modal(); settle(3)
    def in_color():
        cd = modal(); cd.setCurrentColor(QColor('#12ab34')); QTest.qWait(120)
        res['c_live'] = items()[a1]['style']['color']
        cd.reject()
    later(100, in_color)
    d._ctl['color'].click(); QTest.qWait(80)
    res['c_after'] = items()[a1]['style']['color']
    d.reject()
orig_col = mgr.arrow_effective_style(mgr.arrow_get(wid, a1))['color']
later(150, c_during); mgr.edit_arrow_style_of(wid, a1); settle()
ok(res['c_live'] == '#12ab34', 'mientras se elige un color, la flecha ya lo lleva')
ok(res['c_after'] == orig_col, 'cancelar el selector de color lo deja como estaba')
# ---- 4) tipos, en vivo
mgr.arrow_set_type(wid, a2, 'rayas'); settle()
def t_during():
    d = modal(); settle(3)
    res['t_shown'] = set(items())
    row = [i for i, t in enumerate(d.types) if t['id'] == 'rayas'][0]
    d.lst.setCurrentRow(row)
    def in_style():
        sd = modal(); sd._ctl['w_near'].setValue(11.0); QTest.qWait(120)
        it = items(); res['t_live'] = (it[a2]['style']['w_near'], it[a1]['style']['w_near'])
        sd.accept()
    later(100, in_style)
    d._edit(); QTest.qWait(80)
    res['t_after_edit'] = items()[a2]['style']['w_near']
    d.reject()
later(150, t_during); mgr.edit_arrow_types(); settle()
ok(res['t_shown'] == {a1, a2}, 'en el navegador de tipos se ven las flechas')
ok(res['t_live'][0] == 11.0 and res['t_live'][1] != 11.0, 'editar el aspecto de un tipo cambia en el momento sus flechas (y solo las suyas)')
ok(res['t_after_edit'] == 11.0, 'aceptado el aspecto, sigue viendose mientras el navegador esta abierto')
ok(mgr.arrow_effective_style(mgr.arrow_get(wid, a2))['w_near'] != 11.0, 'cancelar el navegador: el tipo queda como estaba')
# ---- 5) girar un angulo, en vivo
base = float(A.current_template_data['layer2'].get('rotation', 0) or 0)
dlg = wa.RotateLiveDialog(A)
dlg.show(); dlg.sp.setValue(30.0); QTest.qWait(80)
ok(abs(float(A.current_template_data['layer2']['rotation']) - (base + 30) % 360) < 0.01, 'girar: el widget gira mientras se elige el angulo')
dlg.reject(); settle()
ok(abs(float(A.current_template_data['layer2']['rotation']) - base) < 0.01, 'Cancelar: vuelve a su angulo')
dlg = wa.RotateLiveDialog(A); dlg.show(); dlg.sl.setValue(-45); QTest.qWait(80); dlg.accept(); settle()
ok(abs(float(A.current_template_data['layer2']['rotation']) - (base - 45) % 360) < 0.01, 'Aceptar: se queda girado (tambien con la barra)')
# ---- 6) fuente predeterminada, en vivo
orig_font = wa.font_cfg().get('default_font')
fd = wa.FontChooserDialog(mgr); fd.show(); settle()
other = [rb for rb, fam, _l, _w in fd.opts if fam != orig_font and not rb.isChecked()][0]
refreshed = [0]; _fr = mgr.font_refresh_widgets
mgr.font_refresh_widgets = lambda *a: (refreshed.__setitem__(0, refreshed[0] + 1), _fr(*a))[1]
other.setChecked(True); QTest.qWait(350)
ok(wa.font_cfg().get('default_font') == fd.chosen() != orig_font and refreshed[0] >= 1, 'fuente: las notas cambian de fuente en el momento')
fd.close(); settle()
ok(wa.font_cfg().get('default_font') == orig_font, 'cerrar sin aceptar: la fuente vuelve a ser la de antes')
print('FIN OK')
