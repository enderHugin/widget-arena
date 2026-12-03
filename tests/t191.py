import sys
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
tm = mgr.tray_icon.contextMenu()
tp = [p for p, a in acts(tm)]
ok(any(p.startswith('Ajustes/Apariencia/Flechas (apariencia y visibilidad)') for p in tp), 'tray: Ajustes > Apariencia > Flechas (apariencia y visibilidad)')
ok(any(p.startswith('Ajustes/Flechas: gesto de arrastre') for p in tp) and not any(p.startswith('Ajustes/Apariencia/Flechas: gesto') for p in tp), 'tray: el gesto en Ajustes (junto a Iman y Tipo de hijo), no en Apariencia')
ok(not any(p.startswith('Ajustes/Flechas (apariencia') for p in tp), 'la apariencia no cuelga suelta de Ajustes')
# el menu del widget: por cada flecha su apariencia individual
ok(not any('Cada flecha' in p for p, a in acts(mgr.build_widget_context_menu(wid, full=False))), 'sin flechas no hay seccion por flecha')
aid = mgr.add_arrow(wid, wid2); settle()
mgr.arrow_set(wid, aid, label='ayuda')
wp = acts(mgr.build_widget_context_menu(wid, full=False))
paths = [p for p, a in wp]
ok(any(p.startswith('Aspecto de las flechas/→') for p in paths), '[PACK193] menu del widget de origen: Aspecto de las flechas > (flecha)')
ok(any(p.endswith('Etiqueta...') and 'Flechas/→' in p for p in paths) and any(p.endswith('Invertir el sentido') for p in paths) and any(p.endswith('Borrar esta flecha') for p in paths), 'tambien etiqueta, sentido y borrar')
ok(any('«ayuda»' in p for p in paths), 'la etiqueta se ve en el nombre de la flecha')
wp2 = [p for p, a in acts(mgr.build_widget_context_menu(wid2, full=False))]
ok(any(p.startswith('Aspecto de las flechas/←') for p in wp2), 'el widget de destino tambien la ve (con ←)')
# acciones reales
byp = {p: a for p, a in wp}
inv = [a for p, a in wp if p.endswith('Invertir el sentido')][0]; inv.trigger(); settle(30)
ok(any(s == wid2 and x['to'] == wid for s, x in mgr.arrows_all()), 'Invertir el sentido funciona desde el menu')
wp3 = acts(mgr.build_widget_context_menu(wid, full=False))
dele = [a for p, a in wp3 if p.endswith('Borrar esta flecha')][0]; dele.trigger(); settle(30)
ok(not mgr.arrows_all(), 'Borrar esta flecha funciona')
# la lista del editor de atajos (full) no se llena con flechas concretas
mgr.add_arrow(wid, wid2); settle()
ok(not any('Cada flecha' in p for p, a in acts(mgr.build_widget_context_menu(wid, full=True))), 'el editor de atajos no lista flechas concretas')
print('FIN OK')
