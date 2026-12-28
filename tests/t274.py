# t274.py
# [PACK274] Tamano de un personaje: pequeno, mediano o grande, con los pies quietos, y se conserva al cambiar el arbol por uno nuevo.
import sys, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtWidgets import QMenu


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def espera(ms=400):
    QTest.qWait(ms)
    app.processEvents()


mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
w = mgr.regalo_poner('arbol', aviso=False); espera()
win = mgr.widgets[w]; g = lambda: win.geometry()
td = lambda: mgr.global_state[w]['template_data']
a, chica = g(), win._l2_sheet.width() * win._l2_sheet.height()
ok(abs(mgr.anim_talla(w) - 1) < .01, 'recien puesto, pequeno (%dx%d)' % (a.width(), a.height()))
win.move(300, 280); espera(100); a = g()
ok(mgr.anim_talla_poner(w, 2.0), 'grande'); espera(); b = g()
ok(td()['layer2']['geometry']['w'] == 482 and td()['layer2']['geometry']['h'] == 538, 'el doble')
scr = win.screen().availableGeometry()
ok(scr.contains(b), 'dentro de la pantalla (%s en %s)' % (b.getRect(), scr.getRect()))
grande = win._l2_sheet.width() * win._l2_sheet.height()
ok(grande > chica * 1.5, 'la hoja se lee con mas detalle (%.0f -> %.0f Mpx)' % (chica / 1e6, grande / 1e6))
win.grab().save(D + '/grande.png')
win.anim_apply({'att': 'todas', 'restart': True}); espera(900); win.grab().save(D + '/todas.png')
mgr.anim_set(w, att='quieto')
ok(mgr.anim_talla_poner(w, 1.0), 'otra vez pequeno'); espera(); c = g()
ok((c.width(), c.height()) == (a.width(), a.height()), 'mide lo de antes')
ok(abs(c.bottom() - b.bottom()) <= 1 and abs(c.center().x() - b.center().x()) <= 1, 'los pies no se mueven')
ok(mgr.anim_talla_poner(w, 1.5), 'mediano'); espera()
m = QMenu(); am = mgr._anim_menu(m, w, win._l2_anim, td()['layer2'])
tm = [x.menu() for x in am.actions() if x.menu() and x.menu().title() == 'Tama\u00f1o'][0]
ok([(x.text(), x.isChecked()) for x in tm.actions()] == [('Peque\u00f1o', False), ('Mediano', True), ('Grande', False)], 'el menu')
tm.actions()[0].trigger(); espera(); ok(abs(mgr.anim_talla(w) - 1) < .01, 'pequeno desde el menu')
m3 = QMenu(); am3 = mgr._anim_menu(m3, w, win._l2_anim, td()['layer2'])
ok(not any(x.menu() and x.menu().title() == 'Tama\u00f1o' for x in am3.actions()), 'en su tamano, no se ofrece')
mgr.anim_talla_poner(w, 1.5); espera()
rg = td().pop('regalo'); m2 = QMenu(); am2 = mgr._anim_menu(m2, w, win._l2_anim, td()['layer2']); td()['regalo'] = rg
ok(not any(x.menu() and x.menu().title() == 'Tama\u00f1o' for x in am2.actions()), 'los demas personajes no lo tienen')
td()['regalo']['version'] = 6; pos = (g().x(), g().y()); w2 = mgr.regalo_poner('arbol', aviso=False); espera(); g2 = mgr.widgets[w2].geometry()
ok(w2 != w and abs(mgr.anim_talla(w2) - 1.5) < .01 and (g2.x(), g2.y()) == pos, 'al llegar un arbol nuevo, el tamano y el sitio se quedan')
import resource; print('memoria MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
print('FIN OK'); sys.stdout.flush(); os._exit(0)
