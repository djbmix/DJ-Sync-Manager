"""Interfaz neon (PySide6)"""
import os, subprocess, sys, tempfile, traceback, webbrowser
from PySide6.QtCore import Qt, QThread, Signal, QEvent, QSize, QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QIcon, QLinearGradient, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QWidget, QMainWindow, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFileDialog, QTreeWidget, QTreeWidgetItem, QPlainTextEdit, QFrame, QMessageBox,
    QStackedWidget, QGraphicsDropShadowEffect, QSizePolicy, QScrollArea, QApplication, QAbstractButton,
    QAbstractItemView, QScrollBar, QDialog, QListWidget, QListWidgetItem, QProgressBar, QCheckBox, QComboBox, QHeaderView)
import html
from . import APP_NAME, __version__, backup, ops, scanner, settings, state, sysutil, updater
from .backup import app_running
from .adapters import ADAPTERS
from .adapters.rekordbox import user_xml as rb_user_xml, OUT as RB_OUT, current_xml as rb_current_xml, is_configured as rb_is_configured
from .i18n import T

CYAN, BLUE, VIOLET = "#19d3ff", "#3b7bff", "#9b6bff"
GREEN, RED = "#2bf0a0", "#ff4d7d"

def asset(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, "assets", name)

QSS = """
* { font-family: 'Helvetica Neue', Arial; color: #eaf2ff; font-size: 14px; }
QMainWindow, #root { background: qradialgradient(cx:0.12, cy:0, radius:1.3, fx:0.12, fy:0, stop:0 #143a8f, stop:0.4 #09204f, stop:1 #040a1e); }
#sub { font-size: 14px; font-style: italic; color: #cfe6ff; }
#tag { font-size: 14px; font-style: italic; color: #7fe0ff; }
#pill { border: 1px solid #19d3ff; border-radius: 10px; padding: 2px 10px; color: #7fe0ff; font-size: 12px; font-weight: 700; background: rgba(25,211,255,0.10); }

#tabs { border-bottom: 1px solid #1d3f8c; }
QPushButton#tab { background: transparent; border: none; border-bottom: 3px solid transparent; padding: 8px 22px; font-size: 14px; font-weight: 600; color: #8fb0e0; }
QPushButton#tab:hover { color: #ffffff; }
QPushButton#tab:checked { color: #ffffff; border-bottom: 3px solid #19d3ff; }

#card { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 rgba(22,48,110,0.88), stop:1 rgba(8,18,48,0.92)); border: 1px solid #2b5cc4; border-radius: 16px; }
#step { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #19d3ff, stop:1 #9b6bff); color: white;
    border-radius: 13px; font-weight: 800; min-width: 26px; max-width: 26px; min-height: 26px; max-height: 26px; qproperty-alignment: AlignCenter; }
#h { font-size: 16px; font-weight: 700; }
#stats { background: rgba(4,10,30,0.6); border: 1px solid #1f4496; border-radius: 12px; }
#page { font-size: 15px; }
#body { background: transparent; }
#note { color: #8fb8f0; font-style: italic; font-size: 12px; }

QLineEdit { background: #050b20; border: 1px solid #2a58b8; border-radius: 10px; padding: 8px 12px; font-size: 14px; }
QLineEdit:focus { border: 1px solid #19d3ff; }

QPushButton#ghost { background: #0f2250; border: 1px solid #2f63c8; border-radius: 10px; padding: 8px 20px; min-height: 18px; font-weight: 600; }
QPushButton#ghost:hover { border-color: #19d3ff; background: #153070; }
QPushButton#ghost:disabled { color: #5d77a6; border-color: #1f3a74; background: #0a1838; }

QPushButton#prog { background: #0a1736; border: 2px solid #234c9e; border-radius: 14px; font-size: 16px; font-weight: 700; padding: 8px 12px; min-height: 34px; color: #9db6e0; }
QPushButton#prog:hover { border-color: #4d8dff; color: #ffffff; }
QPushButton#prog:checked { border: 2px solid #19d3ff; color: #ffffff; background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #0f4bb8, stop:1 #4a2fb8); }

QPushButton#create { background: transparent; border: 2px solid #9b6bff; border-radius: 12px; padding: 8px; min-height: 22px; font-size: 15px; font-weight: 700; color: #ece3ff; }
QPushButton#create:hover { background: rgba(155,107,255,0.28); border-color: #b794ff; }
QPushButton#create:disabled { border-color: #2f3463; color: #5b6390; }

QPushButton#go { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #19d3ff, stop:1 #7a5cff); border: none; border-radius: 14px; padding: 8px; min-height: 30px; font-size: 19px; font-weight: 800; color: white; }
QPushButton#go:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #55e0ff, stop:1 #9378ff); }
QPushButton#go:pressed { background: #3a55e0; }
QPushButton#go:disabled { background: #14284d; color: #6b83a8; }

QTreeWidget, QPlainTextEdit { background: #050b20; border: 1px solid #244a96; border-radius: 10px; padding: 4px; }
QTreeWidget::item { padding: 5px 2px; }
QTreeWidget::item:selected { background: rgba(25,211,255,0.20); }
QPlainTextEdit { font-family: Menlo, Consolas, monospace; font-size: 12px; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #2c58aa; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollArea { background: transparent; border: none; }
QProgressBar { background: #0a1630; border: none; border-radius: 4px; }
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #19d3ff, stop:1 #9b6bff); border-radius: 4px; }
QCheckBox { spacing: 10px; font-size: 14px; }
QCheckBox::indicator { width: 18px; height: 18px; border: 2px solid #2f63c8; border-radius: 5px; background: #050b20; }
QCheckBox::indicator:checked { background: #19d3ff; border-color: #19d3ff; }
QComboBox { background: #0f2250; border: 1px solid #2f63c8; border-radius: 8px; padding: 6px 12px; min-width: 110px; }
QComboBox QAbstractItemView { background: #0a1630; selection-background-color: #1b4fd1; border: 1px solid #2f63c8; }
QListWidget { background: #050b20; border: 1px solid #244a96; border-radius: 10px; padding: 4px; }
QListWidget::item { padding: 8px 6px; }
QListWidget::item:selected { background: rgba(25,211,255,0.24); }
QDialog, QMessageBox { background: #07122e; }
"""

