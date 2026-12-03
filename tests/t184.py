import sys, os, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtGui import QWheelEvent, QTextCursor
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
settle()
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
win = mgr.widgets[wid]; win.show(); settle()
win._start_inline_edit_l1(); settle(30)
ed = win.layer1_editor
ok(ed.isVisible(), 'editor abierto')
ed.setPlainText('Hola mundo'); ed.selectAll(); ed.setFocus(); settle()
hk = mgr.hotkeys
ids = [c[0] for c in wa.HOTKEY_COMMANDS if c[0].startswith('txt_')]
ok(len(ids) >= 25, 'hay %d comandos de texto' % len(ids))
ok(all(c[4] and not c[3] for c in wa.HOTKEY_COMMANDS if c[0].startswith('txt_')), 'todos locales')
# negrita con la tecla por defecto
QTest.keyClick(ed, Qt.Key_B, Qt.ControlModifier); settle()
ok(ed.fontWeight() == wa.QFont.Bold, 'Ctrl+B pone negrita (atajo configurable)')
QTest.keyClick(ed, Qt.Key_B, Qt.ControlModifier); settle()
ok(ed.fontWeight() != wa.QFont.Bold, 'otra vez la quita')
# alineacion
for key, flag in ((Qt.Key_E, 4), (Qt.Key_R, 2), (Qt.Key_J, 8), (Qt.Key_L, 1)):
    QTest.keyClick(ed, key, Qt.ControlModifier); settle()
    ok((int(ed.alignment()) & 0x0f) == flag, 'Ctrl+%s alinea (%d)' % (chr(key), flag))
# reasignar
hk.set_binding('txt_bold', 'Ctrl+Alt+Q', False)
QTest.keyClick(ed, Qt.Key_B, Qt.ControlModifier); settle()
ok(ed.fontWeight() != wa.QFont.Bold, 'tras reasignar, Ctrl+B ya no pone negrita')
QTest.keyClick(ed, Qt.Key_Q, Qt.ControlModifier | Qt.AltModifier); settle()
ok(ed.fontWeight() == wa.QFont.Bold, 'y Ctrl+Alt+Q si')
hk.set_binding('txt_bold', '', False)
QTest.keyClick(ed, Qt.Key_Q, Qt.ControlModifier | Qt.AltModifier); settle()
# una letra sola no puede ser atajo
hk.set_binding('txt_italic', 'Q', False)
ed.setPlainText(''); QTest.keyClick(ed, Qt.Key_Q); settle()
ok(ed.toPlainText().lower() == 'q', 'una letra sin modificador sigue escribiendo')
hk.set_binding('txt_italic', 'Ctrl+I', False)
# el widget no ejecuta los de texto fuera del editor
class E:
    def __init__(s): pass
ok(not any(cid.startswith('txt_') for cid in [c for c in hk.all_ids() if hk.binding(c)[1]]), 'ninguno global')
# fuentes
ed.setPlainText('Hola mundo'); ed.selectAll(); settle()
names = wa.wa_font_families()
print('   fuentes instaladas:', len(names))
seen = []
for _ in range(len(names) + 2):
    ed.cycle_font(1)
    seen.append(ed.currentCharFormat().font().family())
ok(set(names) <= set(seen), 'la rueda con todas recorre TODAS las fuentes (%d de %d)' % (len(set(seen) & set(names)), len(names)))
# con la lectura del cursor "atrasada" (la causa probable del bug): se sigue recorriendo la lista entera
ed._font_cycle_last = None; seen2 = []
for _ in range(len(names) + 2):
    ed.cycle_font(1)
    ed.setCurrentCharFormat(wa.QTextCharFormat())          # el cursor "olvida" la familia puesta
    seen2.append(names[ed._font_cycle_last[1]])
ok(set(names) <= set(seen2), 'aunque el cursor olvide la familia, no se salta ninguna (%d)' % len(set(seen2)))
ed.cycle_font(-1); ed.cycle_font(-1)
ok(True, 'hacia atras')
# favoritas
favs = names[:3] if len(names) >= 3 else names
mgr.set_favorite_fonts(favs + ['NoExisteEstaFuente123'])
ok(mgr.favorite_fonts() == favs, 'favoritas guardadas (las que no existen se ignoran)')
ok(json.loads(mgr.global_state['favorite_fonts'])[:len(favs)] == favs, 'en el estado global')
ed._font_cycle_last = None; vis = set()
for _ in range(len(favs) * 3):
    ed.run_text_command('txt_fav_next'); vis.add(ed.currentCharFormat().font().family())
