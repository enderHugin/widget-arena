# t221.py
# [PACK221] abrir los archivos del programa con doble clic: asociacion (Windows con un registro falso, Linux de verdad),
# el programa ya abierto recibe el archivo, un .wawidget aparece en el escritorio sin duplicar el modelo
import sys, json, os, copy, tempfile, shutil, time, types
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from PySide6.QtCore import Qt
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
osd = []
mgr._osd = lambda t, *a, **k: osd.append(t)

# ---- Windows (registro falso con la misma forma que winreg)
class FakeReg:
    HKEY_CURRENT_USER = 'HKCU'; REG_SZ = 1; KEY_ALL_ACCESS = 0xF003F; KEY_SET_VALUE = 2
    def __init__(self): self.keys = {}
    class _K:
        def __init__(s, reg, path): s.reg, s.path = reg, path
        def __enter__(s): return s
        def __exit__(s, *a): return False
    def _norm(self, root, path): return (root + '\\' + path).lower()
    def CreateKey(self, root, path):
        p = self._norm(root, path)
        parts = p.split('\\')
        for i in range(2, len(parts) + 1):
            self.keys.setdefault('\\'.join(parts[:i]), {})
        return self._K(self, p)
    def OpenKey(self, root, path, res=0, access=0):
        p = self._norm(root, path)
        if p not in self.keys:
            raise FileNotFoundError(p)
        return self._K(self, p)
    def SetValueEx(self, k, name, res, typ, val): self.keys[k.path][name] = val
    def QueryValueEx(self, k, name):
        if name not in self.keys[k.path]:
            raise FileNotFoundError(name)
        return (self.keys[k.path][name], 1)
    def DeleteValue(self, k, name):
        if name not in self.keys[k.path]:
            raise FileNotFoundError(name)
        del self.keys[k.path][name]
    def EnumKey(self, k, i):
        subs = sorted(x for x in self.keys if x.startswith(k.path + '\\') and '\\' not in x[len(k.path) + 1:])
        if i >= len(subs):
            raise OSError('no more')
        return subs[i][len(k.path) + 1:]
    def DeleteKey(self, root, path):
        p = self._norm(root, path)
        if any(x.startswith(p + '\\') for x in self.keys):
            raise OSError('has subkeys')
        self.keys.pop(p, None)
reg = FakeReg()
sys.modules['winreg'] = reg
real_plat = wa._autostart_platform
wa._autostart_platform = lambda: 'win'
ok(wa.assoc_state() == 'off', 'Windows: al principio, sin asociar')
ok(wa.assoc_set(True) and wa.assoc_state() == 'ok', 'asociar')
k = 'hkcu\\software\\classes\\widgetarena.wawidget\\shell\\open\\command'
cmd = reg.keys[k]['']
ok(reg.keys['hkcu\\software\\classes\\widgetarena.wawidget\\shell\\open'].get('FriendlyAppName') == 'Widget Arena', 'en "Abrir con" sale como Widget Arena')
ok(cmd.endswith(' "%1"') and wa.APP_FILE in cmd, 'la orden abre este archivo del programa con el archivo pulsado (%s)' % cmd)
ok(reg.keys['hkcu\\software\\classes\\.wawidget'][''] == 'WidgetArena.wawidget' and 'WidgetArena.wawidget' in reg.keys['hkcu\\software\\classes\\.wawidget\\openwithprogids'],
   '.wawidget apunta al programa y sale en "Abrir con"')
ok(all(reg.keys['hkcu\\software\\classes\\' + e][''] == 'WidgetArena' + e for e, _d in wa.WA_ASSOC_TYPES), 'tambien .waset, .wapaper, .waframe y .wapack')
reg.keys[k][''] = '"C:\\viejo\\pythonw.exe" "C:\\viejo\\widget_arena.py" "%1"'
ok(wa.assoc_state() == 'stale', 'si el programa se mueve, se nota')
if os.path.exists(wa._ASSOC_MARK): os.remove(wa._ASSOC_MARK)
ok(wa.assoc_startup_check() == 'ok' and reg.keys[k][''] == cmd, 'y al arrancar se pone al dia')
reg.keys['hkcu\\software\\classes\\.waset'][''] = 'OtroPrograma.waset'          # alguien cogio .waset
ok(wa.assoc_set(False) and wa.assoc_state() == 'off', 'quitar la asociacion')
ok(reg.keys['hkcu\\software\\classes\\.waset'][''] == 'OtroPrograma.waset', 'sin tocar la de otro programa')
ok(not any(x.startswith('hkcu\\software\\classes\\widgetarena.') for x in reg.keys), 'y sin dejar restos')
ok(wa.assoc_startup_check() == 'off', 'si el usuario la quito, al arrancar no se vuelve a poner')
del sys.modules['winreg']

