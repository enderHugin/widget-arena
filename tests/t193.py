import sys, json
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
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
wid2 = mgr.add_new_widget(); settle()
def acts(menu, out=None, path=''):
    out = [] if out is None else out
    for a in menu.actions():
        if a.isSeparator(): continue
        t = a.text().replace('&', '')
        out.append((path + t, a))
        if a.menu() is not None: acts(a.menu(), out, path + t + '/')
    return out
def top(menu): return [a.text().replace('&', '') for a in menu.actions() if not a.isSeparator()]
m0 = mgr.build_widget_context_menu(wid, full=False)
ok('Aspecto de las flechas' not in top(m0), 'sin flechas no aparece "Aspecto de las flechas"')
aid = mgr.add_arrow(wid, wid2); mgr.arrow_set(wid, aid, label='ayuda'); settle()
m = mgr.build_widget_context_menu(wid, full=False)
t = top(m); P = acts(m); paths = [p for p, a in P]
ok('Relaciones' in t, '"Relaciones" conserva su nombre')
ok('Aspecto de las flechas' in t and t.index('Aspecto de las flechas') == t.index('Corona') + 1, '"Aspecto de las flechas" va justo despues de Corona (zona de aspecto)')
ok(t.index('Aspecto de las flechas') < t.index('Relaciones'), 'antes de Relaciones, separado de ella')
rel = [p for p in paths if p.startswith('Relaciones/')]
ok(not any('pariencia' in p or 'specto' in p for p in rel), 'Relaciones ya no tiene nada de apariencia: %s' % [p for p in rel if 'pariencia' in p or 'specto' in p])
ok(any(p.startswith('Relaciones/Flechas/→') and p.endswith('Etiqueta...') for p in rel) and any(p.endswith('Invertir el sentido') for p in rel) and any(p.endswith('Borrar esta flecha') for p in rel), 'Relaciones > Flechas sigue con etiqueta, sentido y borrar')
look = [p for p in paths if p.startswith('Aspecto de las flechas/')]
ok(any('→' in p and '«ayuda»' in p for p in look), 'cada flecha del widget tiene su entrada de aspecto (con su etiqueta)')
ok('Aspecto de las flechas/Todas las flechas (aspecto general)...' in look, 'y el aspecto general de todas')
m2 = mgr.build_widget_context_menu(wid2, full=False)
ok(any(p.startswith('Aspecto de las flechas/←') for p, a in acts(m2)), 'el widget de destino tambien (con ←)')
# la entrada abre el dialogo de esa flecha
called = []
mgr.edit_arrow_style_of = lambda s, i, parent=None: called.append((s, i))
mgr.edit_arrow_style = lambda *a: called.append('general')
m = mgr.build_widget_context_menu(wid, full=False)
[a for p, a in acts(m) if p.startswith('Aspecto de las flechas/→') and p.endswith('Retocar solo esta flecha...')][0].trigger(); settle(5)
[a for p, a in acts(m) if p.endswith('Todas las flechas (aspecto general)...')][0].trigger(); settle(5)
ok(called == [(wid, aid), 'general'], 'abren la apariencia de esa flecha y la general')
# editor de atajos (full): una sola entrada general, sin flechas concretas
mf = mgr.build_widget_context_menu(wid, full=True)
rows = [r[0] for r in mgr.hotkeys.menu_rows(mf, 'widget') if r[3]]
ok(any(r.endswith('Aspecto de las flechas/Todas las flechas (aspecto general)...') for r in rows), 'en el editor de atajos: Aspecto de las flechas > Todas las flechas')
ok(not any('Relaciones/Flechas/Apariencia' in r for r in rows), 'y nada de apariencia bajo Relaciones')
# un atajo que ya tenias en la ruta antigua se traslada
hk = mgr.hotkeys
hk.cfg['menu_keys'] = {'widget/Relaciones/Flechas/Apariencia de todas las flechas...': 'T'}
hk.cfg['hotkeys']['wmenu:widget/Relaciones/Flechas/Apariencia de todas las flechas...'] = {'key': 'Ctrl+Alt+F', 'global': False}
hk._migrate_labels()
ok(hk.cfg['menu_keys'] == {'widget/Aspecto de las flechas/Todas las flechas (aspecto general)...': 'T'}, 'la tecla de menu asignada se traslada a la nueva ruta')
ok('wmenu:widget/Aspecto de las flechas/Todas las flechas (aspecto general)...' in hk.cfg['hotkeys'], 'y el atajo tambien')
print('FIN OK')
