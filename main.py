import os, sys, traceback
from djsync import sysutil
LOG = sysutil.log_file()

def _log(*exc):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f:
        f.write("".join(traceback.format_exception(*exc)))

def run():
    sys.excepthook = lambda *e: (_log(*e), sys.__excepthook__(*e))
    from PySide6.QtWidgets import QApplication
    from djsync.ui import MainWindow, QSS
    app = QApplication(sys.argv)
    app.setStyleSheet(QSS)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    try:
        run()
    except Exception:
        _log(*sys.exc_info())
        raise
