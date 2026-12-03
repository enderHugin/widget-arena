import sys
D = sys.argv[1]
exec(open(D + '/head.py').read())
mgr = wa.WidgetManager(app, None)
for _ in range(20): app.processEvents(); QTest.qWait(10)
w = mgr.add_new_widget()
for _ in range(20): app.processEvents(); QTest.qWait(10)
print('smoke ok', wa.APP_PACK, w in mgr.widgets)
