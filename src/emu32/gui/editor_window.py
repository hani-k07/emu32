"""Main window: source tabs, compile, error list, files, autosave (sections 8.3 and 8.8)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from tempfile import NamedTemporaryFile, mkdtemp

from PySide6.QtCore import QByteArray, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QComboBox,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QSizePolicy,
    QTabBar,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from emu32 import PRODUCT_NAME, __version__
from emu32.assembler import AssemblyError, Program
from emu32.assembler.cleaner import clean
from emu32.assembler.encode import detect_model
from emu32.cpu_mode import MODELS
from emu32.gui import fade, settings, theme
from emu32.gui.code_editor import CodeEditor
from emu32.gui.dialogs import (
    AboutDialog,
    FindReplaceDialog,
    NewFileDialog,
    OptionsDialog,
    WelcomeDialog,
    check_local_path,
    looks_like_intel,
    read_source,
)
from emu32.gui.help_window import show_help
from emu32.gui.icons import icon
from emu32.gui.tools import show_tool
from emu32.session import Session

FILE_FILTER = "Assembly files (*.asm *.s *.inc);;All files (*)"
AUTOSAVE_SECONDS = 20


def _count(number: int, word: str) -> str:
    return f"{number:,} {word}{'' if number == 1 else 's'}"


EXAMPLE_GROUPS = (
    ("org32", "32-bit &classroom programs"),
    ("com", "&COM programs (8086 lab)"),
    ("exe", "&EXE programs"),
    ("flat", "32-bit &flat programs"),
)


@dataclass(frozen=True)
class Example:
    group: str
    path: Path
    description: str  # the file's first comment line
    level: str  # "Basic" or "Intermediate", from its "; Level:" line

    @property
    def title(self) -> str:
        return self.path.stem.replace("_", " ")

    @property
    def label(self) -> str:
        return f"{self.title}  ({self.level})"


def examples() -> list[Example]:
    """Bundled examples, with the primary classroom model first."""
    found = []
    for group, _title in EXAMPLE_GROUPS:
        folder = resources.files("emu32") / "examples" / group
        for entry in sorted(folder.iterdir(), key=lambda e: e.name):
            if not entry.name.endswith(".asm"):
                continue
            path = Path(str(entry))
            header = path.read_text(encoding="utf-8").splitlines()[:2]
            description = header[0].lstrip("; ").strip() if header else ""
            level = header[1].partition("Level:")[2].strip() if len(header) > 1 else ""
            found.append(Example(group, path, description, level or "Basic"))
    return found


def example_files() -> list[Path]:
    return [example.path for example in examples()]


class Document(CodeEditor):
    """One tab: the editor plus where the text lives and which syntax it uses."""

    def __init__(self, path: Path | None, intel: bool, title: str, parent=None) -> None:
        super().__init__(parent)
        self.path = path
        self.intel = intel
        self.title = title
        self.confirm_save_path = False

    def is_blank(self) -> bool:
        return not self.document().isModified() and not self.toPlainText()

    def display_name(self) -> str:
        return self.path.name if self.path else self.title


class EditorWindow(QMainWindow):
    def __init__(self, session: Session | None = None) -> None:
        super().__init__()
        self.session = session or Session()
        self.session.max_steps = settings.get_int("max_steps", self.session.max_steps)
        fade.reduce_motion = settings.get_bool("reduce_motion", False)
        self.font_size = settings.get_int("font_size", 11)
        self._untitled = 0
        self._recovery_blocked = False
        self.emulator = None
        self.resize(1100, 680)

        self.tabs = QTabWidget()
        self.tabs.setMovable(True)
        self.tabs.currentChanged.connect(self._current_changed)
        self.setCentralWidget(self.tabs)

        self.messages = QListWidget()
        self.messages.itemClicked.connect(self._message_clicked)
        self.messages.itemActivated.connect(self._message_clicked)
        dock = QDockWidget("Messages", self)
        dock.setObjectName("messages")
        dock.setWidget(self.messages)
        self.addDockWidget(Qt.BottomDockWidgetArea, dock)
        self.messages_dock = dock
        self.resizeDocks([dock], [110], Qt.Vertical)  # leave most of a small screen to code

        self.find_dialog = FindReplaceDialog(self)
        self.find_dialog.message.connect(lambda text: self.statusBar().showMessage(text, 5000))

        self._build_actions()
        self._build_menus()
        self._build_toolbar()
        self._build_status_bar()
        self.statusBar().showMessage("Ready")

        geometry = settings.settings().value("editor_geometry")
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)
        state = settings.settings().value("editor_state")
        if isinstance(state, QByteArray):
            self.restoreState(state)

        self.autosave_timer = QTimer(self)
        self.autosave_timer.timeout.connect(self.autosave)
        self.autosave_timer.start(AUTOSAVE_SECONDS * 1000)
        self._update_title()

    # Building the window

    def _action(self, text, slot, shortcut=None, icon_name=None, enabled=True) -> QAction:
        action = QAction(text, self)
        if icon_name:
            action.setIcon(icon(icon_name))
            action.setProperty("icon_name", icon_name)  # redrawn when the theme changes
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(lambda _=False: slot())
        action.setEnabled(enabled)
        return action

    def _build_actions(self) -> None:
        self.act = {
            "new": self._action("&New...", self.new_file_dialog, "Ctrl+N", "new"),
            "open": self._action("&Open...", self.open_dialog, "Ctrl+O", "open"),
            "save": self._action("&Save", self.save, "Ctrl+S", "save"),
            "save_as": self._action("Save &as...", self.save_as, "Ctrl+Shift+S"),
            "save_listing": self._action("Save &listing...", self.save_listing),
            "close": self._action("&Close tab", lambda: self.close_tab(self.current()), "Ctrl+W"),
            "exit": self._action("E&xit", self.close, "Ctrl+Q"),
            "undo": self._action("&Undo", lambda: self._edit("undo"), "Ctrl+Z"),
            "redo": self._action("&Redo", lambda: self._edit("redo"), "Ctrl+Y"),
            "cut": self._action("Cu&t", lambda: self._edit("cut"), "Ctrl+X"),
            "copy": self._action("&Copy", lambda: self._edit("copy"), "Ctrl+C"),
            "paste": self._action("&Paste", lambda: self._edit("paste"), "Ctrl+V"),
            "select_all": self._action("Select &all", lambda: self._edit("selectAll"), "Ctrl+A"),
            "find": self._action("&Find...", self.show_find, "Ctrl+F"),
            "replace": self._action("R&eplace...", self.show_find, "Ctrl+H"),
            "go_to_line": self._action("&Go to line...", self.go_to_line_dialog, "Ctrl+L"),
            "zoom_in": self._action("Zoom &in", lambda: self.zoom(1), "Ctrl++"),
            "zoom_out": self._action("Zoom &out", lambda: self.zoom(-1), "Ctrl+-"),
            "zoom_reset": self._action("&Normal size", lambda: self.zoom(0), "Ctrl+0"),
            "bookmark": self._action(
                "&Toggle bookmark", lambda: self._doc("toggle_bookmark"), "Ctrl+F2"
            ),
            "next_bookmark": self._action(
                "&Next bookmark", lambda: self._doc("next_bookmark"), "F2"
            ),
            "previous_bookmark": self._action(
                "&Previous bookmark", lambda: self._doc("next_bookmark", True), "Shift+F2"
            ),
            "clear_bookmarks": self._action(
                "&Clear bookmarks", lambda: self._doc("clear_bookmarks")
            ),
            "compile": self._action("&Compile", self.compile, "F5", "compile"),
            "breakpoint": self._action(
                "Toggle &breakpoint", lambda: self._doc("toggle_breakpoint"), "Ctrl+B"
            ),
            "emulate": self._action("&Emulate", self.emulate, "Ctrl+F5", "emulate"),
            "calculator": self._action(
                "&Calculator", lambda: show_tool(self, "calculator"), icon_name="calculator"
            ),
            "converter": self._action(
                "C&onverter", lambda: show_tool(self, "converter"), icon_name="converter"
            ),
            "ascii": self._action("&ASCII table", lambda: show_tool(self, "ascii")),
            "options": self._action("&Options...", self.options_dialog, icon_name="options"),
            "tutorial": self._action("&Quick start tutorial", self.show_quick_start, "F1", "help"),
            "reference": self._action("&Syntax reference", lambda: show_help(self, "syntax")),
            "instructions": self._action(
                "&Instruction reference", lambda: show_help(self, "instructions")
            ),
            "visual_studio": self._action(
                "Coming from &Visual Studio", lambda: show_help(self, "visual_studio")
            ),
            "classroom": self._action(
                "Writing classroom programs", lambda: show_help(self, "classroom")
            ),
            "welcome": self._action("&Welcome window", self.show_welcome),
            "about": self._action(f"&About {PRODUCT_NAME}", self.show_about, icon_name="about"),
        }
        self.act["zoom_in"].setShortcuts([QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")])
        intel = QAction("&Intel/NASM syntax", self)
        intel.setCheckable(True)
        intel.toggled.connect(self._set_intel)
        self.act["intel"] = intel

    def _build_menus(self) -> None:
        bar = self.menuBar()
        a = self.act
        file_menu = bar.addMenu("&File")
        file_menu.addActions([a["new"], a["open"]])
        self.recent_menu = file_menu.addMenu("&Recent files")
        self.examples_menu = file_menu.addMenu("E&xamples")
        file_menu.addSeparator()
        file_menu.addActions([a["save"], a["save_as"], a["save_listing"], a["close"]])
        file_menu.addSeparator()
        file_menu.addAction(a["exit"])
        edit = bar.addMenu("&Edit")
        edit.addActions([a["undo"], a["redo"]])
        edit.addSeparator()
        edit.addActions([a["cut"], a["copy"], a["paste"], a["select_all"]])
        edit.addSeparator()
        edit.addActions([a["find"], a["replace"], a["go_to_line"]])
        edit.addSeparator()
        edit.addActions([a["zoom_in"], a["zoom_out"], a["zoom_reset"]])
        bar.addMenu("&Bookmarks").addActions(
            [a["bookmark"], a["next_bookmark"], a["previous_bookmark"], a["clear_bookmarks"]]
        )
        bar.addMenu("&Assembler").addActions([a["compile"], a["intel"], a["breakpoint"]])
        bar.addMenu("E&mulator").addAction(a["emulate"])
        bar.addMenu("Ma&th").addActions([a["calculator"], a["converter"]])
        bar.addMenu("A&SCII codes").addAction(a["ascii"])
        help_menu = bar.addMenu("&Help")
        help_menu.addActions(
            [
                a["tutorial"],
                a["reference"],
                a["instructions"],
                a["visual_studio"],
                a["classroom"],
                a["welcome"],
            ]
        )
        help_menu.addSeparator()
        help_menu.addActions([a["options"], a["about"]])
        self._fill_recent_menu()
        menus = {group: self.examples_menu.addMenu(title) for group, title in EXAMPLE_GROUPS}
        for example in examples():
            action = self._action(example.label, lambda p=example.path: self.open_example(p))
            action.setToolTip(example.description)
            action.setStatusTip(example.description)
            menus[example.group].addAction(action)
        for menu in menus.values():
            menu.setToolTipsVisible(True)

    def _build_toolbar(self) -> None:
        bar = self.addToolBar("Main")
        bar.setObjectName("main_toolbar")
        bar.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        bar.setIconSize(QSize(28, 28))
        bar.setMovable(False)
        a = self.act
        bar.addActions([a["new"], a["open"]])
        examples = QToolButton()
        examples.setText("Examples")
        examples.setIcon(icon("examples"))
        examples.setProperty("icon_name", "examples")
        examples.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        examples.setMenu(self.examples_menu)
        examples.setPopupMode(QToolButton.InstantPopup)
        bar.addWidget(examples)
        save = QToolButton()
        save.setDefaultAction(a["save"])
        save.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        save_menu = QMenu(save)
        save_menu.addActions([a["save"], a["save_as"], a["save_listing"]])
        save.setMenu(save_menu)
        save.setPopupMode(QToolButton.MenuButtonPopup)
        bar.addWidget(save)
        bar.addSeparator()
        # Program model (spec 6): Auto follows the source; a choice here overrides it.
        self.model_box = QComboBox()
        self.model_box.setObjectName("model_box")
        for key, text in (
            ("", "Auto"),
            ("org32", "ORG 32-bit"),
            ("com", "COM"),
            ("exe", "EXE"),
            ("flat", "32-bit flat"),
        ):
            self.model_box.addItem(text, key)
        self.model_box.setToolTip(
            "Program model. Auto picks it from the source: org 100h is COM, "
            ".model small is EXE, .model flat or .386 is 32-bit flat."
        )
        self.model_box.currentIndexChanged.connect(self._model_changed)
        model = QWidget()
        column = QVBoxLayout(model)
        column.setContentsMargins(6, 0, 6, 0)
        column.addWidget(self.model_box)
        caption = QLabel("Model")
        caption.setAlignment(Qt.AlignCenter)
        column.addWidget(caption)
        bar.addWidget(model)
        bar.addActions([a["compile"], a["emulate"]])
        bar.addSeparator()
        bar.addActions([a["calculator"], a["converter"], a["options"], a["tutorial"], a["about"]])
        a["tutorial"].setIconText("Help")
        a["about"].setIconText("About")
        a["options"].setIconText("Options")

    # Documents

    def current(self) -> Document | None:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, Document) else None

    def documents(self) -> list[Document]:
        return [self.tabs.widget(i) for i in range(self.tabs.count())]

    def _doc(self, method: str, *args) -> None:
        doc = self.current()
        if doc is not None:
            getattr(doc, method)(*args)

    def _edit(self, method: str) -> None:
        self._doc(method)

    def add_document(
        self, text: str, path: Path | None = None, intel: bool = False, title: str | None = None
    ) -> Document:
        # A blank, unchanged start document gives way to the first real one.
        docs = self.documents()
        if len(docs) == 1 and docs[0].path is None and docs[0].is_blank():
            self.tabs.removeTab(0)
            docs[0].deleteLater()
        if title is None:
            self._untitled += 1
            title = f"untitled{self._untitled}.asm"
        doc = Document(path, intel, title)
        doc.setPlainText(text)
        doc.document().setModified(False)
        doc.zoom(self.font_size - doc.font().pointSize())
        doc.document().modificationChanged.connect(lambda _m, d=doc: self._update_tab(d))
        doc.cursorPositionChanged.connect(self._update_position)
        doc.textChanged.connect(lambda: self._model_timer.start(300))
        doc.textChanged.connect(lambda: self._set_build_status("Edited"))
        index = self.tabs.addTab(doc, doc.display_name())
        # A quiet close button that follows the theme, instead of the style's default.
        close = QToolButton()
        close.setIcon(icon("close"))
        close.setIconSize(QSize(14, 14))
        close.setAutoRaise(True)
        close.setToolTip("Close")
        close.setProperty("icon_name", "close")
        close.setObjectName("tab_close")
        close.clicked.connect(lambda _=False, d=doc: self.close_tab(d))
        self.tabs.tabBar().setTabButton(index, QTabBar.RightSide, close)
        self.tabs.setCurrentIndex(index)
        self._update_tab(doc)
        doc.setFocus()
        return doc

    def new_file_dialog(self) -> None:
        dialog = NewFileDialog(self)
        if dialog.exec():
            self.add_document(dialog.source(), intel=dialog.intel.isChecked())

    def open_dialog(self) -> None:
        start = str(self.current().path.parent) if self.current() and self.current().path else ""
        path, _ = QFileDialog.getOpenFileName(self, "Open", start, FILE_FILTER)
        if path:
            self.open_file(path)

    def open_file(self, path: str | Path) -> Document | None:
        path = Path(path).absolute()
        for doc in self.documents():
            if doc.path == path:
                self.tabs.setCurrentWidget(doc)
                return doc
        try:
            text, fell_back = read_source(path)
        except OSError as error:
            QMessageBox.warning(self, PRODUCT_NAME, f"Cannot open {path}:\n{error}")
            return None
        doc = self.add_document(text, path, looks_like_intel(text))
        if fell_back:
            self.statusBar().showMessage(
                f"{path.name} was not UTF-8; it was read as Windows-1252 and will be saved as UTF-8"
            )
        self._remember(path)
        return doc

    def open_example(self, path: Path) -> Document:
        text = path.read_text(encoding="utf-8")
        return self.add_document(text, intel=looks_like_intel(text), title=path.name)

    def save(self, doc: Document | None = None) -> bool:
        doc = doc or self.current()
        if doc is None:
            return False
        if doc.path is None or doc.confirm_save_path:
            return self.save_as(doc)
        return self._write(doc, doc.path)

    def save_as(self, doc: Document | None = None) -> bool:
        doc = doc or self.current()
        if doc is None:
            return False
        start = str(doc.path or Path.home() / doc.display_name())
        path, _ = QFileDialog.getSaveFileName(self, "Save as", start, FILE_FILTER)
        if not path:
            return False
        return self._write(doc, Path(path))

    def _write(self, doc: Document, path: Path) -> bool:
        try:
            path.write_text(doc.toPlainText(), encoding="utf-8")
        except OSError as error:
            QMessageBox.warning(self, PRODUCT_NAME, f"Cannot save {path}:\n{error.strerror}")
            return False
        doc.path = path.resolve()
        doc.confirm_save_path = False
        doc.document().setModified(False)
        self._update_tab(doc)
        self._remember(doc.path)
        self.statusBar().showMessage(f"Saved {doc.path}", 5000)
        return True

    def save_listing(self) -> None:
        doc = self.current()
        program = self.compile()
        if doc is None or program is None:
            return
        start = str((doc.path or Path.home() / doc.display_name()).with_suffix(".lst"))
        path, _ = QFileDialog.getSaveFileName(self, "Save listing", start, "Listing (*.lst)")
        if path:
            Path(path).write_text(program.listing(doc.toPlainText()), encoding="utf-8")
            self.statusBar().showMessage(f"Listing saved to {path}", 5000)

    def close_tab(self, doc: Document | None) -> bool:
        if doc is None or not self.maybe_save(doc):
            return False
        self.tabs.removeTab(self.tabs.indexOf(doc))
        doc.deleteLater()
        return True

    def maybe_save(self, doc: Document) -> bool:
        """Ask before losing changes. Returns False if the user cancels."""
        if not doc.document().isModified():
            return True
        self.tabs.setCurrentWidget(doc)
        answer = self.ask_unsaved(doc)
        if answer == QMessageBox.Save:
            return self.save(doc)
        return answer == QMessageBox.Discard

    def ask_unsaved(self, doc: Document) -> QMessageBox.StandardButton:
        return QMessageBox.question(
            self,
            "Unsaved changes",
            f"Save the changes to {doc.display_name()}?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )

    def _remember(self, path: Path) -> None:
        settings.add_recent_file(str(path))
        self._fill_recent_menu()

    def _fill_recent_menu(self) -> None:
        self.recent_menu.clear()
        files = settings.recent_files()
        for number, name in enumerate(files, start=1):
            self.recent_menu.addAction(
                self._action(f"&{number % 10} {name}", lambda n=name: self.open_file(n))
            )
        self.recent_menu.setEnabled(bool(files))

    def _update_tab(self, doc: Document) -> None:
        index = self.tabs.indexOf(doc)
        if index >= 0:
            star = "*" if doc.document().isModified() else ""
            self.tabs.setTabText(index, doc.display_name() + star)
            self.tabs.setTabToolTip(index, str(doc.path or doc.display_name()))
        self._update_title()

    def _current_changed(self, _index: int) -> None:
        doc = self.current()
        self.act["intel"].blockSignals(True)
        self.act["intel"].setChecked(bool(doc and doc.intel))
        self.act["intel"].blockSignals(False)
        self.find_dialog.editor = doc
        self._update_title()
        self._update_position()
        self._update_model_label()
        self.file_label.setText(doc.display_name() if doc else "")
        self._set_build_status("Ready")

    def _update_title(self) -> None:
        doc = self.current()
        self.setWindowTitle(
            f"{doc.display_name()} - {PRODUCT_NAME}" if doc else f"{PRODUCT_NAME} {__version__}"
        )

    def _set_intel(self, value: bool) -> None:
        if self.current():
            self.current().intel = value

    # Status bar and program model

    def _build_status_bar(self) -> None:
        """Permanent fields (spec 9.3): model, build status, line and column, file."""
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        self.creator_label = QLabel("Created by UaK")
        self.creator_label.setObjectName("muted")
        row.addWidget(self.creator_label)
        status_message = QLabel()
        status_message.setTextFormat(Qt.PlainText)
        status_message.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.statusBar().messageChanged.connect(status_message.setText)
        row.addWidget(status_message, 1)
        self.model_label = QLabel()
        self.build_label = QLabel("Ready")
        self.position_label = QLabel()
        self.file_label = QLabel()
        self.model_label.setToolTip("Program model of this file")
        for label in (self.model_label, self.build_label, self.position_label, self.file_label):
            label.setObjectName("muted")
            row.addWidget(label)
        self.statusBar().addPermanentWidget(holder, 1)
        self._model_timer = QTimer(self)
        self._model_timer.setSingleShot(True)
        self._model_timer.timeout.connect(self._update_model_label)

    def model_override(self):
        key = self.model_box.currentData()
        return MODELS[key] if key else None

    def _model_changed(self, _index: int) -> None:
        self.session.model_override = self.model_override()
        self._update_model_label()

    def _detected_model(self, doc: Document):
        return detect_model(clean(doc.toPlainText())[0], doc.intel)

    def _update_model_label(self) -> None:
        doc = self.current()
        if doc is None:
            self.model_label.setText("")
            return
        chosen = self.model_override()
        detected = self._detected_model(doc)
        if chosen is None:
            self.model_label.setText(f"{detected.label} (auto)")
        elif chosen is detected:
            self.model_label.setText(chosen.label)
        else:
            self.model_label.setText(f"{chosen.label} (source looks {detected.label})")

    def _update_position(self) -> None:
        doc = self.current()
        if doc is None:
            self.position_label.setText("")
            return
        cursor = doc.textCursor()
        self.position_label.setText(
            f"Ln {cursor.blockNumber() + 1}, Col {cursor.positionInBlock() + 1}"
        )

    def _set_build_status(self, text: str) -> None:
        self.build_label.setText(text)

    # Compile and emulate

    def compile(self) -> Program | None:
        doc = self.current()
        if doc is None:
            return None
        self.messages.clear()
        try:
            program = self.session.compile(doc.toPlainText(), doc.intel)
        except AssemblyError as error:
            for message in error.errors:
                item = QListWidgetItem(str(message))
                item.setData(Qt.UserRole, message.line)
                item.setData(Qt.UserRole + 1, message.column)
                self.messages.addItem(item)
            doc.set_error_lines({m.line for m in error.errors})
            count = len(error.errors)
            self.statusBar().showMessage(f"{count} error{'s' if count != 1 else ''}")
            self._set_build_status(f"Errors: {count}")
            self.messages_dock.show()
            if error.errors:
                first = error.errors[0]
                doc.go_to_line(first.line, column=first.column)
            return None
        doc.set_error_lines(set())
        code_size, data_size = len(program.code), len(program.data)
        if program.mode.inline_image:  # data sits inside the image; count it as data
            data_size = sum(size for _address, size in program.data_spans.values())
            code_size -= data_size
        summary = (
            f"Compiled {doc.display_name()} ({program.mode.label}): {_count(code_size, 'byte')} "
            f"of code, {_count(data_size, 'byte')} of data, "
            f"{_count(program.instruction_count, 'instruction')}"
        )
        self.messages.addItem(summary)
        chosen = self.model_override()
        detected = self._detected_model(doc)
        if chosen is not None and chosen is not detected:
            self.messages.addItem(
                f"warning: the source looks like a {detected.label} program; it was compiled "
                f"as {chosen.label} because the Model box says so"
            )
        for warning in program.warnings:
            item = QListWidgetItem(f"warning: {warning}")
            item.setData(Qt.UserRole, warning.line)
            self.messages.addItem(item)
        self.statusBar().showMessage(summary)
        self._set_build_status("Compiled")
        return program

    def _message_clicked(self, item: QListWidgetItem) -> None:
        line = item.data(Qt.UserRole)
        if line and self.current():
            self.current().go_to_line(int(line), column=item.data(Qt.UserRole + 1))

    def emulate(self) -> None:
        if self.compile() is not None:
            self.open_emulator(self.current())

    def open_emulator(self, doc: Document) -> None:
        """Load the tab's program into the emulator window, with the tab's breakpoints.
        Reload in the emulator window takes the tab's current text."""
        if self.emulator is None:
            from emu32.gui.emulator_window import EmulatorWindow

            self.emulator = EmulatorWindow()
        self.emulator.file_path = None
        self.emulator.source_provider = lambda d=doc: d.toPlainText()
        loaded = self.emulator.load_source(
            doc.toPlainText(),
            doc.intel,
            doc.breakpoint_lines(),
            doc.display_name(),
            model=self.model_override(),
        )
        if loaded:
            self.emulator.show()
            self.emulator.raise_()
            self.emulator.activateWindow()

    # Other commands

    def show_find(self) -> None:
        self.find_dialog.editor = self.current()
        selected = self.current().textCursor().selectedText() if self.current() else ""
        if selected:
            self.find_dialog.find_text.setText(selected)
        self.find_dialog.show()
        self.find_dialog.raise_()
        self.find_dialog.find_text.setFocus()

    def go_to_line_dialog(self) -> None:
        doc = self.current()
        if doc is None:
            return
        line, ok = QInputDialog.getInt(
            self, "Go to line", "Line:", doc.current_line(), 1, doc.blockCount()
        )
        if ok:
            doc.go_to_line(line)

    def zoom(self, steps: int) -> None:
        self.font_size = 11 if steps == 0 else min(48, max(6, self.font_size + steps))
        for doc in self.documents():
            doc.zoom(self.font_size - doc.font().pointSize())
        settings.put("font_size", self.font_size)

    def options_dialog(self) -> None:
        dialog = OptionsDialog(
            settings.get_str("theme", theme.DEFAULT_THEME),
            self.font_size,
            settings.get_bool("show_welcome", True),
            self.session.max_steps,
            self,
            reduce_motion=fade.reduce_motion,
        )
        if not dialog.exec():
            return
        fade.reduce_motion = dialog.reduce_motion.isChecked()
        settings.put("reduce_motion", fade.reduce_motion)
        name = dialog.theme.currentData()
        settings.put("theme", name)
        settings.put("show_welcome", dialog.show_welcome.isChecked())
        settings.put("max_steps", dialog.max_steps.value())
        self.session.max_steps = dialog.max_steps.value()
        self.switch_theme(name)
        self.zoom(dialog.font_size.value() - self.font_size)

    def switch_theme(self, name: str) -> None:
        """Change the theme while the window is open; colors drawn in code follow too."""
        theme.apply(name)
        for doc in self.documents():
            doc.refresh_theme()
        for item in [*self.act.values(), *self.findChildren(QToolButton)]:
            if item.property("icon_name"):
                item.setIcon(icon(item.property("icon_name")))
        if self.emulator is not None:
            self.emulator.source.refresh_theme()
            self.emulator.refresh_icons()
            self.emulator.refresh()

    def show_welcome(self) -> None:
        dialog = WelcomeDialog(
            settings.recent_files(), settings.get_bool("show_welcome", True), self
        )
        dialog.exec()
        settings.put("show_welcome", dialog.show_at_start.isChecked())
        self.handle_welcome_choice(dialog.choice)

    def handle_welcome_choice(self, choice: str | None) -> None:
        if choice == "new":
            self.new_file_dialog()
        elif choice == "examples":
            found = examples()
            group_names = {"com": "COM", "exe": "EXE", "flat": "32-bit"}
            names = [f"{group_names[e.group]}: {e.label} - {e.description}" for e in found]
            name, ok = QInputDialog.getItem(self, "Code examples", "Example:", names, 0, False)
            if ok:
                self.open_example(found[names.index(name)].path)
        elif choice == "tutorial":
            self.show_quick_start()
        elif choice:
            self.open_file(choice)

    def show_quick_start(self) -> None:
        show_help(self, "quickstart")

    def show_about(self) -> None:
        AboutDialog(self).exec()

    # Autosave and closing

    @staticmethod
    def autosave_dir() -> Path:
        return settings.app_data_dir() / "autosave"

    def autosave(self) -> None:
        """Keep a copy of every changed tab, so work survives a crash or forced close."""
        if self._recovery_blocked:
            return
        folder = self.autosave_dir()
        try:
            check_local_path(folder.parent)
            folder.mkdir(exist_ok=True)
            check_local_path(folder)
            self._write_recovery(folder)
        except OSError as error:
            self.statusBar().showMessage(f"Cannot autosave: {error}", 5000)

    @staticmethod
    def _replace_recovery_file(path: Path, text: str) -> None:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
            temp = Path(file.name)
            try:
                file.write(text)
                file.close()
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)

    def _write_recovery(self, folder: Path) -> None:
        entries = []
        for number, doc in enumerate(self.documents()):
            if not doc.document().isModified():
                continue
            name = f"{number}.asm"
            self._replace_recovery_file(folder / name, doc.toPlainText())
            entries.append(
                {
                    "file": name,
                    "path": str(doc.path or ""),
                    "title": doc.display_name(),
                    "intel": doc.intel,
                }
            )
        for old in folder.glob("*.asm"):
            if re.fullmatch(r"[0-9]+\.asm", old.name) and old.name not in {
                e["file"] for e in entries
            }:
                old.unlink()
        self._replace_recovery_file(folder / "index.json", json.dumps(entries))

    def clear_autosave(self) -> None:
        if self._recovery_blocked:
            return
        folder = self.autosave_dir()
        try:
            check_local_path(folder)
            for item in folder.iterdir():
                if item.name == "index.json" or re.fullmatch(r"[0-9]+\.asm", item.name):
                    item.unlink()
        except FileNotFoundError:
            pass
        except OSError as error:
            self.statusBar().showMessage(f"Cannot clear autosave: {error}", 5000)

    def restore_autosave(self) -> int:
        """Offer to reopen tabs saved by autosave. Returns how many were restored."""
        index = self.autosave_dir() / "index.json"
        try:
            entries = json.loads(read_source(index)[0])
        except FileNotFoundError:
            return 0
        except (OSError, ValueError):
            self._archive_recovery(index.parent)
            return 0
        if not isinstance(entries, list):
            self._archive_recovery(index.parent)
            return 0
        recovered = []
        seen = set()
        total = 0
        for entry in entries:
            if not (
                isinstance(entry, dict)
                and all(isinstance(entry.get(key), str) for key in ("file", "path", "title"))
                and isinstance(entry.get("intel"), bool)
                and re.fullmatch(r"[0-9]+\.asm", entry["file"])
            ):
                continue
            if entry["file"] in seen or len(seen) >= 100:
                continue
            seen.add(entry["file"])
            try:
                text, _ = read_source(index.parent / entry["file"])
            except OSError:
                continue
            total += len(text)
            if total > 8 * 1024 * 1024:
                break
            path = Path(entry["path"])
            if (
                not path.is_absolute()
                or ".." in path.parts
                or path.drive.startswith("\\\\")
                or ":" in path.name
            ):
                path = None
            recovered.append((text, path, entry["intel"], entry["title"]))
        partial = len(recovered) != len(entries)
        if partial and not self._archive_recovery(index.parent):
            return 0
        if not recovered or not self.ask_restore(len(recovered)):
            if not partial:
                self.clear_autosave()
            return 0
        for text, path, intel, title in recovered:
            doc = self.add_document(text, path, intel, title=title)
            # Recovery can suggest a location, but cannot authorize writes there.
            doc.confirm_save_path = True
            doc.document().setModified(True)
        self.clear_autosave()
        self.autosave()
        return len(recovered)

    def _archive_recovery(self, folder: Path) -> bool:
        """Keep backups that could not be loaded instead of overwriting them on autosave."""
        try:
            check_local_path(folder)
            archive = Path(mkdtemp(prefix="recovery-", dir=folder.parent)) / folder.name
            folder.replace(archive)
        except OSError as error:
            self._recovery_blocked = True
            self.autosave_timer.stop()
            self.statusBar().showMessage(f"Cannot preserve old recovery files: {error}")
            return False
        self.statusBar().showMessage(f"Some recovery files were preserved in {archive}")
        return True

    def ask_restore(self, count: int) -> bool:
        answer = QMessageBox.question(
            self,
            "Restore work",
            f"{PRODUCT_NAME} did not close normally. Restore {count} unsaved file(s)?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        return answer == QMessageBox.Yes

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        for doc in self.documents():
            if not self.maybe_save(doc):
                event.ignore()
                return
        self.autosave_timer.stop()
        self.clear_autosave()
        if self.emulator is not None:
            self.emulator.close()
            self.emulator.shutdown()
        settings.put("editor_geometry", self.saveGeometry())
        settings.put("editor_state", self.saveState())
        event.accept()