# ---- Linux (de verdad, en una carpeta de pruebas)
wa._autostart_platform = lambda: 'linux'
xdg = tempfile.mkdtemp(prefix='xdg_')
os.environ['XDG_DATA_HOME'] = xdg
ok(wa.assoc_state() == 'off', 'Linux: sin asociar')
ok(wa.assoc_set(True) and wa.assoc_state() == 'ok', 'asociar')
desk = open(os.path.join(xdg, 'applications', 'widget-arena-abrir.desktop')).read()
xml = open(os.path.join(xdg, 'mime', 'packages', 'widget-arena.xml')).read()
ok('%f' in desk and 'application/x-widget-arena-wawidget;' in desk and wa.APP_FILE in desk, 'un .desktop que abre el archivo')
ok('<glob pattern="*.wawidget"/>' in xml and '<glob pattern="*.wapack"/>' in xml, 'y los tipos de archivo')
ok(wa.assoc_set(False) and wa.assoc_state() == 'off' and not os.path.exists(os.path.join(xdg, 'applications', 'widget-arena-abrir.desktop')), 'quitarla')
wa._autostart_platform = real_plat
shutil.rmtree(xdg, ignore_errors=True)

# ---- archivos al arrancar y al reiniciar
f = tempfile.NamedTemporaryFile(suffix='.wawidget', delete=False); f.close()
ok(wa.wa_open_args(['prog', '--previews', f.name, '/no/existe.wawidget']) == [os.path.abspath(f.name)], 'los archivos pasados al arrancar')
old_argv = sys.argv; sys.argv = ['prog', '--algo', f.name]
ok(wa._restart_args() == ['--algo'], 'al reiniciar no se vuelve a abrir el archivo')
sys.argv = old_argv

# ---- un .wawidget de verdad
src = tempfile.mkdtemp(prefix='w_')
w0 = mgr.add_new_widget(); settle(5)
td = mgr._sample_td(mgr.global_state[w0]['template_data'])
path = os.path.join(src, 'mi nota.wawidget')
wa.wa_export_template(path, td, 'widget', wa.WA_FILTER['widget'])
n0 = len(mgr.widgets)
r = mgr.open_from_shell(path); settle(5)
ok(r == 'template' and len(mgr.widgets) == n0 + 1, 'doble clic en un .wawidget: el widget aparece en el escritorio')
ok(os.path.exists(os.path.join(wa.TEMPLATES_DIR, 'mi nota.json')) and 'tambi\u00e9n queda en Mis widgets' in osd[-1], 'y queda en Mis widgets (%s)' % osd[-1])
mgr.open_from_shell(path); settle(5)
ok(len(mgr.widgets) == n0 + 2 and not os.path.exists(os.path.join(wa.TEMPLATES_DIR, 'mi nota 2.json')), 'otra vez: otro widget, pero sin duplicar el modelo')

# ---- el programa ya abierto recibe el archivo
ok(mgr._instance_listen(), 'el programa escucha a otros arranques')
got = []
orig = mgr.open_from_shell
mgr.open_from_shell = lambda p: got.append(p)
ok(wa.instance_send([path], 1500), 'un segundo arranque le pasa el archivo')
for _ in range(50):
    settle(2)
    if got:
        break
ok(got == [path], 'y lo abre el que ya estaba abierto (%s)' % got)
mgr.open_from_shell = orig
mgr2_srv_ok = wa.WidgetManager._instance_listen(mgr)
ok(mgr2_srv_ok is False, 'un segundo programa con los mismos datos no le quita la escucha')
# menu Ajustes
mgr.build_tray_menu(); settle(2)
def _walk(m, path=()):
    out = []
    for a in m.actions():
        t = a.text().replace('&', '')
        if a.menu() is not None:
            out += _walk(a.menu(), path + (t,))
        else:
            out.append((path + (t,), a))
    return out
ti = _walk(mgr.tray_icon.contextMenu())
ok(any(p[-2:] == ('Integraciones', 'Abrir los archivos de Widget Arena con doble clic') for p, a in ti), 'Ajustes > Integraciones > Abrir los archivos de Widget Arena con doble clic')
shutil.rmtree(src, ignore_errors=True); os.remove(f.name)
print('FIN OK')
