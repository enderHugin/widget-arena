import sys, json, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
D0 = wa.ARROW_DEFAULTS
ok((D0['hover_op'], D0['hover_delay'], D0['move_op'], D0['move_hold'], D0['fade_in'], D0['fade_out']) == (35, 80, 100, 600, 150, 220), 'valores como los cables: 35 %, 80 ms, 100 %, 600 ms, 150/220 ms')
ok(mgr.arrow_style_general()['mode'] == 'hover', 'modo: como los cables')
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
wid2 = mgr.add_new_widget(); wid3 = mgr.add_new_widget(); wid4 = mgr.add_new_widget(); settle()
A, B, C, X = (mgr.widgets[w] for w in (wid, wid2, wid3, wid4))
A.move(40, 40); B.move(600, 380); C.move(60, 600); X.move(900, 60); settle()
aid = mgr.add_arrow(wid, wid2); settle()
HOV = [None]
mgr._note_hit_at = lambda pos: HOV[0]          # el cursor "esta" sobre este widget
def lvl(a=None):
    a = a or aid
    its = [i for i in mgr.arrow_items() if i['id'] == a]
    return its[0]['fade'] if its else 0.0
def wait(ms):
    t0 = time.monotonic()
    while (time.monotonic() - t0) * 1000 < ms:
        lvl(); QTest.qWait(15)
ok(lvl() == 0.0, 'sin cursor encima ni arrastre: oculta')
# moverse o "entrar" ya no la enciende (solo el cursor de verdad y el arrastre)
B.move(610, 390); settle(); A._is_hovered = True; wait(80)
ok(lvl() == 0.0, 'mover un widget por programa o un evento de entrar suelto no la enciende')
A._is_hovered = False
HOV[0] = wid; v0 = lvl(); ok(v0 == 0.0, 'el cursor acaba de llegar: espera (80 ms) como los cables')
wait(140); v1 = lvl(); ok(0.0 < v1 < 0.35, 'luego aparece con fundido (%.3f)' % v1)
wait(250); v2 = lvl(); ok(abs(v2 - 0.35) < 0.01, 'y se queda tenue al 35 %% (%.3f)' % v2)
it = [i for i in mgr.arrow_items() if i['id'] == aid][0]
ok(abs(it['style']['op_near'] - D0['op_near'] * 0.35) < 1.5, 'su opacidad se multiplica por la de hover')
HOV[0] = wid2; wait(400); ok(abs(lvl() - 0.35) < 0.01, 'tambien con el cursor sobre el destino')
HOV[0] = wid4; wait(120); v3 = lvl(); ok(0.0 <= v3 < 0.35, 'cursor sobre otro widget: se desvanece (%.3f)' % v3)
wait(250); ok(lvl() == 0.0, 'y desaparece')
HOV[0] = None
# arrastre: plena opacidad, se queda un momento al soltar y se desvanece
A._is_window_dragging = True; wait(200); ok(lvl() == 1.0, 'mientras se arrastra uno de sus widgets: opacidad plena')
A._is_window_dragging = False; wait(300); ok(lvl() == 1.0, 'al soltar sigue un momento (600 ms)')
wait(500); v4 = lvl(); ok(v4 < 1.0, 'luego se desvanece (%.3f)' % v4)
wait(300); ok(lvl() == 0.0, 'y desaparece')
# arrastrar al padre muestra las flechas de sus hijos (se mueven con el)
mgr.set_parent_link(wid3, wid) if hasattr(mgr, 'set_parent_link') else None; settle()
cid = mgr.add_arrow(wid3, wid4); settle()
if mgr.global_state[wid3].get('parent_id') == wid:
    A._is_window_dragging = True; wait(200); ok(lvl(cid) == 1.0, 'arrastrar al padre muestra tambien las flechas de sus hijos'); A._is_window_dragging = False; wait(1000)
