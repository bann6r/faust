"""Faust Editor: project launcher and lightweight script workspace."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PySide6.QtCore import QDir, QModelIndex
from PySide6.QtGui import QAction, QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFileSystemModel,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTreeView,
    QVBoxLayout,
    QWidget,
    QInputDialog,
)

from .creator import create_project


APP_STYLE = """
QMainWindow, QWidget { background: #17191f; color: #e8eaf0; font-size: 13px; }
QLabel#hero { font-size: 27px; font-weight: 700; }
QLabel#muted { color: #9ba3b4; }
QPushButton { background: #2a303c; border: 1px solid #3a4252;
    border-radius: 7px; padding: 10px 15px; min-height: 18px; }
QPushButton:hover { background: #363e4d; }
QPushButton#primary { background: #526fe5; border-color: #526fe5; font-weight: 600; }
QPushButton#primary:hover { background: #6680ef; }
QTreeView, QPlainTextEdit { background: #20242d; border: 1px solid #343b49;
    border-radius: 6px; selection-background-color: #526fe5; }
QPlainTextEdit { padding: 10px; font-family: monospace; font-size: 13px; }
"""


def read_project(descriptor_path: Path) -> tuple[Path, dict]:
    """Load and validate a Faust project descriptor."""
    descriptor_path = descriptor_path.expanduser().resolve()
    if descriptor_path.suffix != ".faust" or not descriptor_path.is_file():
        raise ValueError("Choose a valid .faust project file.")

    try:
        data = json.loads(descriptor_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Could not read project descriptor: {error}") from error

    if not isinstance(data, dict) or data.get("format") != "faust-project":
        raise ValueError("This file is not a supported Faust project.")
    if data.get("version") != 1:
        raise ValueError(f"Unsupported Faust project version: {data.get('version')!r}")

    root = descriptor_path.parent
    entry = (root / str(data.get("entry_script", ""))).resolve()
    if not entry.is_relative_to(root) or entry.suffix != ".fst":
        raise ValueError("The project's entry script path is invalid.")
    return root, data


class ProjectLauncher(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Faust")
        self.setMinimumSize(560, 360)
        self.setStyleSheet(APP_STYLE)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(42, 36, 42, 36)
        layout.setSpacing(18)
        title = QLabel("Faust")
        title.setObjectName("hero")
        subtitle = QLabel("A place to build your next 3D game.")
        subtitle.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(20)

        new_button = QPushButton("Create a new project")
        new_button.setObjectName("primary")
        new_button.clicked.connect(self.new_project)
        open_button = QPushButton("Open an existing project…")
        open_button.clicked.connect(self.open_project)
        layout.addWidget(new_button)
        layout.addWidget(open_button)
        layout.addStretch(1)

        note = QLabel("Projects use .faust descriptors and .fst scripts.")
        note.setObjectName("muted")
        layout.addWidget(note)
        self.setCentralWidget(page)

    def new_project(self) -> None:
        name, accepted = QInputDialog.getText(self, "New Faust project", "Project name:")
        if not accepted:
            return
        parent = QFileDialog.getExistingDirectory(
            self, "Choose where to create the project", str(Path.home())
        )
        if not parent:
            return
        try:
            project_root = create_project(Path(parent), name.strip())
            descriptor = project_root / f"{name.strip()}.faust"
            self.open_workspace(descriptor)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Could not create project", str(error))

    def open_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Faust project", str(Path.home()), "Faust projects (*.faust)"
        )
        if path:
            self.open_workspace(Path(path))

    def open_workspace(self, descriptor: Path) -> None:
        try:
            root, metadata = read_project(descriptor)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Could not open project", str(error))
            return
        self.workspace = EditorWindow(root, descriptor, metadata)
        self.workspace.show()
        self.close()


class EditorWindow(QMainWindow):
    def __init__(self, root: Path, descriptor: Path, metadata: dict) -> None:
        super().__init__()
        self.project_root = root
        self.descriptor = descriptor
        self.metadata = metadata
        self.current_file: Path | None = None
        self.dirty = False
        self.setWindowTitle(f"{metadata.get('name', root.name)} — Faust")
        self.resize(1180, 760)
        self.setStyleSheet(APP_STYLE)

        file_menu = self.menuBar().addMenu("File")
        save_action = QAction("Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)
        new_script_action = QAction("New script…", self)
        new_script_action.triggered.connect(self.new_script)
        file_menu.addAction(new_script_action)

        toolbar = self.addToolBar("Project")
        toolbar.addAction(save_action)
        toolbar.addAction(new_script_action)
        run_action = QAction("Run", self)
        run_action.setEnabled(False)
        run_action.setToolTip("The Faust script runtime is not implemented yet.")
        toolbar.addAction(run_action)

        split = QSplitter()
        self.file_model = QFileSystemModel(self)
        self.file_model.setRootPath(str(root))
        self.file_model.setFilter(QDir.AllEntries | QDir.NoDotAndDotDot)
        self.file_tree = QTreeView()
        self.file_tree.setModel(self.file_model)
        self.file_tree.setRootIndex(self.file_model.index(str(root)))
        for column in range(1, 4):
            self.file_tree.hideColumn(column)
        self.file_tree.clicked.connect(self.open_tree_item)
        split.addWidget(self.file_tree)

        editor_panel = QWidget()
        editor_layout = QVBoxLayout(editor_panel)
        editor_layout.setContentsMargins(10, 10, 10, 10)
        self.file_label = QLabel("Select a .fst script to edit")
        self.file_label.setObjectName("muted")
        self.code_editor = QPlainTextEdit()
        self.code_editor.setPlaceholderText("Your Faust script will appear here…")
        self.code_editor.setEnabled(False)
        self.code_editor.textChanged.connect(self.mark_dirty)
        editor_layout.addWidget(self.file_label)
        editor_layout.addWidget(self.code_editor, 1)
        split.addWidget(editor_panel)
        split.setStretchFactor(1, 1)
        split.setSizes([270, 900])
        self.setCentralWidget(split)
        self.statusBar().showMessage(f"Project: {root}")

    def mark_dirty(self) -> None:
        if self.current_file is not None:
            self.dirty = True
            self.file_label.setText(f"{self.current_file.relative_to(self.project_root)}  •  Unsaved changes")

    def confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        answer = QMessageBox.question(
            self, "Unsaved changes", "Save changes to the current script?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )
        if answer == QMessageBox.Cancel:
            return False
        if answer == QMessageBox.Save:
            return self.save_file()
        return True

    def open_tree_item(self, index: QModelIndex) -> None:
        path = Path(self.file_model.filePath(index)).resolve()
        if not path.is_file() or path.suffix != ".fst":
            return
        if not self.confirm_discard():
            return
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as error:
            QMessageBox.critical(self, "Could not open script", str(error))
            return
        self.current_file = path
        self.dirty = False
        self.code_editor.blockSignals(True)
        self.code_editor.setPlainText(content)
        self.code_editor.blockSignals(False)
        self.code_editor.setEnabled(True)
        self.file_label.setText(str(path.relative_to(self.project_root)))
        self.statusBar().showMessage(f"Opened {path.name}")

    def save_file(self) -> bool:
        if self.current_file is None:
            return False
        try:
            self.current_file.write_text(self.code_editor.toPlainText(), encoding="utf-8")
        except OSError as error:
            QMessageBox.critical(self, "Could not save script", str(error))
            return False
        self.dirty = False
        self.file_label.setText(str(self.current_file.relative_to(self.project_root)))
        self.statusBar().showMessage(f"Saved {self.current_file.name}", 3000)
        return True

    def new_script(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Create Faust script", str(self.project_root / "scripts" / "new_script.fst"),
            "Faust scripts (*.fst)",
        )
        if not path:
            return
        target = Path(path).resolve()
        if not target.is_relative_to(self.project_root) or target.suffix != ".fst":
            QMessageBox.warning(self, "Invalid script path", "Scripts must be .fst files inside this project.")
            return
        if not self.confirm_discard():
            return
        if target.exists():
            QMessageBox.warning(self, "File already exists", "Choose a new filename.")
            return
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# New Faust script.\n", encoding="utf-8")
        except OSError as error:
            QMessageBox.critical(self, "Could not create script", str(error))
            return
        self.file_tree.setRootIndex(self.file_model.index(str(self.project_root)))
        self.open_file_directly(target)

    def open_file_directly(self, path: Path) -> None:
        self.current_file = path
        self.dirty = False
        self.code_editor.blockSignals(True)
        self.code_editor.setPlainText(path.read_text(encoding="utf-8"))
        self.code_editor.blockSignals(False)
        self.code_editor.setEnabled(True)
        self.file_label.setText(str(path.relative_to(self.project_root)))

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.confirm_discard():
            event.accept()
        else:
            event.ignore()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Faust")
    launcher = ProjectLauncher()
    launcher.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
