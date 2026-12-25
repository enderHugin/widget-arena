# t254.py
# [PACK254] La version se ve en todos los sistemas: al arrancar (aviso en pantalla y registro), en Acerca de y en el icono.
import sys, os, re
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def settle(n=10):
    for _ in range(n):
        app.processEvents()
        QTest.qWait(10)


ok(wa.APP_PACK >= 254, 'APP_PACK %s' % wa.APP_PACK)
txt = wa.wa_version_txt()
ok(wa.APP_VERSION in txt and ('pack %d' % wa.APP_PACK) in txt, 'la version: %s' % txt)
repo = os.environ.get('WA_REPO')
if repo and os.path.exists(os.path.join(repo, 'VERSION')):
    v = open(os.path.join(repo, 'VERSION'), encoding='utf-8').read().strip()
    ok(v == wa.APP_VERSION, 'el archivo VERSION (la web, update.json) dice lo mismo que el programa (%s / %s)' % (v, wa.APP_VERSION))

mgr = wa.WidgetManager(app, None)
settle(20)
ti = getattr(mgr, 'tray_icon', None)
if ti is not None:
    ok(ti.toolTip().startswith(txt), 'al pasar por el icono: %r' % ti.toolTip().split('\n')[0])

mgr._osd(txt, 3500)
settle()
lbl = mgr._osd_lbl
ok(lbl.isVisible() and lbl.text() == txt, 'el aviso en pantalla la ensena')
if hasattr(Qt, 'WA_MacAlwaysShowToolWindow'):
    ok(lbl.testAttribute(Qt.WA_MacAlwaysShowToolWindow), 'en macOS se ve aunque el programa no este delante')

src = open(D + '/widget_arena.py', encoding='utf-8').read()
main = src[src.index("if __name__ == '__main__':"):]
ok(re.search(r"QTimer\.singleShot\(\d+, lambda: manager\._osd\(wa_version_txt\(\), \d+\)\)", main) is not None,
   'al arrancar (en todos los sistemas) sale ese aviso')
ok('log_info("Arranque"' in main and 'wa_version_txt()' in main, 'y queda en el registro del arranque')

dlg = wa.AboutDialog() if hasattr(wa, 'AboutDialog') else None
if dlg is None:
    cls = [c for c in vars(wa).values() if isinstance(c, type) and getattr(c, 'KOFI_URL', None)]
    dlg = cls[0]()
ok(getattr(dlg, 'l_version', None) is not None and dlg.l_version.text() == txt, 'y en Acerca de')
dlg.close()
print('FIN OK')
