# t228.py
# [PACK228] Personajes de la tienda: uno por set (anadir, clonar, pegar). El manifiesto firmado lo dice ("unico").
import sys, os, tempfile, json, time, hashlib, zipfile, io
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtWidgets import QDialog
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
osd = []
mgr._osd = lambda t, *a, **k: osd.append(t)
tmp = tempfile.mkdtemp()
seed = os.urandom(32)
wa.TIENDA_CLAVES['prueba'] = wa.ed25519_publica(seed).hex()
w0 = mgr.add_new_widget(); settle(5)
plain_p = os.path.join(tmp, 'normal.wawidget')
wa.wa_export_template(plain_p, mgr._sample_td(mgr.global_state[w0]['template_data']), 'widget', wa.WA_FILTER['widget'])
mgr.remove_widget(w0); settle(3)
codes = [wa.tienda_codigo_nuevo() for _ in range(3)]

def manifiesto(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        return json.loads(z.read('tienda.json').decode('utf-8'))
for unico in (True, False):
    info = {'producto': 'p%d' % unico, 'nombre': 'Personaje' if unico else 'Nota', 'autor': 'Valivan', 'url': 'https://x', 'unico': unico}
    blob = wa.tienda_empaquetar(open(plain_p, 'rb').read(), info, codes, seed, 'prueba')
    ok(manifiesto(blob).get('unico') is unico, 'el manifiesto firmado dice si es unico (%s)' % unico)
    ok(wa.tienda_marca(manifiesto(blob)).get('unico') is unico, 'y la marca del widget lo lleva')
ok(wa.tienda_marca({'producto': 'viejo'}).get('unico') is False, 'un widget de la tienda de antes (sin "unico"): sin limite')

def estado(prod, unico, x=200):
    td = mgr._sample_td(mgr.load_template_by_name(mgr.default_template_name()))
    td['tienda'] = {'producto': prod, 'nombre': 'Tim' if unico else 'Nota de tienda', 'unico': unico}
    td.setdefault('geometry', {})['x'] = x
    return {'enabled': True, 'template_name': '', 'custom_name': '', 'template_data': td}
def cuantos(prod):
    return [k for k, v in mgr.global_state.items() if isinstance(v, dict) and (wa.tienda_de(v.get('template_data')) or {}).get('producto') == prod]

a = mgr.add_new_widget(state=estado('tim', True)); settle(5)
ok(a and len(cuantos('tim')) == 1, 'el primero entra')
b = mgr.add_new_widget(state=estado('tim', True, 400)); settle(5)
ok(b is None and len(cuantos('tim')) == 1 and any('solo puede haber uno' in t for t in osd), 'el segundo no: lo dice (%s)' % osd[-1:])
mgr.toggle_widget_enabled(a, force_state=False); settle(3)
osd.clear()
b = mgr.add_new_widget(state=estado('tim', True, 400)); settle(5)
ok(b is None and mgr.global_state[a].get('enabled', True) and len(cuantos('tim')) == 1, 'si estaba oculto, lo ensena en vez de poner otro')
c = mgr.clone_widget(a) if hasattr(mgr, 'clone_widget') else None
settle(5)
ok(len(cuantos('tim')) == 1, 'clonarlo tampoco pone otro')
n1 = mgr.add_new_widget(); settle(5)
ok(mgr._paste_widget_data(n1, True, data=json.loads(json.dumps(mgr.global_state[a]['template_data']))) is False and len(cuantos('tim')) == 1,
   'pegarlo encima de otra nota tampoco')
x1 = mgr.add_new_widget(state=estado('nota', False)); x2 = mgr.add_new_widget(state=estado('nota', False, 500)); settle(5)
ok(x1 and x2 and len(cuantos('nota')) == 2, 'un widget de la tienda que no es un personaje: los que quieras')
# en otro set, si
mgr.hotkey_load_slot(3, alpha=False) if False else None
name = 'Otro set'
open(mgr._profile_path(name), 'w').write(json.dumps({}))
mgr._load_profile(name); settle(10)
ok(mgr.current_profile_name == name and not cuantos('tim'), 'otro set: sin Tim')
d = mgr.add_new_widget(state=estado('tim', True)); settle(5)
ok(d and len(cuantos('tim')) == 1, 'en otro set puede tener el suyo')
print('FIN OK')
