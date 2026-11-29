"""Main Faust desktop window and sample-process controls."""

import sys

from PySide6.QtCore import QProcess, Qt
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .theme import ROOT, material_icon_font


class FaustWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Faust")
        self.resize(1120, 760)
        self.setMinimumSize(820, 560)
        self._process: QProcess | None = None
        self._icon_font: QFont = material_icon_font()
        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(224)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 24, 16, 18)
        side_layout.setSpacing(10)

        brand = QLabel("faust")
        brand.setObjectName("Brand")
        side_layout.addWidget(brand)

        subtitle = QLabel("game engine")
        subtitle.setObjectName("Muted")
        side_layout.addWidget(subtitle)
        side_layout.addSpacing(24)

        self._nav_button(side_layout, "home", "Home", checked=True)
        self._nav_button(side_layout, "view_in_ar", "Anura")
        self._nav_button(side_layout, "terminal", "Output")

        side_layout.addStretch(1)
        version = QLabel("desktop interface · preview")
        version.setObjectName("Muted")
        version.setWordWrap(True)
        side_layout.addWidget(version)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(34, 30, 34, 28)
        content_layout.setSpacing(20)

        heading_row = QHBoxLayout()
        heading_col = QVBoxLayout()
        title = QLabel("Home")
        title.setObjectName("PageTitle")
        heading_col.addWidget(title)
        intro = QLabel("Your little corner of Faust.")
        intro.setObjectName("Muted")
        heading_col.addWidget(intro)
        heading_row.addLayout(heading_col)
        heading_row.addStretch(1)
        self.status = QLabel("●  Ready")
        self.status.setStyleSheet("color: #9bd6ad;")
        heading_row.addWidget(self.status, alignment=Qt.AlignmentFlag.AlignTop)
        content_layout.addLayout(heading_row)

        panel = QFrame()
        panel.setObjectName("Panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 20, 22, 20)
        panel_layout.setSpacing(12)

        panel_title = QLabel("Run a sample")
        panel_title.setStyleSheet("font-size: 17px; font-weight: 650;")
        panel_layout.addWidget(panel_title)
        panel_description = QLabel(
            "Launch the current OpenGL scene or the small Vulkan bring-up sample."
        )
        panel_description.setObjectName("Muted")
        panel_description.setWordWrap(True)
        panel_layout.addWidget(panel_description)

        actions = QHBoxLayout()
        self.run_scene_button = QPushButton("Run scene")
        self.run_scene_button.setObjectName("Primary")
        self.run_scene_button.clicked.connect(lambda: self._start_sample("game.py"))
        actions.addWidget(self.run_scene_button)

        self.run_vulkan_button = QPushButton("Run Vulkan sample")
        self.run_vulkan_button.clicked.connect(
            lambda: self._start_sample("game_vulkan.py")
        )
        actions.addWidget(self.run_vulkan_button)
        actions.addStretch(1)
        panel_layout.addLayout(actions)
        content_layout.addWidget(panel)

        output_header = QHBoxLayout()
        output_title = QLabel("Output")
        output_title.setStyleSheet("font-size: 17px; font-weight: 650;")
        output_header.addWidget(output_title)
        output_header.addStretch(1)
        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.output.clear)
        output_header.addWidget(clear_button)
        content_layout.addLayout(output_header)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setPlaceholderText("Process output will show up here.")
        self.output.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        content_layout.addWidget(self.output, 1)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(root)

    def _nav_button(
        self, layout: QVBoxLayout, icon_name: str, label: str, checked: bool = False
    ) -> None:
        button = QPushButton()
        button.setObjectName("Nav")
        button.setCheckable(True)
        button.setChecked(checked)
        row = QHBoxLayout(button)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        icon = QLabel(icon_name)
        icon.setFont(self._icon_font)
        icon.setFixedWidth(22)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(icon)

        text = QLabel(label)
        row.addWidget(text)
        row.addStretch(1)
        layout.addWidget(button)

    def _start_sample(self, script_name: str) -> None:
        if self._process is not None and self._process.state() != QProcess.ProcessState.NotRunning:
            QMessageBox.information(
                self,
                "Faust is already running",
                "Close the current sample before starting another one.",
            )
            return

        script = ROOT / script_name
        if not script.is_file():
            QMessageBox.critical(
                self,
                "Sample not found",
                f"Couldn't find {script_name} in the project directory.",
            )
            return

        process = QProcess(self)
        process.setWorkingDirectory(str(ROOT))
        process.setProgram(sys.executable)
        process.setArguments([str(script)])
        process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        process.readyReadStandardOutput.connect(
            lambda p=process: self._append_output(p.readAllStandardOutput().data().decode(errors="replace"))
        )
        process.errorOccurred.connect(
            lambda error, p=process: self._process_error(p, error)
        )
        process.finished.connect(
            lambda code, status, p=process: self._process_finished(p, code, status)
        )
        self._process = process
        self.status.setText(f"●  Running {script_name}")
        self.status.setStyleSheet("color: #e7c58a;")
        self.run_scene_button.setEnabled(False)
        self.run_vulkan_button.setEnabled(False)
        self.output.appendPlainText(f"$ {sys.executable} {script_name}")
        process.start()

    def _append_output(self, text: str) -> None:
        if text:
            self.output.moveCursor(QTextCursor.MoveOperation.End)
            self.output.insertPlainText(text)
            self.output.ensureCursorVisible()

    def _process_error(self, process: QProcess, error: QProcess.ProcessError) -> None:
        if process is self._process:
            QMessageBox.critical(
                self,
                "Couldn't start sample",
                process.errorString(),
            )
            self.status.setText("●  Ready")
            self.status.setStyleSheet("color: #9bd6ad;")
            self.run_scene_button.setEnabled(True)
            self.run_vulkan_button.setEnabled(True)
            self._process = None
            process.deleteLater()

    def _process_finished(
        self,
        process: QProcess,
        exit_code: int,
        _exit_status: QProcess.ExitStatus,
    ) -> None:
        if process is not self._process:
            return
        self._append_output(f"\n[process exited with code {exit_code}]\n")
        self.status.setText("●  Ready")
        self.status.setStyleSheet("color: #9bd6ad;")
        self.run_scene_button.setEnabled(True)
        self.run_vulkan_button.setEnabled(True)
        self._process = None
        process.deleteLater()

    def closeEvent(self, event) -> None:
        if self._process is not None and self._process.state() != QProcess.ProcessState.NotRunning:
            self._process.terminate()
            if not self._process.waitForFinished(1500):
                self._process.kill()
                self._process.waitForFinished(1000)
        event.accept()
