"""PySide6-based Faust project creator."""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QPushButton, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)


def valid_project_name(name: str) -> bool:
    return bool(name.strip()) and name not in {".", ".."} and not re.search(r'[<>:"/\\|?*]', name)


def create_project(parent: Path, name: str) -> Path:
    """Create a project directory, JSON .faust descriptor, and starter .fst script."""
    if not valid_project_name(name):
        raise ValueError("Choose a project name without filesystem-reserved characters.")

    parent = parent.expanduser().resolve()
    if not parent.is_dir():
        raise NotADirectoryError(f"Project location does not exist: {parent}")
    project_dir = parent / name
    if project_dir.exists():
        raise FileExistsError(f"The project directory already exists: {project_dir}")

    project_dir.mkdir()
    try:
        (project_dir / "scripts").mkdir()
        (project_dir / "assets").mkdir()
        (project_dir / "scenes").mkdir()
        descriptor = {
            "format": "faust-project",
            "version": 1,
            "name": name,
            "entry_script": "scripts/main.fst",
        }
        (project_dir / f"{name}.faust").write_text(
            json.dumps(descriptor, indent=4) + "\n", encoding="utf-8"
        )
        (project_dir / "scripts" / "main.fst").write_text(
            "# Main script for this Faust project.\n", encoding="utf-8"
        )
    except Exception:
        shutil.rmtree(project_dir, ignore_errors=True)
        raise
    return project_dir


class ProjectCreator(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Faust Project Creator")
        self.setMinimumSize(620, 480)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        heading = QLabel("Create a Faust project")
        heading.setObjectName("heading")
        subtitle = QLabel("Set up a new 3D project with a descriptor and starter script.")
        subtitle.setObjectName("muted")
        layout.addWidget(heading)
        layout.addWidget(subtitle)

        form = QFormLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(12)
        self.name_input = QLineEdit("MyFirstGame")
        self.name_input.setPlaceholderText("Project name")
        self.name_input.textChanged.connect(self.refresh_preview)
        form.addRow("Project name", self.name_input)

        location_row = QHBoxLayout()
        self.location_input = QLineEdit(str(Path.home() / "Projects"))
        self.location_input.setPlaceholderText("Choose a parent folder")
        self.location_input.textChanged.connect(self.refresh_preview)
        browse = QPushButton("Browse…")
        browse.clicked.connect(self.browse_location)
        location_row.addWidget(self.location_input, 1)
        location_row.addWidget(browse)
        form.addRow("Location", location_row)
        layout.addLayout(form)

        layout.addWidget(QLabel("PROJECT STRUCTURE"))
        self.preview = QTreeWidget()
        self.preview.setHeaderHidden(True)
        self.preview.setRootIsDecorated(True)
        layout.addWidget(self.preview, 1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = QPushButton("Close")
        cancel.clicked.connect(self.close)
        self.create_button = QPushButton("Create project")
        self.create_button.setObjectName("primary")
        self.create_button.clicked.connect(self.on_create)
        footer.addWidget(cancel)
        footer.addWidget(self.create_button)
        layout.addLayout(footer)

        self.setStyleSheet("""
            QMainWindow, QWidget { background: #17191f; color: #e8eaf0; font-size: 13px; }
            QLabel#heading { font-size: 25px; font-weight: 700; }
            QLabel#muted { color: #9ba3b4; }
            QLineEdit, QTreeWidget { background: #222630; border: 1px solid #363d4b;
                border-radius: 7px; padding: 9px; selection-background-color: #526fe5; }
            QLineEdit:focus { border: 1px solid #7189ff; }
            QTreeWidget { padding: 8px; }
            QPushButton { background: #2a303c; border: 1px solid #3a4252;
                border-radius: 7px; padding: 9px 15px; min-height: 18px; }
            QPushButton:hover { background: #363e4d; }
            QPushButton#primary { background: #526fe5; border-color: #526fe5; font-weight: 600; }
            QPushButton#primary:hover { background: #6680ef; }
        """)
        self.refresh_preview()

    def browse_location(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self, "Choose project location", self.location_input.text()
        )
        if selected:
            self.location_input.setText(selected)

    def refresh_preview(self) -> None:
        name = self.name_input.text().strip() or "ProjectName"
        self.preview.clear()
        root = QTreeWidgetItem([name + "/"])
        self.preview.addTopLevelItem(root)
        for label in (f"{name}.faust", "scripts/", "assets/", "scenes/"):
            item = QTreeWidgetItem([label])
            root.addChild(item)
            if label == "scripts/":
                item.addChild(QTreeWidgetItem(["main.fst"]))
        root.setExpanded(True)
        for index in range(root.childCount()):
            root.child(index).setExpanded(True)
        location = Path(self.location_input.text()).expanduser()
        target = location / name
        self.create_button.setEnabled(
            valid_project_name(name) and location.is_dir() and not target.exists()
        )
        self.create_button.setToolTip(
            "A folder with this project name already exists." if target.exists() else ""
        )

    def on_create(self) -> None:
        try:
            project = create_project(Path(self.location_input.text()), self.name_input.text().strip())
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Could not create project", str(error))
            return
        QMessageBox.information(self, "Project created", f"Created your Faust project at:\n{project}")
        self.close()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Faust Project Creator")
    window = ProjectCreator()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