class GradientTitle(QWidget):
    """Titulo con degradado cian -> azul -> violeta."""
    def __init__(self, text):
        super().__init__()
        self.text = text
        self.f = QFont("Helvetica Neue")
        self.f.setPixelSize(40); self.f.setWeight(QFont.Weight.Black); self.f.setItalic(True)
        self.f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
        fm = QFontMetrics(self.f)
        self.setFixedSize(fm.horizontalAdvance(text) + 16, fm.height() + 6)
        glow = QGraphicsDropShadowEffect(self); glow.setBlurRadius(32); glow.setOffset(0, 0); glow.setColor(QColor(25, 211, 255, 110))
        self.setGraphicsEffect(glow)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath(); path.addText(4, QFontMetrics(self.f).ascent() + 3, self.f, self.text)
        g = QLinearGradient(0, 0, self.width(), 0)
        g.setColorAt(0, QColor(CYAN)); g.setColorAt(0.55, QColor("#4f8bff")); g.setColorAt(1, QColor(VIOLET))
        p.fillPath(path, QBrush(g))

class Worker(QThread):
    done = Signal(object); fail = Signal(str); msg = Signal(str); prog = Signal(int, int, str)
    def __init__(self, fn): super().__init__(); self.fn = fn
    def run(self):
        try: self.done.emit(self.fn(self.msg.emit, self.prog.emit))
        except Exception as e: self.fail.emit(str(e))

def stat_row(color, sym):
    badge = QLabel(sym); badge.setAlignment(Qt.AlignCenter)
    badge.setStyleSheet(f"background:{color};color:#04112b;border-radius:14px;font-size:18px;font-weight:900;"
                        "min-width:28px;max-width:28px;min-height:28px;max-height:28px;")
    n = QLabel("0"); n.setStyleSheet(f"font-size:26px;font-weight:800;color:{color};min-width:44px;")
    t = QLabel(); t.setStyleSheet("font-size:14px;color:#cfe0ff;")
    l = QHBoxLayout(); l.setSpacing(12); l.addWidget(badge); l.addWidget(n); l.addWidget(t); l.addStretch()
    return l, n, t

def _log_exc():
    try:
        os.makedirs(os.path.dirname(sysutil.log_file()), exist_ok=True)
        with open(sysutil.log_file(), "a") as f: traceback.print_exc(file=f)
    except OSError:
        pass

_ICONS = {}

def icon(kind):
    """Iconos de la vista previa: carpeta de backup (violeta), carpeta (cian) y playlist (verde)."""
    if kind in _ICONS: return _ICONS[kind]
    pm = QPixmap(44, 44); pm.setDevicePixelRatio(2.0); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.NoPen)
    if kind == "playlist":
        p.setBrush(QColor(GREEN))
        for y, w in ((5, 13), (10, 13), (15, 8)): p.drawRoundedRect(3, y, w, 2, 1, 1)
        p.drawEllipse(14, 12, 6, 6)
    else:
        c1, c2 = (QColor(VIOLET), QColor("#c4adff")) if kind == "root" else (QColor(CYAN), QColor("#8fe3ff"))
        p.setBrush(c2); p.drawRoundedRect(2, 4, 9, 6, 2, 2)
        g = QLinearGradient(0, 6, 0, 19); g.setColorAt(0, c2); g.setColorAt(1, c1)
        p.setBrush(QBrush(g)); p.drawRoundedRect(2, 7, 18, 12, 3, 3)
    p.end(); _ICONS[kind] = QIcon(pm)
    return _ICONS[kind]

def program_label(key):
    return ADAPTERS[key].label if key in ADAPTERS else str(key)

class RestoreDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win; self.setWindowTitle(T("Restaurar backup")); self.resize(640, 420)
        v = QVBoxLayout(self); v.setContentsMargins(20, 18, 20, 18); v.setSpacing(12)
        h = QLabel(T("Elige un punto para volver atrás. Antes de restaurar se guarda tu estado actual."))
        h.setWordWrap(True); v.addWidget(h)
        self.lst = QListWidget(); v.addWidget(self.lst, 1)
        items = backup.list_backups()
        for b in items:
            extra = "   ·   " + T("(antes de restaurar)") if "prerestore" in b["run"] else ""
            it = QListWidgetItem(f"{b.get('created', '').replace('T', ' ')}   ·   {program_label(b.get('program'))}{extra}")
            it.setData(Qt.UserRole, b["run"]); self.lst.addItem(it)
        if not items:
            self.lst.addItem(T("Aún no hay backups. Se crean solos al crear o actualizar."))
        else:
            self.lst.setCurrentRow(0)
        row = QHBoxLayout(); row.setSpacing(10)
        b1 = QPushButton(T("Restaurar seleccionado")); b1.setObjectName("create"); b1.clicked.connect(self.go)
        b2 = QPushButton(T("Abrir carpeta de backups")); b2.setObjectName("ghost"); b2.clicked.connect(lambda: backup.open_folder(backup.backups_dir()))
        b3 = QPushButton(T("Cerrar")); b3.setObjectName("ghost"); b3.clicked.connect(self.reject)
        row.addWidget(b1); row.addWidget(b2); row.addStretch(); row.addWidget(b3); v.addLayout(row)

    def go(self):
        it = self.lst.currentItem(); run = it.data(Qt.UserRole) if it else None
        if not run: return
        if QMessageBox.question(self, APP_NAME, T("¿Restaurar este backup? Se reemplazarán tus crates/playlists actuales.")) != QMessageBox.Yes: return
        self.accept(); self.win.run_restore(run)

