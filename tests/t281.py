# t281.py
# [PACK281] El boton de una nota sale del color de la nota desde el primer momento (sin esperar a un Ctrl+rueda), y un .wawidget de
# nota (su papel no viaja: se dibuja de nuevo) conserva al abrirlo el tono, el giro y el tamano de su papel.
import sys, os, json, re, time, copy
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtGui import QImage, QColor


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def espera(s):
    t = time.monotonic()
    while time.monotonic() - t < s:
        app.processEvents()
        time.sleep(0.01)


for n in ('warning', 'information', 'critical'):
    setattr(wa.QMessageBox, n, staticmethod(lambda *a, **k: wa.QMessageBox.Yes))
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
espera(1)

# una nota base con tono 330 (amarilla -> melocoton), algo girada y con un boton en el texto
nb = json.load(open(os.path.join(os.environ.get('WA_REPO', os.path.dirname(D)), 'tools', 'web_widgets', 'nota-boton.json'), encoding='utf-8'))
nb['layer2']['image_effects'] = {'hue': 330}
nb['layer1']['rotation'] = nb['layer2']['rotation'] = 356


def matiz_boton(w):
    src = re.search(r'<img src="([^"]+)"', w.current_template_data['layer1']['content']).group(1)
    im = QImage(wa.QUrl(src).toLocalFile())
    return im.pixelColor(10, im.height() // 2).hsvHue() if not im.isNull() else -1


def matiz_papel(w):
    im = w.layer2_label.pixmap().toImage()
    return im.pixelColor(im.width() // 2, im.height() // 2).hsvHue()


def dif(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


# 1) nueva en el escritorio, sin cache del papel con ese tono: el boton, a juego en cuanto el papel esta listo
antes = set(mgr.widgets)
mgr.add_new_widget(state={'enabled': True, 'always_on_top': False, 'template_name': 'boton.json', 'custom_name': '', 'template_data': copy.deepcopy(nb)})
w = mgr.widgets[[k for k in mgr.widgets if k not in antes][0]]
espera(3)
hp, hb = matiz_papel(w), matiz_boton(w)
print('     papel %d, boton %d' % (hp, hb))
ok(dif(hp, 330 + 60) < 30, 'el papel tiene su tono (amarillo + 330: melocoton)')
ok(hb >= 0 and dif(hp, hb) < 25, 'el boton sale del color del papel, sin tocar nada')

# 2) un .wawidget de esa nota (el papel no viaja): al abrirlo conserva tono, giro y tamano del papel
f = os.path.join(D, 'nota-boton.wawidget')
wa.wa_export_template(f, copy.deepcopy(nb), 'widget')
antes = set(mgr.widgets)
mgr.load_anything(f, place=True)
espera(3)
w2 = mgr.widgets[[k for k in mgr.widgets if k not in antes][0]]
l2 = w2.current_template_data['layer2']
ok(l2.get('image_effects', {}).get('hue') == 330, 'al abrirlo, el papel conserva su tono')
ok(l2.get('rotation') == 356, 'y su giro')
print('     geometria', l2.get('geometry'), nb['layer2']['geometry'])
ok({k: l2['geometry'][k] for k in ('w', 'h')} == {k: nb['layer2']['geometry'][k] for k in ('w', 'h')}, 'y su tamano')
ok(os.path.isfile(wa._resolve_stored(l2['content'])) and os.path.basename(l2['content']).startswith('nota_base_'), 'el papel se ha dibujado de nuevo')
hp2, hb2 = matiz_papel(w2), matiz_boton(w2)
print('     papel %d, boton %d' % (hp2, hb2))
ok(dif(hp2, hp) < 15 and dif(hp2, hb2) < 25, 'se ve como la original, con el boton a juego')
print('FIN OK'); sys.stdout.flush(); os._exit(0)
