# escena247_b.py
# El "otro ordenador" de t247.py: arranca, usa el codigo corto que dio la pagina y se queda un rato encendido.
import sys, os, time
D, codigo = sys.argv[1], sys.argv[2]
exec(open(D + '/head.py').read())
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
link = mgr.disp_link()
res = []
link.cita_hecha.connect(lambda ok_, t: res.append((ok_, t)))
link.usar_cita(codigo)
t0 = time.time()
while time.time() - t0 < 40 and not res:
    app.processEvents()
    QTest.qWait(50)
print('B_RESULTADO', res, link.enlazado(), flush=True)
t0 = time.time()
while time.time() - t0 < 15:
    app.processEvents()
    QTest.qWait(50)
os._exit(0)