class RekordboxGuide(QDialog):
    """Ultimo paso para Rekordbox, con la ruta REAL de este usuario."""
    def __init__(self, win):
        super().__init__(win); self.setWindowTitle(T("Rekordbox: último paso")); self.setMinimumWidth(660)
        path = rb_current_xml(); first = not rb_is_configured(path)
        v = QVBoxLayout(self); v.setContentsMargins(24, 20, 24, 20); v.setSpacing(12)
        t = QLabel(T("<b>Tus playlists están listas.</b> Rekordbox no las muestra solo: falta un último paso en Rekordbox.")); t.setWordWrap(True); v.addWidget(t)
        items = []
        if first: items.append(T("En Rekordbox abre <b>Preferencias → Avanzado → Base de datos → rekordbox xml</b> y, en <b>Imported Library</b>, elige el archivo de abajo (solo la primera vez)."))
        items += [T("Cierra Rekordbox por completo y ábrelo otra vez: lee el XML al iniciar."),
                  T("En el panel izquierdo abre <b>rekordbox xml</b> (si no lo ves, actívalo en <b>Preferencias → Vista → Diseño</b>)."),
                  T("Clic derecho sobre la carpeta <b>DJ Sync Manager</b> → <b>Importar playlist</b>. Tus playlists actuales no se tocan.")]
        s = QLabel("<br><br>".join(f"{i}. {x}" for i, x in enumerate(items, 1))); s.setWordWrap(True); v.addWidget(s)
        v.addWidget(QLabel(T("Archivo XML:")))
        p = QLabel(path); p.setWordWrap(True); p.setTextInteractionFlags(Qt.TextSelectableByMouse)
        p.setStyleSheet("font-family: Menlo, monospace; font-size: 12px; background:#060d22; border:1px solid #1b3a78; border-radius:8px; padding:8px;")
        v.addWidget(p)
        row = QHBoxLayout(); row.setSpacing(10)
        cp = QPushButton(T("Copiar ruta")); cp.setObjectName("create")
        def copy():
            QApplication.clipboard().setText(path); cp.setText(T("¡Copiado!"))
        cp.clicked.connect(copy)
        fd = QPushButton(T("Mostrar en Finder")); fd.setObjectName("ghost")
        fd.clicked.connect(lambda: sysutil.reveal(path))
        cl = QPushButton(T("Cerrar")); cl.setObjectName("ghost"); cl.clicked.connect(self.accept)
        row.addWidget(cp); row.addWidget(fd); row.addStretch(); row.addWidget(cl); v.addLayout(row)

