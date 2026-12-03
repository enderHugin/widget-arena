import sys, os, copy, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
settle()
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)

# ---- (2) editar forma de papel -------------------------------------------------------------------------------------------------------
p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p['color'] = '#ffb6c1'
wid = mgr.create_base_note(p); settle()
st = mgr.global_state[wid]
l2_before = st['template_data']['layer2']['content']
st['template_data'].pop('base_note', None)                                  # nota antigua sin parametros guardados
mgr.global_state['base_note_settings'] = json.dumps(dict(p, color='#8a2be2'))   # ajustes globales: morado
seen = {}
def fake_exec(self):
    seen['color0'] = self.p['color']; seen['w0'] = self.p['w']
    settle(30)                                                               # deja disparar el temporizador de la vista previa
    seen['l2_open'] = mgr.global_state[CUR[0]]['template_data']['layer2']['content']
    seen['vivo_open'] = os.path.isdir(os.path.join(wa.STICKY_DIR, '_vivo')) and bool(os.listdir(os.path.join(wa.STICKY_DIR, '_vivo')))
    self.sp_r.setValue(self.sp_r.value() + 3) if hasattr(self, 'sp_r') else None
    self._set('color', '#00aa00')
    settle(30)
    seen['l2_changed'] = self.p['color'] == '#00aa00'
    seen['live_pushed'] = self._live_started
    return 0
wa.BaseNoteDialog.exec = fake_exec
CUR = [wid]; mgr.edit_base_note(wid); settle()
c = wa.QColor(seen['color0'])
ok(abs(c.red() - 0xff) < 12 and abs(c.green() - 0xb6) < 12 and abs(c.blue() - 0xc1) < 12, f"nota antigua: el editor arranca con el color de su imagen ({seen['color0']}), no con el morado global")
ok(abs(seen['w0'] - 250) <= 8, f"y con el tamano de su imagen ({seen['w0']})")
ok(not seen['vivo_open'], 'al abrir el editor no se pinta ninguna vista previa sobre la nota real')
ok(seen['l2_open'] == l2_before, 'la imagen de la nota no cambia al abrir el editor')
ok(seen['live_pushed'], 'al cambiar algo la vista previa en vivo sigue funcionando')

# nota con parametros: tampoco se toca al abrir
wid2 = mgr.create_base_note(dict(p, color='#33aaff')); settle()
l2b = mgr.global_state[wid2]['template_data']['layer2']['content']
seen.clear(); CUR[0] = wid2; mgr.edit_base_note(wid2); settle()

ok(seen['color0'] == '#33aaff' and seen['l2_open'] == l2b and not seen['vivo_open'], 'nota con parametros: color propio y sin vista previa al abrir')

# ---- (1) tinte de hover y edicion en linea -------------------------------------------------------------------------------------------
win = mgr.widgets[wid2]; win.show(); settle()
win._set_hierarchy_highlighted(True); settle()
ok(win.hierarchy_border.isVisible(), 'el tinte de hover se ve antes de editar')
win._start_inline_edit_l1(); settle(20)
ok(not win.hierarchy_border.isVisible() and win._hierarchy_tint_color is None, 'al entrar en edicion el tinte desaparece')
win._set_hierarchy_highlighted(True); win._schedule_tint_refresh(); settle()
ok(not win.hierarchy_border.isVisible(), 'durante la edicion no vuelve a activarse')
mgr.set_hierarchy_highlight(wid2, True); settle()
ok(not win.hierarchy_border.isVisible(), 'ni siquiera por el resaltado del gestor')
win._on_layer1_editing_finished('<p>hola</p>'); settle(20)
ok(not win._inline_editing, 'al terminar la edicion se levanta el bloqueo')
win._set_hierarchy_highlighted(True); settle()
ok(win.hierarchy_border.isVisible(), 'y el tinte vuelve a funcionar')
print('FIN OK')
