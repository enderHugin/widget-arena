import sys, os, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
settle()
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
win = mgr.widgets[wid]; win.show(); settle()
win._start_inline_edit_l1(); settle(30)
ed = win.layer1_editor
ed.setPlainText('Hola mundo'); ed.selectAll(); ed.setFocus(); settle()
print('vis', ed.isVisible(), ed.hasFocus())
names = wa.wa_font_families()
for i in range(len(names)+2):
    ed.cycle_font(1)
    if i % 40 == 0: print(i, ed.currentCharFormat().fontFamily(), flush=True)
print('FIN')
