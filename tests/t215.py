# t215.py
import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
from PySide6.QtGui import QTextDocument, QTextCursor, QKeyEvent, QColor, QFont
from PySide6.QtCore import QPoint, Qt, QEvent
from PySide6.QtWidgets import QMenu, QApplication, QDialog
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
for k, w_ in list(mgr.widgets.items()): w_.hide()
p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(dict(w=420, h=260, text='Tareas'))
W = mgr.create_base_note(p); settle(5)
w = mgr.widgets[W]; w.show(); w.move(200, 150); settle(5)
l1 = w.current_template_data['layer1']
color = l1.get('color', 'white')
print('     color de la capa:', color)

def doc_of():
    d = QTextDocument(); d.setDefaultFont(QFont(l1.get('font_family', 'Inter'), l1.get('font_size', 16)))
    d.setHtml(w.current_template_data['layer1']['content']); return d
def ctls():
    return [(h, wa.ctl_parse(h)) for s, e, h, b in wa.ctl_fragments(doc_of())]

# ---- 1. el menu del editor: "Insertar / editar control" con sus tipos
w._start_inline_edit_l1(); settle(30)
ed = w.layer1_editor
ok(ed.isVisible(), '(editando el texto)')
captured = []
from PySide6.QtCore import QTimer
def grab_menu(choose=None):
    def _g():
        m = QApplication.activePopupWidget()
        if m is None:
            QTimer.singleShot(20, _g); return
        captured.append([(a.text(), a.menu() is not None and [x.text() for x in a.menu().actions()], a.isSeparator()) for a in m.actions()])
        if choose is None:
            m.close()
        else:
            acts = [x for x in m.actions() if not x.isSeparator()]
            m.setActiveAction(acts[choose]); QTest.keyClick(m, Qt.Key_Return)
    QTimer.singleShot(30, _g)
ed.moveCursor(QTextCursor.End)
grab_menu()
ed._show_text_context_menu(ed.cursorRect().center())
menu = captured[0]
def texts(m): return [t.split('\t')[0].replace('&', '') for t, sm, sep in m if not sep]
sub = [sm for t, sm, sep in menu if sm and t.replace('&', '') == 'Insertar / editar control']
ok(sub, 'el menu tiene "Insertar / editar control"')
items = [t.split('\t')[0].replace('&', '') for t in sub[0] if t]
print('     ', items)
ok(items[:2] == ['Enlace...', 'Botón enlace...'] and 'Casilla de verificación' in items and 'Campo de texto...' in items and 'Contador...' in items
   and 'Selector de opciones...' in items and 'Botón copiar...' in items, 'con enlace, boton enlace, casilla, campo de texto, contador, selector y boton copiar')
ok(not any('enlace' in t.lower() and 'insertar' in t.lower() for t in texts(menu)), 'y ya no esta el "Insertar/Editar enlace" suelto')

# ---- 2. insertar cada control (los dialogos se aceptan solos)
_dexec = wa.ControlEditDialog.exec
def dexec(self):
    if self.kind == 'text': self.ph.setText('nombre')
    if self.kind == 'count': self.val.setValue(2); self.mn.setValue(0); self.mx.setValue(3)
    if self.kind == 'sel': self.opts.setPlainText('Pendiente\nEn curso\nHecho')
    if self.kind == 'copy': self.label.setText('Copiar clave'); self.txt.setPlainText('abc 123')
    return QDialog.Accepted
wa.ControlEditDialog.exec = dexec
ed.moveCursor(QTextCursor.End)
ed.textCursor().insertText('\n')
ed._ctl_insert('check'); ed.textCursor().insertText('comprar pan')
ed.textCursor().insertText('\n'); ed._ctl_insert('text')
ed.textCursor().insertText('\n'); ed._ctl_insert('count')
ed.textCursor().insertText('\n'); ed._ctl_insert('sel')
ed.textCursor().insertText('\n'); ed._ctl_insert('copy')
wa.ControlEditDialog.exec = _dexec
# Markdown: "[x] " al principio de una linea
ed.textCursor().insertText('\n[x]')
QTest.keyClick(ed, Qt.Key_Space); ed.textCursor().insertText('hecho')
ed._finishing = True; ed.editing_finished.emit(wa._html_keep_left(ed.toHtml())); ed._finishing = False
settle(10)
cs = ctls()
kinds = [k for h, (k, pp) in cs]
print('     controles:', kinds)
ok(kinds.count('check') == 2 and 'text' in kinds and kinds.count('count') == 3 and 'sel' in kinds and 'copy' in kinds,
   'quedan guardados en la nota: dos casillas (una escrita como "[x] "), un campo, un contador (con su - y +), un selector y un boton copiar')
