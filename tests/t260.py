# t260.py
# [PACK260] Ver los otros sets de otro PC, solo aqui: dos equipos de verdad (A es este proceso y mira; B, otro proceso, tiene dos sets:
# «Trabajo» puesto y «Casa» guardado). Con el mapa de B delante, Ctrl+numero es «ver ese set de B» (no carga un set aqui); B no cambia
# de set; sus widgets se ven vivos y lo que se escribe se guarda en ese set, alli, sin ponerlo. El que tiene puesto vuelve a lo normal.
import sys, os
H = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(H, 't240.py'), encoding='utf-8').read().split("# ---- el equipo A: tres notas y una con imagen")[0]
_extra = r"""            elif c[0] == 'preparar_sets':
                mgr._set_current_profile('Trabajo')
                mgr._write_profile_file('Trabajo')
                st0 = copy.deepcopy(next(v_ for v_ in mgr.global_state.values() if isinstance(v_, dict) and 'template_data' in v_))
                st0['template_data']['layer1']['content'] = 'Nota de casa'
                st0['template_data']['geometry'] = {'x': 300, 'y': 200, 'width': 260, 'height': 180}
                st0.pop('parent_id', None)
                raw = {k_: v_ for k_, v_ in mgr.global_state.items() if not isinstance(v_, dict)}
                raw['nota_casa'] = st0
                mgr._write_set_raw('Casa', raw)
                r = {'ok': True, 'sets': mgr._all_set_names(), 'teclas': mgr._set_key_map()}
            elif c[0] == 'leer_set':
                raw = mgr._read_set_for_edit(c[1])
                r = {'textos': {k_: v_['template_data']['layer1']['content'] for k_, v_ in raw.items() if isinstance(v_, dict) and 'template_data' in v_},
                     'puesto': mgr.current_profile_name, 'widgets': sorted(mgr.widgets)}
            elif c[0] == 'salir':"""
assert _src.count("            elif c[0] == 'salir':") == 1
exec(_src.replace("            elif c[0] == 'salir':", _extra))
from PySide6.QtWidgets import QMenu

ok(wa.APP_PACK >= 260, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda t, *a, **k: None
link = mgr.disp_link()
CODIGO = wa.disp_codigo_nuevo()
link.unirse(CODIGO)
ok(esperar(link.conectado, 8), 'A en el grupo')
sy = mgr.disp_sync()
B = EquipoB()
sb = B.esperar(lambda s: s['conectado'] and len(s['widgets']) >= 2, 40)
ok(sb is not None, 'B se une al grupo')
YB = sb['yo']
r = B.cmd('preparar_sets')
ok(r.get('ok') and set(r['sets']) >= {'Casa', 'Trabajo'}, 'B tiene dos sets: %s, teclas %s' % (r.get('sets'), r.get('teclas')))
K_CASA, K_TRAB = r['teclas']['Casa'], r['teclas']['Trabajo']
ok(esperar(lambda: any(x.get('n') == 'Casa' and x.get('w') for x in ((link.equipos.get(YB) or {}).get('sets') or {}).get('sets', [])), 40),
   'A recibe los sets de B, con los widgets del que no tiene puesto')
ok(esperar(lambda: sy.replica_lista(YB, 'nota_casa'), 60), 'y la ficha de los widgets de ese set (para verlos vivos)')
ok(esperar(lambda: ((link.equipos.get(YB) or {}).get('mesa') or {}).get('widgets'), 20), 'A ve la mesa de B')

win = mgr.show_mapa()
win.resize(1300, 800)
esperar(lambda: False, 0.3)
win.ver_equipo(YB)
lz = win.lienzo
lz.set_lupa(True)
esperar(lambda: False, 0.5)
mesa_ids = sorted(i['id'] for i in lz.items)
_aw = wa.QApplication.activeWindow
wa.QApplication.activeWindow = staticmethod(lambda: win)
set_a = mgr.current_profile_name
ok(mgr.hotkey_load_slot(K_CASA, alpha=True) is True, 'con el mapa de B delante, Ctrl+%d es de la vista' % (K_CASA % 10))
wa.QApplication.activeWindow = _aw
ok(mgr.current_profile_name == set_a, 'y no carga ningun set aqui')
ok(win.set_visto == 'Casa' and [i['id'] for i in lz.items] == ['nota_casa'], 'se ve «Casa» de B (%s)' % [i['id'] for i in lz.items])
ok(B.cmd('leer_set Casa').get('puesto') == 'Trabajo', 'y B sigue con «Trabajo» puesto (alli no cambia nada)')
ok(esperar(lambda: 'nota_casa' in win._vivos and win._vivos['nota_casa'].get('img') is not None, 10), 'sus widgets, vivos')
w = win._vivos['nota_casa']['w']
ok(w._set_oculto and w._al_mover is None and w._al_ocultar is None, 'se usan, pero no se mueven ni se ocultan (eso, con el set puesto)')
td = json.loads(json.dumps(w.current_template_data))
td['layer1']['content'] = 'Escrito desde A'
w.load_template_data(td)
w._save_changes_to_manager()
r = None
t0 = time.monotonic()
while time.monotonic() - t0 < 40:
    r = B.cmd('leer_set Casa')
    if r.get('textos', {}).get('nota_casa') == 'Escrito desde A':
        break
    esperar(lambda: False, 0.5)
ok(r['textos'].get('nota_casa') == 'Escrito desde A', 'lo escrito se guarda en ese set, en B (%s)' % r.get('textos'))
ok(r['puesto'] == 'Trabajo' and 'nota_casa' not in r['widgets'], 'sin ponerlo: B sigue con su set')
m = QMenu()
ok(win._menu_sets(m) and len(m.actions()[0].menu().actions()) >= 2, 'en el menu del mapa, «Sets de ...»')
ok(win.ver_set_remoto(K_TRAB, True) and win.set_visto is None and sorted(i['id'] for i in lz.items) == mesa_ids,
   'Ctrl+%d (el que tiene puesto): la vista normal' % (K_TRAB % 10))
ok('no hay ning' in (win.ver_set_remoto(9, True) and win._msg or ''), 'una tecla sin set lo dice: %s' % win._msg)
win.close()
B.parar()
print('FIN OK')