class SummaryDialog(QDialog):
    """Resumen al terminar: listas y canciones por programa, errores y, si hace falta, el paso de Rekordbox."""
    def __init__(self, win, rows, errors, rekordbox):
        super().__init__(win); self.win = win
        self.setWindowTitle(T("Resumen")); self.setMinimumWidth(640)
        v = QVBoxLayout(self); v.setContentsMargins(24, 20, 24, 20); v.setSpacing(14)
        t = QLabel(T("¡Listo!") if rows else T("Algo no salió bien")); t.setStyleSheet("font-size:22px;font-weight:800;")
        v.addWidget(t)
        if rows:
            th = "".join(f"<th align='{a}'>{html.escape(T(h))}</th>" for h, a in (("Programa", "left"), ("Listas", "center"), ("Canciones", "center"), ("Detalle", "left")))
            tr = "".join(f"<tr><td><b>{html.escape(r['label'])}</b></td><td align='center'>{r['lists']}</td>"
                         f"<td align='center'>{r['songs']}</td><td>{html.escape(r['detail'])}</td></tr>" for r in rows)
            tb = QLabel(f"<table cellpadding='9' cellspacing='0'><tr>{th}</tr>{tr}</table>"); tb.setObjectName("page"); v.addWidget(tb)
        for e in errors:
            er = QLabel(f"✖  {html.escape(e)}"); er.setWordWrap(True); er.setStyleSheet(f"color:{RED};"); v.addWidget(er)
        row = QHBoxLayout(); row.setSpacing(10)
        if rekordbox:
            note = QLabel(T("Rekordbox necesita un último paso para mostrar tus playlists.")); note.setWordWrap(True)
            note.setStyleSheet("border:1px solid #ffb02e;border-radius:8px;padding:10px;color:#ffd58a;"); v.addWidget(note)
            b = QPushButton(T("Ver pasos de Rekordbox")); b.setObjectName("create"); b.clicked.connect(lambda: win.show_rb_guide(True)); row.addWidget(b)
        row.addStretch(); c = QPushButton(T("Cerrar")); c.setObjectName("ghost"); c.clicked.connect(self.accept); row.addWidget(c)
        v.addLayout(row)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME); self.setWindowIcon(QIcon(asset("icon.png")))
        av = self.screen().availableGeometry()
        self.resize(min(1100, av.width() - 40), min(800, av.height() - 40)); self.setMinimumSize(860, 520)
        self.busy, self.can_new, self.can_upd, self.sigs, self.worker, self.wworker = False, False, False, {}, None, None
        self.up_info, self.up_worker = None, None
        root = QWidget(); root.setObjectName("root"); self.setCentralWidget(root)
        outer = QVBoxLayout(root); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)

        head = QHBoxLayout(); head.setContentsMargins(28, 12, 28, 4); head.setSpacing(16)
        logo = QLabel(); pm = QPixmap(asset("icon.png"))
        if not pm.isNull():
            pm = pm.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation); pm.setDevicePixelRatio(2.0); logo.setPixmap(pm)
            lg = QGraphicsDropShadowEffect(logo); lg.setBlurRadius(26); lg.setOffset(0, 0); lg.setColor(QColor(25, 211, 255, 130)); logo.setGraphicsEffect(lg)
        logo.setFixedSize(60, 60); head.addWidget(logo)
        tl = QVBoxLayout(); tl.setSpacing(2)
        trow = QHBoxLayout(); trow.setSpacing(12); trow.addWidget(GradientTitle("DJ SYNC MANAGER"))
        ver = QLabel(f"v{__version__}"); ver.setObjectName("pill"); trow.addWidget(ver, 0, Qt.AlignVCenter); trow.addStretch(); tl.addLayout(trow)
        s = QLabel(T("Actualiza y sincroniza tu biblioteca musical en un solo paso")); s.setObjectName("sub")
        tl.addWidget(s); head.addLayout(tl); head.addStretch()
        tg = QLabel(T("Tu música siempre\nal día en tu DJ software")); tg.setObjectName("tag"); tg.setAlignment(Qt.AlignRight)
        head.addWidget(tg); outer.addLayout(head)

        bar = QWidget(); bar.setObjectName("tabs"); bl = QHBoxLayout(bar); bl.setContentsMargins(28, 0, 28, 0); bl.setSpacing(4)
        self.pages = QStackedWidget(); self.nav = []
        for i, name in enumerate(["Inicio", "Actualizaciones", "Configuración", "Acerca de", "Ayuda"]):
            b = QPushButton(T(name)); b.setObjectName("tab"); b.setCheckable(True); b.setChecked(i == 0)
            b.setCursor(Qt.PointingHandCursor); b.clicked.connect(lambda _=0, i=i: self.go(i))
            bl.addWidget(b); self.nav.append(b)
        bl.addStretch(); outer.addWidget(bar); outer.addWidget(self.pages, 1)

        self.pages.addWidget(self.scroll(self.home()))
        self.pages.addWidget(self.scroll(self.updates_page()))
        self.pages.addWidget(self.scroll(self.settings_page()))
        self.pages.addWidget(self.info_page(f"<b>{APP_NAME}</b> &nbsp;v{__version__}<br><br>" +
            T("Sincroniza tu carpeta de música con Serato, Rekordbox y Traktor.<br>Rápido · Seguro · Compatible.")))
        self.pages.addWidget(self.info_page(T("<b>Cómo usarlo</b><br><br>1. Elige la carpeta del backup.<br>2. Elige el programa(s).<br>"
            "3. <b>Crear playlists</b> la primera vez; <b>Actualizar</b> cuando agregues o quites música.<br>"
            "4. <b>Restaurar</b> te deja volver atrás si algo no te gusta.<br>"
            "5. <b>Discos externos:</b> Serato y Traktor funcionan con música en discos externos.<br>6. <b>Rekordbox:</b> al terminar te mostramos el último paso (importar la carpeta «DJ Sync Manager» desde Rekordbox).<br><br>"
            "Cierra Serato y Traktor antes de continuar."), (T("Ver pasos de Rekordbox"), lambda: self.show_rb_guide(True))))
        QApplication.instance().installEventFilter(self)     # arrastrar la ventana desde el fondo
        self.timer = QTimer(self); self.timer.timeout.connect(self.watch_tick); self.apply_watch()
        if settings.get("auto_update_check"): QTimer.singleShot(2500, self.check_updates)

    # ---------- ventana ----------
    def eventFilter(self, obj, ev):
        if (ev.type() == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton
                and isinstance(obj, QWidget) and obj.window() is self):
            w = obj
            while w is not None and w is not self:
                if isinstance(w, (QAbstractButton, QLineEdit, QAbstractItemView, QPlainTextEdit, QScrollBar, QComboBox)):
                    return False
                w = w.parentWidget()
            h = self.windowHandle()
            if h is not None and h.startSystemMove():
                return True
        return False

    def go(self, i):
        for j, b in enumerate(self.nav): b.setChecked(j == i)
        self.pages.setCurrentIndex(i)

    def scroll(self, body):
        sa = QScrollArea(); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); sa.viewport().setAutoFillBackground(False)
        body.setObjectName("body"); sa.setWidget(body); return sa

    def info_page(self, html, button=None):
        wrap = QWidget(); wl = QVBoxLayout(wrap); wl.setContentsMargins(28, 14, 28, 14)
        card = QFrame(); card.setObjectName("card"); cl = QVBoxLayout(card); cl.setContentsMargins(24, 20, 24, 20)
        l = QLabel(html); l.setObjectName("page"); l.setAlignment(Qt.AlignTop | Qt.AlignLeft); l.setWordWrap(True)
        cl.addWidget(l)
        if button:
            bt = QPushButton(button[0]); bt.setObjectName("create"); bt.setCursor(Qt.PointingHandCursor); bt.clicked.connect(button[1])
            bt.setFixedWidth(280); cl.addWidget(bt)
        wl.addWidget(card); wl.addStretch(); return wrap

    def card(self, n, title):
        f = QFrame(); f.setObjectName("card"); v = QVBoxLayout(f); v.setContentsMargins(18, 10, 18, 14); v.setSpacing(8)
        h = QHBoxLayout(); h.setSpacing(12); b = QLabel(str(n)); b.setObjectName("step")
        t = QLabel(title); t.setObjectName("h")
        h.addWidget(b); h.addWidget(t); h.addStretch(); v.addLayout(h)
        return f, v

    # ---------- inicio ----------
    def home(self):
        w = QWidget(); g = QVBoxLayout(w); g.setContentsMargins(28, 10, 28, 12); g.setSpacing(10)

        c1, v = self.card(1, T("Selecciona tu carpeta de música"))
        r = QHBoxLayout(); r.setSpacing(12)
        self.path = QLineEdit(); self.path.setPlaceholderText(T("/Users/tu_usuario/Music/BACK UP 1"))
        self.path.returnPressed.connect(self.preview)
        bb = QPushButton(T("Examinar…")); bb.setObjectName("ghost"); bb.setCursor(Qt.PointingHandCursor); bb.clicked.connect(self.browse)
        r.addWidget(self.path, 1); r.addWidget(bb); v.addLayout(r); g.addWidget(c1)

        c2, v = self.card(2, T("Elige el programa(s) a actualizar"))
        r = QHBoxLayout(); r.setSpacing(14); self.progs = {}
        for k, a in ADAPTERS.items():
            b = QPushButton(); b.setObjectName("prog"); b.setCheckable(True); b.setChecked(k == "serato")
            b.setCursor(Qt.PointingHandCursor); b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            def upd(_=None, b=b, lbl=a.label): b.setText(("✔  " if b.isChecked() else "○  ") + lbl)
            b.toggled.connect(upd); upd(); self.progs[k] = b; r.addWidget(b)
        n = QLabel(T("Trabaja con uno o varios\nprogramas a la vez.")); n.setObjectName("note"); n.setContentsMargins(10, 0, 0, 0); r.addWidget(n)
        v.addLayout(r); g.addWidget(c2)

        c3, v = self.card(3, T("Vista previa de cambios"))
        r = QHBoxLayout(); r.setSpacing(16)
        self.tree = QTreeWidget(); self.tree.setHeaderHidden(True); self.tree.setColumnCount(3)
        self.tree.setIconSize(QSize(22, 22)); self.tree.setIndentation(24); self.tree.setMinimumHeight(150)
        hd = self.tree.header(); hd.setStretchLastSection(False)
        hd.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hd.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents); hd.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        r.addWidget(self.tree, 5)
        stats = QFrame(); stats.setObjectName("stats"); stats.setFixedWidth(260); stats.setMinimumHeight(150)
        st = QVBoxLayout(stats); st.setContentsMargins(16, 10, 16, 10); st.setSpacing(10)
        l1, self.n_new, t1 = stat_row(GREEN, "+"); t1.setText(T("Canciones nuevas"))
        l2, self.n_del, t2 = stat_row(RED, "−"); t2.setText(T("Canciones eliminadas"))
        l3, self.n_mv, t3 = stat_row(CYAN, "⇄"); t3.setText(T("Canciones movidas"))
        st.addStretch()
        for l in (l1, l2, l3): st.addLayout(l)
        st.addStretch(); r.addWidget(stats)
        side = QWidget(); side.setFixedWidth(240); side.setMinimumHeight(150)
        right = QVBoxLayout(side); right.setContentsMargins(0, 0, 0, 0); right.setSpacing(8)
        self.new_btn = QPushButton(T("＋  Crear playlists")); self.new_btn.setObjectName("create"); self.new_btn.setEnabled(False)
        self.new_btn.setCursor(Qt.PointingHandCursor); self.new_btn.clicked.connect(self.create_backup)
        self.go_btn = QPushButton(T("⟳  Actualizar")); self.go_btn.setObjectName("go"); self.go_btn.setEnabled(False)
        self.go_btn.setCursor(Qt.PointingHandCursor); self.go_btn.clicked.connect(self.update_now)
        glow = QGraphicsDropShadowEffect(self.go_btn); glow.setBlurRadius(34); glow.setOffset(0, 0); glow.setColor(QColor(25, 195, 255, 150))
        self.go_btn.setGraphicsEffect(glow)
        nt = QLabel(T("Crear: primera vez\nActualizar: solo los cambios")); nt.setObjectName("note"); nt.setAlignment(Qt.AlignCenter)
        right.addStretch(); right.addWidget(self.new_btn); right.addWidget(self.go_btn); right.addSpacing(4); right.addWidget(nt); right.addStretch()
        r.addWidget(side); v.addLayout(r); g.addWidget(c3, 1)

        c4, v = self.card("≡", T("Registro de actividad"))
        self.log = QPlainTextEdit(); self.log.setReadOnly(True); self.log.setFixedHeight(76)
        hl = v.itemAt(0).layout()
        self.status = QLabel(""); self.status.setObjectName("note")
        self.bar = QProgressBar(); self.bar.setTextVisible(False); self.bar.setFixedSize(180, 8); self.bar.hide()
        rb = QPushButton(T("↩  Restaurar")); rb.setObjectName("ghost"); rb.setCursor(Qt.PointingHandCursor)
        rb.setStyleSheet("padding:4px 14px;min-height:16px;"); rb.clicked.connect(self.open_restore)
        cl = QPushButton(T("Limpiar")); cl.setObjectName("ghost"); cl.setCursor(Qt.PointingHandCursor)
        cl.setStyleSheet("padding:4px 14px;min-height:16px;"); cl.clicked.connect(self.log.clear)
        for x in (self.status, self.bar, rb, cl): hl.addWidget(x)
        v.addWidget(self.log); g.addWidget(c4)
        for b in self.progs.values(): b.clicked.connect(self.preview)
        return w

    # ---------- actualizaciones de la app ----------
    def updates_page(self):
        w = QWidget(); g = QVBoxLayout(w); g.setContentsMargins(28, 10, 28, 12); g.setSpacing(10)
        c, v = self.card("⬆", T("Actualizaciones"))
        cur = QLabel(T("Versión instalada: <b>v{v}</b>", v=__version__)); cur.setObjectName("page"); v.addWidget(cur)
        self.up_state = QLabel(T("Aún no se ha comprobado.")); self.up_state.setObjectName("page"); self.up_state.setWordWrap(True); v.addWidget(self.up_state)
        self.up_notes = QLabel(""); self.up_notes.setObjectName("note"); self.up_notes.setWordWrap(True)
        self.up_notes.setTextInteractionFlags(Qt.TextSelectableByMouse); v.addWidget(self.up_notes)
        self.up_bar = QProgressBar(); self.up_bar.setTextVisible(False); self.up_bar.setFixedHeight(8); self.up_bar.hide(); v.addWidget(self.up_bar)
        row = QHBoxLayout(); row.setSpacing(10)
        self.up_check = QPushButton(T("Buscar actualizaciones")); self.up_check.setObjectName("create"); self.up_check.setFixedWidth(230)
        self.up_check.setCursor(Qt.PointingHandCursor); self.up_check.clicked.connect(lambda: self.check_updates(True))
        self.up_dl = QPushButton(T("Descargar")); self.up_dl.setObjectName("ghost"); self.up_dl.setEnabled(False); self.up_dl.setCursor(Qt.PointingHandCursor)
        self.up_dl.clicked.connect(lambda: self.up_info and webbrowser.open(self.up_info["page"]))
        self.up_inst = QPushButton(T("Instalar ahora")); self.up_inst.setObjectName("go"); self.up_inst.setEnabled(False)
        self.up_inst.setFixedWidth(220); self.up_inst.setCursor(Qt.PointingHandCursor); self.up_inst.clicked.connect(self.install_update)
        for b in (self.up_check, self.up_dl, self.up_inst): row.addWidget(b)
        row.addStretch(); v.addLayout(row)
        au = QCheckBox(T("Buscar actualizaciones al abrir la app")); au.setChecked(bool(settings.get("auto_update_check")))
        au.toggled.connect(lambda b: settings.put("auto_update_check", b)); v.addWidget(au)
        hint = QLabel(T("Las versiones se publican en GitHub. Si instalas desde aquí, macOS puede pedirte otra vez el permiso «Acceso total al disco».")); hint.setObjectName("note"); hint.setWordWrap(True); v.addWidget(hint)
        g.addWidget(c); g.addStretch(); return w

    def check_updates(self, manual=False):
        if self.up_worker is not None and self.up_worker.isRunning(): return
        self.up_state.setText(T("Comprobando…"))
        w = Worker(lambda log, prog: updater.latest()); self.up_worker = w
        w.done.connect(lambda info: self.on_update_info(info, manual))
        w.fail.connect(lambda e: self.up_state.setText(T("No pude comprobar las actualizaciones. Revisa tu conexión a internet.")))
        w.start()

    def on_update_info(self, info, manual):
        self.up_info = info; self.up_dl.setEnabled(False); self.up_inst.setEnabled(False); self.up_notes.setText("")
        self.nav[1].setText(T("Actualizaciones"))
        if not info or not info.get("version"):
            self.up_state.setText(T("Todavía no hay versiones publicadas en GitHub.")); return
        if not updater.is_newer(info["version"]):
            self.up_state.setText(T("Estás al día ✔ (v{v})", v=__version__)); return
        self.up_state.setText(T("<b style='color:#ffb02e'>Hay una versión nueva: v{v}</b>", v=info["version"]))
        notes = info.get("notes", "")
        if notes: self.up_notes.setText(notes[:500] + ("…" if len(notes) > 500 else ""))
        self.up_dl.setEnabled(True); self.up_inst.setEnabled(updater.can_self_install() and updater.asset_name() in info["assets"])
        self.nav[1].setText(T("Actualizaciones") + "  ●")
        if not manual: self.say(T("Hay una versión nueva: v{v}. Ve a la pestaña Actualizaciones.", v=info["version"]))

    def install_update(self):
        info = self.up_info; name = updater.asset_name()
        if self.busy or not info or name not in info["assets"]: return
        if QMessageBox.question(self, APP_NAME, T("La app se cerrará y se abrirá de nuevo con la versión nueva. macOS puede pedirte otra vez el permiso «Acceso total al disco».\n\n¿Instalar ahora?")) != QMessageBox.Yes: return
        url = info["assets"][name]
        def job(log, prog):
            dest = os.path.join(tempfile.gettempdir(), name)
            updater.download(url, dest, lambda a, b: prog(a, b, T("Descargando… {p}%", p=int(100 * a / b) if b else 0)))
            prog(0, 0, T("Instalando…")); updater.install_mac(dest); return True
        self.busy = True; self.sync_buttons(); self.up_bar.setRange(0, 0); self.up_bar.show()
        w = Worker(job); self.up_worker = w
        w.prog.connect(self.on_up_prog)
        w.done.connect(lambda _: [self.up_state.setText(T("Instalando… la app se reiniciará sola.")), QTimer.singleShot(600, QApplication.quit)])
        w.fail.connect(self.install_failed); w.start()

    def on_up_prog(self, v, total, text):
        if total <= 0: self.up_bar.setRange(0, 0)
        else: self.up_bar.setRange(0, total); self.up_bar.setValue(v)
        if text: self.up_state.setText(text)

    def install_failed(self, e):
        self.busy = False; self.up_bar.hide(); self.sync_buttons()
        self.up_state.setText(T("No pude instalar la actualización: {e}\nPuedes usar «Descargar».", e=e))

    # ---------- configuracion ----------
    def settings_page(self):
        w = QWidget(); g = QVBoxLayout(w); g.setContentsMargins(28, 10, 28, 12); g.setSpacing(10)
        def row(label, widget):
            r = QHBoxLayout(); l = QLabel(label); l.setMinimumWidth(300); r.addWidget(l); r.addWidget(widget); r.addStretch(); return r

        c, v = self.card("⚙", T("General"))
        lang = QComboBox(); lang.addItems(["Español", "English"]); lang.setCurrentIndex(1 if settings.get("lang") == "en" else 0)
        lang.currentIndexChanged.connect(self.set_lang); v.addLayout(row(T("Idioma"), lang))
        keep = QComboBox(); keep.addItems(["5", "10", "15", "30"]); keep.setCurrentText(str(settings.get("keep")))
        keep.currentTextChanged.connect(lambda t: settings.put("keep", int(t))); v.addLayout(row(T("Backups a conservar por programa"), keep))
        so = QCheckBox(T("Serato: mantener mis crates en orden alfabético (reinicia el orden manual de crates)")); so.setChecked(bool(settings.get("serato_sort")))
        so.toggled.connect(lambda b: settings.put("serato_sort", b)); v.addWidget(so)
        lbl = QLabel(rb_user_xml() or T("No detectado (se creará uno nuevo)")); lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextSelectableByMouse); lbl.setMinimumWidth(320)
        def pick_xml():
            f, _ = QFileDialog.getOpenFileName(self, T("XML de Rekordbox (opcional)"), os.path.expanduser("~"), "XML (*.xml)")
            if f: settings.put("rekordbox_xml", f); lbl.setText(f)
        def auto_xml():
            settings.put("rekordbox_xml", ""); lbl.setText(rb_user_xml() or T("No detectado (se creará uno nuevo)"))
        b1 = QPushButton(T("Cambiar…")); b2 = QPushButton(T("Automático"))
        for bt, fn in ((b1, pick_xml), (b2, auto_xml)):
            bt.setObjectName("ghost"); bt.setCursor(Qt.PointingHandCursor); bt.clicked.connect(fn)
        r2 = row(T("XML de Rekordbox en uso"), lbl); r2.insertWidget(r2.count() - 1, b1); r2.insertWidget(r2.count() - 1, b2)
        v.addLayout(r2); g.addWidget(c)

        c, v = self.card("◉", T("Carpeta vigilada"))
        wt = QCheckBox(T("Vigilar mis backups y avisar cuando agregues o quites música")); wt.setChecked(bool(settings.get("watch")))
        wt.toggled.connect(lambda b: [settings.put("watch", b), self.apply_watch()]); v.addWidget(wt)
        iv = QComboBox(); iv.addItems(["1", "5", "15", "30"]); iv.setCurrentText(str(settings.get("interval")))
        iv.currentTextChanged.connect(lambda t: [settings.put("interval", int(t)), self.apply_watch()])
        v.addLayout(row(T("Revisar cada (minutos)"), iv))
        au = QCheckBox(T("Actualizar automáticamente (solo si el programa DJ está cerrado)")); au.setChecked(bool(settings.get("auto")))
        au.toggled.connect(lambda b: settings.put("auto", b)); v.addWidget(au); g.addWidget(c)

        c, v = self.card("▣", T("Datos"))
        r = QHBoxLayout(); r.setSpacing(10); r_b = QHBoxLayout(); r_b.setSpacing(10)
        for n_, (text, fn) in enumerate([(T("Ver y restaurar backups…"), self.open_restore),
                         (T("Abrir carpeta de backups"), lambda: backup.open_folder(backup.backups_dir())),
                         (T("Pasos finales de Rekordbox"), lambda: self.show_rb_guide(True)),
                         (T("Diagnóstico de Rekordbox"), lambda: QMessageBox.information(self, APP_NAME, __import__("djsync.adapters.rekordbox", fromlist=["x"]).diagnose()))]):
            b = QPushButton(text); b.setObjectName("ghost"); b.setCursor(Qt.PointingHandCursor); b.clicked.connect(fn); (r if n_ < 2 else r_b).addWidget(b)
        r.addStretch(); r_b.addStretch(); v.addLayout(r); v.addLayout(r_b); g.addWidget(c); g.addStretch()
        return w

    def set_lang(self, i):
        settings.put("lang", "en" if i == 1 else "es")
        QMessageBox.information(self, APP_NAME, "Reinicia la app para aplicar el idioma.\nRestart the app to apply the language.")

    # ---------- utilidades ----------
    def say(self, m): self.log.appendPlainText("✔  " + m)
    def warn(self, m): self.log.appendPlainText("✖  " + m)

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, T("Carpeta de música"), os.path.expanduser("~/Music"))
        if d: self.path.setText(d); self.preview()

    def selected(self): return [k for k, b in self.progs.items() if b.isChecked()]

    def context(self, prog, path=None):
        return ops.context(prog, path or self.path.text().strip())

    def sync_buttons(self):
        self.new_btn.setEnabled(not self.busy and self.can_new)
        self.go_btn.setEnabled(not self.busy and self.can_upd)

    def on_prog(self, v, total, text):
        if total <= 0: self.bar.setRange(0, 0)
        else: self.bar.setRange(0, total); self.bar.setValue(v)
        if text: self.status.setText(text)

    def run_job(self, job, on_done, refresh_on_fail=True):
        if self.busy: return False
        self.busy = True; self.sync_buttons(); self.bar.setRange(0, 0); self.bar.show(); self.status.setText("")
        w = Worker(job); self.worker = w
        w.msg.connect(self.say); w.prog.connect(self.on_prog)
        w.done.connect(lambda r: self.job_end(on_done, r))
        w.fail.connect(lambda e: self.job_fail(e, refresh_on_fail))
        w.start(); return True

    def job_end(self, cb, r):
        self.busy = False; self.bar.hide(); self.status.setText("")
        try: cb(r)
        except Exception as e:
            self.warn(f"{type(e).__name__}: {e}"); _log_exc()
        self.sync_buttons()

    def job_fail(self, e, refresh):
        self.busy = False; self.bar.hide(); self.status.setText(""); self.warn(e); self.sync_buttons()
        if refresh: self.preview()

    # ---------- vista previa ----------
    def render_diff(self, d, snap):
        self.tree.clear(); items = {}
        keys = set(snap) | set(d["per"]); parents = {k.rpartition("/")[0] for k in keys}
        def total(key): return sum(len(v) for k, v in snap.items() if k == key or k.startswith(key + "/"))
        def item(key):
            if key in items: return items[key]
            parent = key.rpartition("/")[0]
            it = QTreeWidgetItem(item(parent) if parent else self.tree, [key.rpartition("/")[2]]); items[key] = it
            it.setIcon(0, icon("root" if "/" not in key else "folder" if key in parents else "playlist"))
            return it
        for key in sorted(keys, key=scanner.path_key):
            it = item(key); c = d["per"].get(key, {}); n = total(key)
            it.setText(1, T("{n} pista", n=n) if n == 1 else T("{n} pistas", n=n)); it.setForeground(1, QColor("#8fb0e0"))
            txt = " ".join(x for x in [T("+ {n} nuevas", n=c["new"]) if c.get("new") else "",
                                       T("− {n} eliminadas", n=c["removed"]) if c.get("removed") else "",
                                       T("⇄ {n} movidas", n=c["moved"]) if c.get("moved") else ""] if x)
            it.setText(2, txt); it.setForeground(2, QColor(GREEN if c.get("new") else RED if c.get("removed") else CYAN))
        self.tree.expandAll()
        self.n_new.setText(str(len(d["new"]))); self.n_del.setText(str(len(d["removed"]))); self.n_mv.setText(str(len(d["moved"])))

    def detail(self, d):
        for k, t in d["new"][:15]: self.say(T("＋ {t}  →  {k}", t=os.path.basename(t), k=k))
        for k, t in d["removed"][:15]: self.say(T("− {t}  (ya no está en {k})", t=os.path.basename(t), k=k))
        for a, b, t in d["moved"][:15]: self.say(T("⇄ {t}:  {a}  →  {b}", t=os.path.basename(t), a=a, b=b))
        extra = len(d["new"]) + len(d["removed"]) + len(d["moved"]) - 45
        if extra > 0: self.say(T("... y {n} cambios más", n=extra))

    def preview(self):
        path = self.path.text().strip(); progs = self.selected()
        if self.busy or not os.path.isdir(path) or not progs: return
        path = os.path.abspath(path)
        ctxs = {k: ops.context(k, path) for k in progs}
        reg = [k for k in progs if ctxs[k]]; miss = [k for k in progs if not ctxs[k]]
        self.can_new = self.can_upd = False
        def job(log, prog):
            log(T("Escaneando carpeta: {p} ...", p=path))
            node = scanner.scan(path, lambda n: prog(0, 0, T("Escaneando… {n} canciones", n=n)))
            if reg:
                root, prefix = ctxs[reg[0]]; new = scanner.flatten(node, prefix)
                d = state.diff(state.load(root, reg[0]), new, prefix); d["migrated"] = state.needs_migration(root, reg[0])
                return new, d
            return scanner.flatten(node, state.lib_name(path)), None
        def done(res):
            if os.path.abspath(self.path.text().strip()) != path:
                QTimer.singleShot(0, self.preview); return
            snap, d = res
            self.can_new = bool(miss) and bool(snap); self.can_upd = bool(reg)
            if d is None:
                self.render_diff({"new": [], "removed": [], "moved": [], "per": {}}, snap)
                self.say(T("Backup nuevo «{name}»: {c} crates, {s} canciones. Pulsa «Crear playlists».",
                           name=state.lib_name(path), c=len(snap), s=sum(len(v) for v in snap.values())))
            else:
                self.render_diff(d, snap); self.detail(d)
                self.say(T("Listo. {a} nuevas, {b} eliminadas, {c} movidas.", a=len(d["new"]), b=len(d["removed"]), c=len(d["moved"])))
                if d.get("migrated"): self.say(T("Este backup se actualizará al formato nuevo (lista aparte para los temas sueltos). Pulsa «Actualizar»."))
                if miss: self.say(T("Aún no está en: {l}. Pulsa «Crear playlists» para agregarlo.", l=", ".join(ADAPTERS[k].label for k in miss)))
        self.run_job(job, done, refresh_on_fail=False)

    def guard(self, progs):
        busy = [ADAPTERS[k].label for k in progs if k in ADAPTERS and ADAPTERS[k].needs_closed and app_running(ADAPTERS[k].process_name)]
        if busy:
            QMessageBox.warning(self, APP_NAME, T("Cierra estos programas antes de continuar:\n• {l}", l="\n• ".join(busy)))
        return not busy

    # ---------- crear ----------
    def create_backup(self):
        progs = self.selected(); path = os.path.abspath(self.path.text().strip())
        if self.busy or not progs: return
        name = state.lib_name(path)
        todo = [k for k in progs if not state.find_root(path, k)]          # solo los que aun no lo tienen
        for k in progs:
            if k not in todo: self.say(T("{label}: este backup ya está creado. Usa «Actualizar».", label=ADAPTERS[k].label))
        for k in list(todo):
            if [r for r in state.libs(k) if state.lib_name(r) == name]:
                self.warn(T("Ya existe otro backup llamado «{n}». Renombra la carpeta.", n=name)); todo.remove(k)
        if not todo or not self.guard(todo): return
        if "rekordbox" in todo and not rb_user_xml():
            box = QMessageBox(self); box.setWindowTitle(APP_NAME)
            box.setText(T("No encontré el XML de Rekordbox donde están tus playlists.\n\nPuedes elegir tu XML (en Rekordbox: Archivo > Exportar colección en formato xml) para agregar ahí tus backups, o crear uno nuevo."))
            pick = box.addButton(T("Elegir mi XML…"), QMessageBox.ButtonRole.AcceptRole)
            new = box.addButton(T("Crear uno nuevo"), QMessageBox.ButtonRole.ActionRole)
            box.addButton(T("Cancelar"), QMessageBox.ButtonRole.RejectRole)
            box.exec(); clicked = box.clickedButton()
            if clicked == pick:
                f, _ = QFileDialog.getOpenFileName(self, T("XML de Rekordbox (opcional)"), os.path.expanduser("~"), "XML (*.xml)")
                if not f: return
                settings.put("rekordbox_xml", f)
            elif clicked == new:
                settings.put("rekordbox_xml", RB_OUT)          # recordar: los siguientes backups se suman a ese archivo
            else:
                return
        found = [ADAPTERS[k].label for k in todo if name in ADAPTERS[k]().existing_top_names(path)]
        if found and QMessageBox.question(self, APP_NAME, T("En {l} ya existe una lista llamada «{n}» que no creó esta app (en Serato se reemplaza; en Traktor y Rekordbox quedaría duplicada).\n¿Crear de todos modos?",
                                                           l=", ".join(found), n=name)) != QMessageBox.Yes: return
        def done(r):
            out, errs = r
            for o in out: self.say(o["msg"])
            for e in errs: self.warn(e)
            rows = [{"label": o["label"], "lists": o["lists"], "songs": o["songs"], "detail": T("Creado")} for o in out]
            QTimer.singleShot(200, lambda: self.show_summary(rows, errs, any(o["k"] == "rekordbox" for o in out)))
            QTimer.singleShot(0, self.preview)
        self.run_job(lambda log, prog: ops.create(path, todo, log, prog), done)

    # ---------- actualizar ----------
    def update_now(self):
        progs = self.selected(); path = self.path.text().strip()
        if self.busy or not progs or not os.path.isdir(path) or not self.guard(progs): return
        self.do_update(path, progs)

    def do_update(self, path, progs, auto=False):
        path = os.path.abspath(path)
        def done(r):
            res, errs = r
            here = os.path.abspath(self.path.text().strip() or "/") == path
            for k, d, new, msg in res:
                self.say(msg)
                if d["new"] or d["removed"] or d["moved"] or d.get("migrated"):
                    if here: self.render_diff(d, new); self.detail(d)
                    self.say(T("{label}: {a} agregadas, {b} eliminadas, {c} movidas.", label=ADAPTERS[k].label,
                               a=len(d["new"]), b=len(d["removed"]), c=len(d["moved"])))
            for e in errs: self.warn(e)
            rows, rb = [], False
            for k, d, new, msg in res:
                ch = d["new"] or d["removed"] or d["moved"] or d.get("migrated"); rb = rb or (k == "rekordbox" and bool(ch))
                rows.append({"label": ADAPTERS[k].label, "lists": len(new), "songs": sum(len(x) for x in new.values()),
                             "detail": (f"+{len(d['new'])}  −{len(d['removed'])}  ⇄{len(d['moved'])}" if (d["new"] or d["removed"] or d["moved"]) else T("Formato actualizado")) if ch else T("Sin cambios")})
            QTimer.singleShot(200, lambda: self.show_summary(rows, errs, rb))
            QTimer.singleShot(0, self.preview)
        self.run_job(lambda log, prog: ops.update(path, progs, log, prog), done)

    def show_summary(self, rows, errs, rekordbox):
        if rows or errs: SummaryDialog(self, rows, errs, rekordbox).exec()

    def show_rb_guide(self, force=False):
        if force or not settings.get("rb_guide_hide"): RekordboxGuide(self).exec()

    # ---------- restaurar ----------
    def open_restore(self):
        if not self.busy: RestoreDialog(self).exec()

    def run_restore(self, run):
        program = next((b.get("program") for b in backup.list_backups() if b["run"] == run), None)
        if program in ADAPTERS and not self.guard([program]): return
        def job(log, prog):
            prog(0, 0, T("Restaurando backup..."))
            return backup.restore(run, log)
        self.run_job(job, lambda n: [self.say(T("Backup restaurado ({n} elementos).", n=n)), self.preview()])

    # ---------- carpeta vigilada ----------
    def apply_watch(self):
        self.timer.stop(); self.sigs = {}
        if settings.get("watch"):
            self.timer.start(max(1, int(settings.get("interval"))) * 60000)
            QTimer.singleShot(1500, self.watch_tick)

    def watch_tick(self):
        if self.busy or (self.wworker is not None and self.wworker.isRunning()): return
        libs = {}
        for k in ADAPTERS:
            for r in state.libs(k):
                if os.path.isdir(r): libs.setdefault(r, []).append(k)
        if not libs: return
        w = Worker(lambda log, prog: {r: scanner.signature(r) for r in libs}); self.wworker = w
        w.done.connect(lambda sigs, libs=libs: self.watch_done(sigs, libs)); w.start()

    def watch_done(self, sigs, libs):
        changed = [r for r, s in sigs.items() if r in self.sigs and self.sigs[r] != s]
        for r, s in sigs.items(): self.sigs.setdefault(r, s)          # primera pasada = punto de partida
        if not changed or self.busy: return
        r = changed[0]; progs = libs[r]; self.sigs[r] = sigs[r]; name = state.lib_name(r)
        idle = not any(ADAPTERS[k].needs_closed and app_running(ADAPTERS[k].process_name) for k in progs)
        if settings.get("auto") and idle:
            self.say(T("Cambios detectados en «{n}». Actualizando automáticamente...", n=name)); self.do_update(r, progs, auto=True)
        else:
            self.say(T("Cambios detectados en «{n}». Selecciónala y pulsa Actualizar.", n=name))
            if os.path.abspath(self.path.text().strip() or "/").startswith(r): self.preview()