mk = [pp for h, (k, pp) in cs if k == 'check' and pp.get('v') == '1']
ok(len(mk) == 1, '"[x] " al principio de una linea crea una casilla ya marcada')
d = doc_of()
fr = [(s, e, h) for s, e, h, b in wa.ctl_fragments(d) if 'check' in h][0]
c = QTextCursor(d); c.setPosition(fr[0] + 1); f = c.charFormat()
ok(f.foreground().color().name() == QColor(color).name() and not f.fontUnderline(), 'una casilla guardada tiene el color del texto de la nota y sin subrayado (%s)' % f.foreground().color().name())
ok(len({pp.get('id') for h, (k, pp) in cs if k != 'copy' and k != 'count'}) == 4, 'cada control con su id')

# ---- 3. en la nota (sin editar), un clic usa el control
hist0 = len(w._history)
chk = [h for h, (k, pp) in cs if k == 'check' and pp.get('v') == '0'][0]
w._last_link_layer = 1
w._execute_link(chk); settle(5)
cs2 = ctls()
c2 = [pp for h, (k, pp) in cs2 if k == 'check' and pp.get('id') == wa.ctl_parse(chk)[1]['id']][0]
ok(c2.get('v') == '1', 'un clic en la casilla la marca')
d = doc_of(); s, e, h, b = [x for x in wa.ctl_fragments(d) if 'check' in x[2] and wa.ctl_parse(x[2])[1].get('id') == c2['id']][0]
cc = QTextCursor(d); cc.setPosition(s); cc.setPosition(e, QTextCursor.KeepAnchor)
ok(cc.selectedText() == '☑', 'y se ve marcada (%r)' % cc.selectedText())
ok(len(w._history) > hist0, 'y se puede deshacer (entra en el historial)')
w._execute_link(wa.ctl_href('check', c2)); settle(5)
ok([pp for h, (k, pp) in ctls() if k == 'check' and pp.get('id') == c2['id']][0].get('v') == '0', 'otro clic la desmarca')
# contador
plus = [h for h, (k, pp) in ctls() if k == 'count' and pp.get('op') == '1'][0]
minus = [h for h, (k, pp) in ctls() if k == 'count' and pp.get('op') == '-1'][0]
def cval(): return [pp for h, (k, pp) in ctls() if k == 'count' and pp.get('op') == '0'][0]
w._execute_link(plus); settle(3)
ok(cval()['v'] == '3', 'el + del contador suma (2 -> 3)')
w._execute_link(plus); settle(3)
ok(cval()['v'] == '3', 'sin pasar del maximo (3)')
for _ in range(5): w._execute_link(minus); settle(2)
ok(cval()['v'] == '0', 'el - resta sin bajar del minimo (0)')
_ask = wa._CtlPopup.ask
wa._CtlPopup.ask = staticmethod(lambda parent, value, number=False, title='': ('2', True))
val_href = [h for h, (k, pp) in ctls() if k == 'count' and pp.get('op') == '0'][0]
w._execute_link(val_href); settle(3)
ok(cval()['v'] == '2', 'un clic en el numero deja escribirlo')
# campo de texto
tf = [h for h, (k, pp) in ctls() if k == 'text'][0]
d = doc_of(); s, e = wa.ctl_find(d, tf); cc = QTextCursor(d); cc.setPosition(s); cc.setPosition(e, QTextCursor.KeepAnchor)
ok(cc.selectedText() == 'nombre', 'un campo vacio muestra su texto de ayuda')
wa._CtlPopup.ask = staticmethod(lambda parent, value, number=False, title='': ('Ana', True))
w._execute_link(tf); settle(3)
tfp = [pp for h, (k, pp) in ctls() if k == 'text'][0]
d = doc_of(); s, e = wa.ctl_find(d, wa.ctl_href('text', tfp)); cc = QTextCursor(d); cc.setPosition(s); cc.setPosition(e, QTextCursor.KeepAnchor)
ok(tfp.get('v') == 'Ana' and cc.selectedText() == 'Ana', 'un clic en el campo deja escribir su valor')
wa._CtlPopup.ask = _ask
# selector
sl = [h for h, (k, pp) in ctls() if k == 'sel'][0]
grab_menu(choose=2)
w._execute_link(sl); settle(3)
slp = [pp for h, (k, pp) in ctls() if k == 'sel'][0]
ok(slp.get('i') == '2' and wa.ctl_display('sel', slp).startswith('Hecho'), 'un clic en el selector deja elegir otra opcion ("Hecho")')
# copiar
cp = [h for h, (k, pp) in ctls() if k == 'copy'][0]
QApplication.clipboard().setText('')
w._execute_link(cp); settle(2)
ok(QApplication.clipboard().text() == 'abc 123', 'el boton copiar copia su texto')
ok('btn=1' in cp and '_normal.png' in w.current_template_data['layer1']['content'], 'y es un boton como los botones enlace (imagen, se resalta al pasar)')

