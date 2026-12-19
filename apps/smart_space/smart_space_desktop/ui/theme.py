"""All colors live here. Futuristic 'neural glass' theme: aurora background,
translucent glass cards, neon accents."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


class C:
    BACKGROUND = "#05070D"
    SIDEBAR = "#070B14"
    CARD = "#0E1626"
    SURFACE = "#121C2E"
    ACCENT = "#3DE8FF"      # cyan
    ACCENT2 = "#8B5CFF"     # violet
    ACCENT3 = "#FF4FD8"     # magenta
    SUCCESS = "#3DFFB0"
    WARNING = "#FFC24D"
    DANGER = "#FF4D6A"
    TEXT = "#EAF2FF"
    TEXT2 = "#7F90AA"
    BORDER = "#1E2B42"

    TONES = {
        "ok": SUCCESS,
        "warn": WARNING,
        "danger": DANGER,
        "info": ACCENT,
        "violet": ACCENT2,
        "muted": TEXT2,
    }


def tone_color(tone: str) -> str:
    return C.TONES.get(tone, C.ACCENT)


FONT = '"Segoe UI Variable Display", "Segoe UI", "Inter", sans-serif'

QSS = f"""
* {{ font-family: {FONT}; font-size: 14px; color: {C.TEXT}; }}
QMainWindow {{ background: {C.BACKGROUND}; }}
QWidget#Root {{ background: {C.BACKGROUND}; }}
QWidget#Page, QWidget#Transparent, QFrame#Card {{ background: transparent; border: none; }}
QToolTip {{ background: {C.SURFACE}; color: {C.TEXT}; border: 1px solid {C.ACCENT}; padding: 5px 9px; border-radius: 6px; }}

/* ---------- sidebar ---------- */
QFrame#Sidebar {{ background: rgba(7,11,20,0.78); border: none; border-right: 1px solid rgba(61,232,255,0.10); }}
QLabel#Logo {{ font-size: 16px; font-weight: 700; letter-spacing: 4px; }}
QLabel#LogoSub {{ font-size: 10px; letter-spacing: 3px; color: {C.ACCENT}; }}
QLabel#SideInfo {{ font-size: 11px; color: {C.TEXT2}; }}
QLabel#SideInfo[demo="true"] {{ color: {C.WARNING}; font-weight: 700; letter-spacing: 1px; }}
QPushButton#Nav {{
    text-align: left; padding: 11px 16px; border: 1px solid transparent;
    border-radius: 12px; background: transparent; color: {C.TEXT2};
}}
QPushButton#Nav:hover {{ background: rgba(255,255,255,0.05); color: {C.TEXT}; }}
QPushButton#Nav:checked {{
    color: {C.TEXT}; font-weight: 600; border: 1px solid rgba(61,232,255,0.40);
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 rgba(61,232,255,0.20), stop:1 rgba(139,92,255,0.10));
}}
QPushButton#Nav:focus {{ border: 1px solid rgba(61,232,255,0.55); }}

/* ---------- topbar ---------- */
QFrame#Topbar {{ background: transparent; border: none; }}
QLabel#Title {{ font-size: 24px; font-weight: 300; letter-spacing: 3px; }}
QLabel#DemoBadge {{
    color: {C.WARNING}; border: 1px solid rgba(255,194,77,0.7); border-radius: 12px;
    padding: 4px 12px; font-weight: 700; letter-spacing: 2px; font-size: 11px;
    background: rgba(255,194,77,0.10);
}}
QLabel#Chip {{ border-radius: 10px; padding: 4px 13px; font-size: 12px; border: 1px solid rgba(255,255,255,0.12); background: rgba(255,255,255,0.04); }}
QLabel#Chip[tone="ok"]     {{ border-radius: 10px; color: {C.SUCCESS}; border-color: rgba(61,255,176,0.55); background: rgba(61,255,176,0.08); }}
QLabel#Chip[tone="warn"]   {{ border-radius: 10px; color: {C.WARNING}; border-color: rgba(255,194,77,0.55); background: rgba(255,194,77,0.08); }}
QLabel#Chip[tone="danger"] {{ border-radius: 10px; color: {C.DANGER};  border-color: rgba(255,77,106,0.55); background: rgba(255,77,106,0.08); }}
QLabel#Chip[tone="info"]   {{ border-radius: 10px; color: {C.ACCENT};  border-color: rgba(61,232,255,0.55); background: rgba(61,232,255,0.08); }}
QLabel#Chip[tone="violet"] {{ border-radius: 10px; color: #B79BFF;     border-color: rgba(139,92,255,0.55); background: rgba(139,92,255,0.10); }}
QLabel#Chip[tone="muted"]  {{ border-radius: 10px; color: {C.TEXT2}; }}
QToolButton#TopBtn {{ border: 1px solid rgba(255,255,255,0.10); padding: 6px 14px; color: {C.TEXT2}; border-radius: 12px; background: rgba(255,255,255,0.03); }}
QToolButton#TopBtn:hover {{ border-color: rgba(61,232,255,0.6); color: {C.TEXT}; background: rgba(61,232,255,0.08); }}
QToolButton#TopBtn:disabled {{ color: #34415A; border-color: rgba(255,255,255,0.05); }}
QLabel#Avatar {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 rgba(61,232,255,0.35), stop:1 rgba(139,92,255,0.35)); border-radius: 16px; color: {C.TEXT}; font-weight: 600; }}

