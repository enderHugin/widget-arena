# e2.py
mgr._load_profile('Ejemplo - semana'); settle(4)
for q in list(mgr.widgets):
    if not q.startswith(('widget_9107','widget_9106','widget_9103')): mgr.widgets[q].hide()
pon(9103,420,230); pon(9106,790,150); pon(9107,540,560)
a=mgr.regalo_poner('arbol',aviso=False); settle(3); mgr.widgets[a].move(1230,480)
