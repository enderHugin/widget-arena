# esc.py: pone el programa real en una escena y la fotografia
import sys, os, time, json, subprocess
D, esc, fondo, sal = sys.argv[1:5]
os.environ['QT_QPA_PLATFORM']='xcb'
exec(open('/tmp/wa_t_5o9A/head.py').read())
from PySide6.QtWidgets import QLabel
from PySide6.QtGui import QPixmap, QCursor
from PySide6.QtCore import Qt
fo=QLabel(); fo.setPixmap(QPixmap('/tmp/cap/'+fondo)); fo.setAttribute(Qt.WA_X11NetWmWindowTypeDesktop); fo.setWindowFlags(Qt.FramelessWindowHint); fo.setGeometry(0,0,1920,1080); fo.show()
mgr=wa.WidgetManager(app,None); mgr._osd=lambda *a,**k:None
def settle(s):
    t=time.monotonic()
    while time.monotonic()-t<s: app.processEvents(); QTest.qWait(10)
settle(2)
def pon(k,x,y):
    w=[v for q,v in mgr.widgets.items() if q.startswith('widget_'+str(k))][0]; w.move(x,y); return w
def idde(k): return [q for q in mgr.widgets if q.startswith('widget_'+str(k))][0]
def reloj(x,y):
    t=json.load(open(os.path.join(wa.TEMPLATES_DIR,'Reloj LED.json'))); t.setdefault('geometry',{}).update(x=x,y=y)
    a=set(mgr.widgets); mgr.add_new_widget(state={'enabled':True,'always_on_top':False,'template_name':'Reloj LED.json','custom_name':'','template_data':t}); settle(4)
    n=[q for q in mgr.widgets if q not in a][0]; mgr.widgets[n].move(x,y); return n
W=lambda: {(w.template_data.get('custom_name') if hasattr(w,'template_data') else '') or k:w for k,w in mgr.widgets.items()}
def nombres():
    return {str((mgr.config_data.get(k,{}) if hasattr(mgr,'config_data') else {}).get('custom_name',k)):w for k,w in mgr.widgets.items()}
exec(open('/tmp/cap/%s.py'%esc).read())
settle(1)
if globals().get('raiz'): mgr.show_cables_for(raiz); settle(2.5)
else: QCursor.setPos(1919,1079); settle(2)
print(len(mgr.widgets),[(k,w.geometry().getRect()) for k,w in mgr.widgets.items() if w.isVisible()])
subprocess.run(['import','-window','root',sal]); os._exit(0)