/* ---------- text roles ---------- */
QLabel {{ background: transparent; }}
QLabel#CardTitle {{ font-size: 17px; font-weight: 600; }}
QLabel#Hero {{ font-size: 30px; font-weight: 200; letter-spacing: 4px; }}
QLabel#Section {{ font-size: 11px; font-weight: 700; letter-spacing: 3px; color: {C.ACCENT}; }}
QLabel#Muted {{ color: {C.TEXT2}; }}
QLabel#Small {{ color: {C.TEXT2}; font-size: 12px; }}
QLabel#Mono {{ color: {C.TEXT2}; font-size: 11px; font-family: "Cascadia Mono", "Consolas", monospace; }}
QLabel#Error {{ color: {C.DANGER}; font-size: 12px; }}
QLabel#Big {{ font-size: 15px; font-weight: 600; }}

/* ---------- inputs ---------- */
QLineEdit {{
    background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.10); border-radius: 14px;
    padding: 7px 16px; min-height: 24px; selection-background-color: {C.ACCENT}; selection-color: {C.BACKGROUND};
}}
QLineEdit:focus {{ border: 1px solid {C.ACCENT}; background: rgba(61,232,255,0.06); }}
QLineEdit[invalid="true"] {{ border: 1px solid {C.DANGER}; }}
QLineEdit:disabled {{ color: {C.TEXT2}; }}

/* ---------- buttons ---------- */
QPushButton#Primary {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {C.ACCENT}, stop:1 {C.ACCENT2});
    color: {C.BACKGROUND}; border: none; border-radius: 14px; padding: 7px 20px; min-height: 24px; font-weight: 700;
}}
QPushButton#Primary:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #7DF0FF, stop:1 #A98BFF); }}
QPushButton#Primary:disabled {{ background: #1B2740; color: {C.TEXT2}; }}
QPushButton#Secondary {{
    background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.14); border-radius: 14px; padding: 7px 18px; min-height: 24px;
}}
QPushButton#Secondary:hover {{ border-color: {C.ACCENT}; background: rgba(61,232,255,0.08); }}
QPushButton#Secondary:disabled {{ color: {C.TEXT2}; border-color: rgba(255,255,255,0.06); }}
QPushButton#Ghost {{ background: transparent; border: none; color: {C.TEXT2}; padding: 4px 10px; border-radius: 10px; }}
QPushButton#Ghost:hover {{ color: {C.TEXT}; background: rgba(255,255,255,0.06); }}
QPushButton#Danger {{
    background: rgba(255,77,106,0.10); border: 1px solid rgba(255,77,106,0.55); color: {C.DANGER};
    border-radius: 14px; padding: 7px 18px; min-height: 24px; font-weight: 600;
}}
QPushButton#Danger:hover {{ background: rgba(255,77,106,0.25); }}
QPushButton#Seg {{
    background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.10); padding: 5px 16px; min-height: 24px; border-radius: 0;
}}
QPushButton#Seg:checked {{ background: rgba(61,232,255,0.20); border-color: {C.ACCENT}; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border: 1px solid rgba(255,255,255,0.25); border-radius: 6px; background: rgba(255,255,255,0.05); }}
QCheckBox::indicator:checked {{ background: {C.ACCENT}; border-color: {C.ACCENT}; }}

/* ---------- sliders / scroll ---------- */
QSlider::groove:horizontal {{ height: 4px; background: rgba(255,255,255,0.12); border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {C.ACCENT}, stop:1 {C.ACCENT2}); border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 16px; height: 16px; margin: -7px 0; border-radius: 8px; background: {C.TEXT}; border: 2px solid {C.ACCENT}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: rgba(61,232,255,0.25); border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: rgba(61,232,255,0.5); }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QMessageBox {{ background: {C.CARD}; }}
"""


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(C.BACKGROUND))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(C.TEXT))
    pal.setColor(QPalette.ColorRole.Base, QColor(C.SURFACE))
    pal.setColor(QPalette.ColorRole.Text, QColor(C.TEXT))
    pal.setColor(QPalette.ColorRole.Button, QColor(C.SURFACE))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(C.TEXT))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(C.ACCENT))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(C.BACKGROUND))
    app.setPalette(pal)
    app.setStyleSheet(QSS)
