# escena246_x11.py
# Escenario de t246 en un X11 de verdad (lo lanza t246.py dentro de Xvfb con xfwm4): arrastrar notas de una familia que no tienen el
# foco, como un usuario (pulsar, mover, soltar), y contar cuantas veces "no la coge".
import sys, os, time, subprocess
D = sys.argv[1]
os.environ['QT_QPA_PLATFORM'] = 'xcb'
exec(open(D + '/head.py').read())
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None


def settle(seg):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        QTest.qWait(10)


settle(1.0)
for k_, w_ in list(mgr.widgets.items()):
    w_.hide()


def note(i, x, y, padre=None):
    p = dict(wa.BASE_NOTE_DEFAULTS)
    p['corners'] = list(p['corners'])
    p.update(dict(color=['#ffb3b3', '#b3c6ff', '#e0ffb3'][i % 3], w=200, h=160))
    wid = mgr.create_base_note(p)
    settle(0.1)
    mgr.widgets[wid].move(x, y)
    if padre:
        mgr.set_parent_link(child_id=wid, parent_id=padre)
    return wid


R = note(0, 900, 100)
A = note(1, 900, 400, R)
B = note(2, 500, 400, A)
C = note(0, 200, 400, B)
S = note(1, 200, 80)                 # una suelta, sin familia
settle(2.5)
ws = {'R': R, 'A': A, 'B': B, 'C': C, 'S': S}
fallos = []


def punto(w):
    hr = w._hit_win
    c = hr.boundingRect().center() if hr is not None and not hr.isEmpty() else w.rect().center()
    g = w.mapToGlobal(c)
    return g.x(), g.y()


def xdo(*a):
    subprocess.run(['xdotool'] + [str(x) for x in a])


orden = ['B', 'S', 'R', 'C', 'A', 'B', 'S', 'C', 'R', 'A']
for n in orden:
    w = mgr.widgets[ws[n]]
    x0, y0 = w.x(), w.y()
    px, py = punto(w)
    xdo('mousemove', px, py)
    settle(0.4)
    xdo('mousedown', 1)
    settle(0.12)
    for i in range(1, 13):
        xdo('mousemove', px + i * 5, py + i * 3)
        settle(0.03)
    xdo('mouseup', 1)
    settle(0.6)
    dx, dy = w.x() - x0, w.y() - y0
    bien = abs(dx - 60) <= 6 and abs(dy - 36) <= 6
    print('ARRASTRE', n, 'se movio', dx, dy, 'OK' if bien else 'NO LA COGIO', flush=True)
    if not bien:
        fallos.append(n)
print('FALLOS', len(fallos), len(orden), flush=True)
os._exit(0)