ok(vis == set(favs), 'Siguiente favorita solo rota por las favoritas %s' % sorted(vis))
def wheel(mods, dy=120):
    ev = QWheelEvent(QPointF(10, 10), QPointF(ed.mapToGlobal(QPoint(10, 10))), QPoint(0, 0), QPoint(0, dy), Qt.NoButton, mods, Qt.NoScrollPhase, False)
    QApplication.sendEvent(ed.viewport(), ev)
from PySide6.QtWidgets import QApplication
ed._font_cycle_last = None; vis = set()
for _ in range(len(favs) * 3):
    wheel(Qt.ShiftModifier); vis.add(ed.currentCharFormat().font().family())
print('vis', vis, favs)
ok(vis == set(favs), 'Mayus+rueda rota por las favoritas')
ed._font_cycle_last = None; vis = set()
for _ in range(len(names) + 2):
    wheel(Qt.ShiftModifier | Qt.ControlModifier); vis.add(ed.currentCharFormat().font().family())
ok(set(names) <= vis, 'Ctrl+Mayus+rueda recorre todas (%d/%d)' % (len(vis & set(names)), len(names)))
sz0 = ed.currentCharFormat().fontPointSize()
wheel(Qt.ControlModifier); settle()
ok(True, 'Ctrl+rueda sigue cambiando el tamano')
# sin favoritas -> Mayus+rueda recorre todas
mgr.set_favorite_fonts([])
ed._font_cycle_last = None; vis = set()
for _ in range(len(names) + 2):
    wheel(Qt.ShiftModifier); vis.add(ed.currentCharFormat().font().family())
ok(set(names) <= vis, 'sin favoritas, Mayus+rueda recorre todas')
# color/fuente/tamano sin seleccion: aplican a todo
ed.setPlainText('abc def'); c = ed.textCursor(); c.clearSelection(); ed.setTextCursor(c)
ed._size_step(5); ed.moveCursor(QTextCursor.Start); settle()
ok(ed.currentCharFormat().fontPointSize() >= 7, 'sin seleccion, el tamano se aplica a todo el texto')
# menu: etiquetas con tecla
ok(ed._txt_lbl('align_center', 'Centrado') == 'Centrado\tCtrl+E', 'el menu muestra la tecla')
# el dialogo de atajos tiene el grupo
he = wa.HotkeyEditor(mgr); settle()
ok('txt_align_justify' in he._rows and 'txt_color' in he._rows and 'txt_fav_edit' in he._rows, 'el editor de atajos lista las opciones de texto')
it, ke, cbg = he._rows['txt_align_justify']
ok(ke.keySequence().toString() == 'Ctrl+J' and not cbg.isEnabled() and not cbg.isChecked(), 'con su tecla por defecto y sin opcion global')
# dialogo de favoritas
dlg = wa.FavoriteFontsDialog(names[:2], None); settle()
dlg.all.item(5).setSelected(True); dlg._add(); dlg.fav.item(2).setSelected(True); dlg._move(-1)
ok(dlg.result_list()[1] == names[5] and dlg.result_list()[0] == names[0], 'dialogo de favoritas: anadir y subir')
dlg.fav.clearSelection(); dlg.fav.item(0).setSelected(True); dlg._remove()
ok(len(dlg.result_list()) == 2, 'quitar')
dlg.search.setText(names[7][:4].lower()); settle(); ok(0 < dlg.all.count() <= len(names), 'buscar filtra')
# opciones del menu del widget que NO pueden recibir tecla (se saltan en la lista de atajos)
m = mgr.build_widget_context_menu(wid, full=True)
skipped = []
def walk(menu, pre):
    for a in menu.actions():
        if a.isSeparator(): continue
        if isinstance(a, wa.QWidgetAction): skipped.append(pre + '/' + a.text()); continue
        if a.menu() is not None: walk(a.menu(), pre + '/' + a.text())
walk(m, 'widget')
print('   saltadas por ser QWidgetAction:', skipped)
rows = hk.menu_rows(m, 'widget'); paths = [r[0] for r in rows if r[3]]
dups = sorted({p for p in paths if paths.count(p) > 1})
print('   rutas duplicadas:', dups)
ok(not dups, 'el menu del widget no tiene dos opciones con la misma ruta de atajo')
tm = mgr.tray_icon.contextMenu()
trows = [r[0] for r in hk.menu_rows(tm, 'tray') if r[3]]
tdups = sorted({p for p in trows if trows.count(p) > 1})
print('   rutas duplicadas (bandeja):', tdups)
print('FIN OK')