# ---- 4. clic derecho sobre un control en el editor: "Editar <tipo>"
w._start_inline_edit_l1(); settle(30)
ed = w.layer1_editor
d = ed.document()
s, e = wa.ctl_find(d, [h for h, (k, pp) in ctls() if k == 'sel'][0])
c = QTextCursor(d); c.setPosition(s + 1); ed.setTextCursor(c)
captured.clear(); grab_menu()
ed._show_text_context_menu(ed.cursorRect(c).center())
tt = texts(captured[0])
ok(any(t.startswith('Editar selector') for t in tt) and not any(sm and 'control' in t for t, sm, sep in captured[0]),
   'sobre un selector: "Editar selector..." (y no el submenu de insertar) %s' % [t for t in tt if 'selector' in t])
# editarlo: cambia las opciones
def dexec2(self):
    self.opts.setPlainText('Alta\nMedia\nBaja'); self._sel_refresh(1); self.cur.setCurrentIndex(1)
    return QDialog.Accepted
wa.ControlEditDialog.exec = dexec2
ed._ctl_edit([h for h, (k, pp) in ctls() if k == 'sel'][0], s + 1)
wa.ControlEditDialog.exec = _dexec
ed._finishing = True; ed.editing_finished.emit(wa._html_keep_left(ed.toHtml())); ed._finishing = False; settle(10)
slp = [pp for h, (k, pp) in ctls() if k == 'sel'][0]
ok(wa.ctl_sel_options(slp) == ['Alta', 'Media', 'Baja'] and slp['i'] == '1', 'y editarlo cambia sus opciones')
# en la nota: el menu dice "Editar este selector"
ok(wa.CTL_THIS['sel'] == 'este selector' and wa.CTL_THIS['check'] == 'esta casilla', '(en la nota: "Editar este selector...", "Editar esta casilla...")')

# ---- 5. quitar un control deja su texto
w._start_inline_edit_l1(); settle(30)
ed = w.layer1_editor
tfh = [h for h, (k, pp) in ctls() if k == 'text'][0]
ed._ctl_remove(tfh)
ok('Ana' in ed.toPlainText() and not any(wa.ctl_parse(h)[0] == 'text' for s, e, h, b in wa.ctl_fragments(ed.document())), 'quitar el campo deja su valor como texto')
# ---- 6. una casilla copiada y pegada recibe su propio id
d = ed.document()
s, e = wa.ctl_find(d, [h for h, (k, pp) in ctls() if k == 'check'][0])
c = QTextCursor(d); c.setPosition(s); c.setPosition(e, QTextCursor.KeepAnchor); ed.setTextCursor(c); ed.copy()
ed.moveCursor(QTextCursor.End); ed.textCursor().insertText('\n'); ed.paste()
ed._finishing = True; ed.editing_finished.emit(wa._html_keep_left(ed.toHtml())); ed._finishing = False; settle(10)
ids = [pp.get('id') for h, (k, pp) in ctls() if k == 'check']
ok(len(ids) == 3 and len(set(ids)) == 3, 'una casilla copiada y pegada tiene su propio id (%s)' % ids)
# ---- 7. Intro en una linea con casilla: la siguiente tambien
w._start_inline_edit_l1(); settle(30)
ed = w.layer1_editor
d = ed.document()
s, e = wa.ctl_find(d, [h for h, (k, pp) in ctls() if k == 'check'][0])
blk = d.findBlock(s)
c = QTextCursor(d); c.setPosition(blk.position() + blk.length() - 1); ed.setTextCursor(c)
n0 = len([1 for s_, e_, h, b in wa.ctl_fragments(d) if 'check' in h])
QTest.keyClick(ed, Qt.Key_Return)
n1 = len([1 for s_, e_, h, b in wa.ctl_fragments(d) if 'check' in h])
ok(n1 == n0 + 1 and ed.textCursor().block().text().startswith('☐ '), 'Intro al final de una linea con casilla empieza otra con casilla')
QTest.keyClick(ed, Qt.Key_Return)
n2 = len([1 for s_, e_, h, b in wa.ctl_fragments(d) if 'check' in h])
ok(n2 == n0, 'y otro Intro en la casilla vacia la quita (fin de la lista)')
ed._finishing = True; ed.editing_finished.emit(None); ed._finishing = False; settle(5)
# ---- 8. los enlaces de siempre siguen funcionando
opened = []
import webbrowser
_wo = webbrowser.open
webbrowser.open = lambda u, *a, **k: opened.append(u)
w._execute_link('https://example.com#mode=browser')
webbrowser.open = _wo
ok(opened == ['https://example.com'], 'un enlace normal sigue abriendo la web')
print('FIN OK')
