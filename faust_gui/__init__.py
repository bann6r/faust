"""PySide6 desktop interface for Faust."""

from PySide6.QtWidgets import QApplication

from .main_window import FaustWindow
from .theme import apply_theme


def main() -> int:
    app = QApplication([])
    app.setApplicationName("Faust")
    app.setOrganizationName("Faust")
    apply_theme(app)

    window = FaustWindow()
    window.show()
    return app.exec()


__all__ = ["FaustWindow", "main"]
