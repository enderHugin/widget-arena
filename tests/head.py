import sys, os
D = sys.argv[1]
sys.argv = [D + '/widget_arena.py']
sys.path.insert(0, D)
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ['QTWEBENGINE_DISABLE_SANDBOX'] = '1'
os.environ.setdefault('WA_OFFLINE', '1')
os.environ.setdefault('WA_NO_FONT_PROMPT', '1')
import widget_arena as wa
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
app = QApplication.instance() or QApplication([])