# todo editable
g = mgr.arrow_style_general(); g.update({'hover_op': 80, 'hover_delay': 0, 'fade_in': 0, 'fade_out': 0}); mgr.set_arrow_style_general(g)
HOV[0] = wid; ok(lvl() == 0.8, 'opacidad de hover editable (80 %), sin espera ni fundido: al instante')
HOV[0] = None; ok(lvl() == 0.0, 'sin fundido de salida: desaparece al instante')
g['move_op'] = 60; mgr.set_arrow_style_general(g); A._is_window_dragging = True; ok(lvl() == 0.6, 'opacidad al arrastrar editable (60 %)'); A._is_window_dragging = False
g['mode'] = 'always'; mgr.set_arrow_style_general(g); wait(700); ok(lvl() == 1.0, '"Siempre visibles": siempre al 100 %')
g['mode'] = 'never'; mgr.set_arrow_style_general(g); ok(lvl() == 0.0, '"Ocultas": nunca')
# dialogos
dg = wa.ArrowStyleDialog(dict(D0), None, "x", general=True)
ok(all(k in dg._ctl for k in ('hover_op', 'hover_delay', 'move_op', 'move_hold', 'fade_in', 'fade_out')), 'el aspecto general tiene la pestaña Visibilidad')
dg._ctl['hover_op'].setValue(55); ok(dg.values()['hover_op'] == 55, 'y recoge sus valores')
dp = wa.ArrowStyleDialog(dict(D0), None, "y", on_reset=True)
ok(not any(k in dp._ctl for k in ('hover_op', 'move_op')), 'el de una flecha o un tipo no (es un ajuste general)')
ok(wa.arrow_style_clean({'hover_op': 10, 'dash': 'dot', 'mode': 'never'}) == {'dash': 'dot'}, 'los tipos no guardan ajustes generales')
# migracion: quien siga con "Siempre visibles" pasa una vez mas al modo de los cables
g['mode'] = 'always'; mgr.set_arrow_style_general(g); mgr.global_state.pop('arrow_mode_v196', None)
mgr._arrow_mode_migrate(); ok(mgr.arrow_style_general()['mode'] == 'hover', 'migracion: "Siempre" guardado pasa al modo de los cables')
g = mgr.arrow_style_general(); g['mode'] = 'always'; mgr.set_arrow_style_general(g); mgr._arrow_mode_migrate()
ok(mgr.arrow_style_general()['mode'] == 'always', 'y si luego eliges "Siempre" se respeta')
# la capa de flechas la pinta y la quita de verdad
g['mode'] = 'hover'; g['hover_delay'] = 0; g['fade_in'] = 0; g['fade_out'] = 0; mgr.set_arrow_style_general(g)
lay = mgr.arrow_layer; HOV[0] = wid; lay.tick(); ok(any(i['id'] == aid for i in lay.items), 'la capa de flechas la pinta con el cursor encima')
HOV[0] = None; lay.tick(); ok(not any(i['id'] == aid for i in lay.items), 'y la quita al irse')
# ---- color de cada flecha desde su submenu
g = mgr.arrow_style_general(); g['mode'] = 'always'; mgr.set_arrow_style_general(g)
mgr.widgets[wid]._get_layer2_button_color = lambda: '#ffcc00'
mgr.widgets[wid2]._get_layer2_button_color = lambda: '#3366ff'
def acts(menu, out=None, path=''):
    out = [] if out is None else out
    for a_ in menu.actions():
        if a_.isSeparator(): continue
        t = a_.text().replace('&', '')
        out.append((path + t, a_))
        if a_.menu() is not None: acts(a_.menu(), out, path + t + '/')
    return out
def menu_for(w):
    global WM
    WM = mgr.build_widget_context_menu(w, full=False)
    return acts(WM)
P = menu_for(wid)
col_items = [(p, a_) for p, a_ in P if p.startswith('Aspecto de las flechas/→') and '/Color:' in p]
ok(len(col_items) == 4, 'cada flecha tiene en su submenu: Color de su tipo / del origen / del destino / degradado')
ok([a_ for p, a_ in col_items if p.endswith('el de su tipo')][0].isChecked(), 'por defecto: el de su tipo')
[a_ for p, a_ in col_items if p.endswith('el del widget de destino')][0].trigger(); settle(3)
it = [i for i in mgr.arrow_items() if i['id'] == aid][0]
ok(it['style']['color'] == wa._cable_color('#3366ff', 255).name(), 'Color: el del widget de destino (como los cables)')
P = menu_for(wid); ok([a_ for p, a_ in P if p.startswith('Aspecto de las flechas/→') and p.endswith('el del widget de destino')][0].isChecked(), 'y queda marcado')
[a_ for p, a_ in P if p.startswith('Aspecto de las flechas/→') and p.endswith('degradado del origen al destino')][0].trigger(); settle(3)
it = [i for i in mgr.arrow_items() if i['id'] == aid][0]
ok(it['style']['grad'] and it['style']['color'] == wa._cable_color('#ffcc00', 255).name() and it['style']['color2'] == wa._cable_color('#3366ff', 255).name(), 'degradado del color del origen al del destino')
mgr.arrow_set_color_from(wid, aid, None)
ok('color_from' not in mgr.arrow_get(wid, aid).get('style', {}), '«el de su tipo» quita el retoque de color')
# ---- el resplandor sigue el color de la flecha (tambien con degradado)
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QPointF
img = QImage(400, 120, QImage.Format_ARGB32_Premultiplied); img.fill(0)
p = QPainter(img); st = dict(D0); st.update({'grad': True, 'color': '#ff0000', 'color2': '#0000ff', 'glow': 100, 'glow_size': 12, 'curve': 0,
    'head': 'none', 'tail': 'none', 'op_near': 100, 'op_far': 100, 'w_near': 3, 'w_far': 3})
wa.paint_arrow(p, QPointF(20, 60), QPointF(380, 60), st); p.end()
def halo(x):   # pixel del resplandor (fuera del trazo, dentro del halo)
    c = QColor.fromRgba(img.pixel(x, 60 - 8)); return c
h0, h1 = halo(40), halo(360)
ok(h0.alpha() > 0 and h0.red() > h0.blue(), 'resplandor del principio: del primer color (rojo)')
ok(h1.alpha() > 0 and h1.blue() > h1.red(), 'resplandor del final: del segundo color (azul), sigue el degradado')
print('FIN OK')
