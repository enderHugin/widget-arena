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
mgr._frame_text_ok = lambda w: True
def fresh(move=None):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p['w'] = 300; p['h'] = 300
    W = mgr.create_base_note(p); settle()
    win = mgr.widgets[W]
    if move:
        win.move(*move); win._save_changes_to_manager(); settle()
    mgr.apply_frame_params(W, dict(wa.FRAME_DEFAULTS)); settle()
    return W, win
def centre(win):
    c = win.layer1_label.geometry().center(); return (win.x() + c.x(), win.y() + c.y())
def near(a, b, t=1): return abs(a[0] - b[0]) <= t and abs(a[1] - b[1]) <= t
for mv in (None, (400, 300)):
    W, win = fresh(mv)
    s = mgr._frame_start(W)
    c0 = centre(win); p0 = (win.x(), win.y())
    for k, dw in enumerate((40, -40, 80, 0, 40)):          # la primera vez era cuando fallaba
        q = dict(s); q['w'] = s['w'] + dw; q['h'] = s['h'] + dw
        mgr.preview_frame(W, q, True); settle()
        ok(near(centre(win), c0), 'vista en vivo %s #%d (tamano %+d): el centro del marco no se mueve (%s -> %s)' % (mv, k, dw, c0, centre(win)))
    ok(near(centre(win), c0), 'tras varias vistas sigue en su sitio')
    q = dict(s); q['w'] = s['w'] + 60; q['h'] = s['h'] + 60
    mgr.apply_frame(W, q, True); settle()
    ok(near(centre(win), c0), 'aceptar el cambio de tamano (%s) tampoco mueve el centro (%s -> %s)' % (mv, c0, centre(win)))
    g = win.geometry(); st = mgr.global_state[W]['template_data']['geometry']
    ok((st['x'], st['y']) == (g.x(), g.y()), 'la posicion guardada es la de la ventana')
    # cancelar: vuelve como estaba
    W2, win2 = fresh(mv); s2 = mgr._frame_start(W2); c2 = centre(win2); pos2 = (win2.x(), win2.y())
    q = dict(s2); q['w'] = s2['w'] + 40; q['h'] = s2['h'] + 40
    mgr.preview_frame(W2, q, True); settle()
    win2._paper_frame_cache = None; win2.load_template_data_frame(mgr.global_state[W2]['template_data']); settle()
    ok(near(centre(win2), c2) and (win2.x(), win2.y()) == pos2, 'cancelar devuelve el widget a su sitio y tamano originales')
print('FIN OK')
