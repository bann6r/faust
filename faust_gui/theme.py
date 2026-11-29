"""Application-wide dark theme, Onest typography, and Material Symbols."""

from pathlib import Path

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication


ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "fonts"


def _load_font(path: Path) -> str | None:
    if not path.is_file():
        return None
    font_id = QFontDatabase.addApplicationFont(str(path))
    if font_id < 0:
        return None
    families = QFontDatabase.applicationFontFamilies(font_id)
    return families[0] if families else None


def material_icon_font() -> QFont:
    family = _load_font(FONT_DIR / "material-symbols.ttf")
    font = QFont(family or "sans-serif")
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return font


def apply_theme(app: QApplication) -> QFont:
    """Load bundled fonts and apply a dark palette/style to the whole app."""
    onest_family = _load_font(FONT_DIR / "onest-variable.ttf")
    _load_font(FONT_DIR / "material-symbols.ttf")

    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#111318"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#e7e9ee"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#191c23"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#20242d"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#20242d"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#f3f4f6"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#e7e9ee"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#252a34"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e7e9ee"))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#8b9cff"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#10131a"))
    palette.setColor(QPalette.ColorRole.Link, QColor("#a5b4fc"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#858b98"))
    app.setPalette(palette)

    app_font = QFont(onest_family or "sans-serif")
    app_font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app_font.setPointSize(10)
    app.setFont(app_font)

    app.setStyleSheet("""
        QToolTip {
            color: #f3f4f6;
            background: #252a34;
            border: 1px solid #3a4150;
            padding: 6px 8px;
        }
        QMainWindow, QWidget {
            background: #111318;
            color: #e7e9ee;
        }
        QFrame#Sidebar {
            background: #171a21;
            border-right: 1px solid #292e39;
        }
        QLabel#Brand {
            color: #f4f5f8;
            font-size: 19px;
            font-weight: 650;
        }
        QLabel#Muted {
            color: #9299a8;
        }
        QLabel#PageTitle {
            font-size: 26px;
            font-weight: 650;
            color: #f4f5f8;
        }
        QFrame#Panel {
            background: #191c23;
            border: 1px solid #2b303b;
            border-radius: 12px;
        }
        QPushButton {
            background: #252a34;
            color: #e7e9ee;
            border: 1px solid #353c49;
            border-radius: 8px;
            padding: 9px 14px;
        }
        QPushButton:hover {
            background: #303746;
            border-color: #59647a;
        }
        QPushButton:pressed {
            background: #202530;
        }
        QPushButton#Primary {
            background: #8b9cff;
            color: #10131a;
            border: 0;
            font-weight: 650;
        }
        QPushButton#Primary:hover {
            background: #a2afff;
        }
        QPushButton#Nav {
            text-align: left;
            background: transparent;
            border: 0;
            padding: 10px 12px;
        }
        QPushButton#Nav:hover, QPushButton#Nav:checked {
            background: #292f3b;
        }
        QPlainTextEdit {
            background: #0d0f14;
            color: #cbd2df;
            border: 1px solid #2b303b;
            border-radius: 8px;
            padding: 8px;
            selection-background-color: #5969a8;
        }
        QScrollBar:vertical {
            background: transparent;
            width: 10px;
            margin: 2px;
        }
        QScrollBar::handle:vertical {
            background: #3a4150;
            border-radius: 5px;
            min-height: 24px;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0;
        }
        QMessageBox, QDialog {
            background: #191c23;
        }
    """)
    return app_font
