"""Welcome, new file, find and replace, options and about dialogs."""

from __future__ import annotations

import platform
import re
import stat
import sys
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QTextDocument
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFontDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from emu32 import PRODUCT_NAME, __version__
from emu32.gui import settings, theme
from emu32.gui.logo import app_icon
from emu32.gui.panels import fixed_font
from emu32.gui.templates import TEMPLATES
from emu32.gui.theme import CHOICES
from emu32.gui.theme.tokens import TYPE_SCALE

REPOSITORY = "https://github.com/hani-k07/emu32"
AUTHOR = "Kareemullah and Umar"
LICENSE_TEXT = "Free software under the GNU General Public License, version 2 or later."
MAX_SOURCE_BYTES = 2 * 1024 * 1024


class WelcomeDialog(QDialog):
    """Start screen. `choice` is "new", "examples", "tutorial" or a recent file path."""

    def __init__(self, recent: list[str], show_at_start: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"Welcome to {PRODUCT_NAME}")
        self.choice: str | None = None
        grid = QGridLayout()
        for index, (key, label) in enumerate(
            (
                ("new", "&New"),
                ("examples", "Code &examples"),
                ("tutorial", "&Quick start tutorial"),
                ("recent", "&Recent files"),
            )
        ):
            button = QPushButton(label)
            button.setMinimumSize(200, 64)
            button.setObjectName(key)
            button.clicked.connect(lambda _=False, k=key: self._pick(k))
            grid.addWidget(button, index // 2, index % 2)
        self.recent_list = QListWidget()
        self.recent_list.addItems(recent)
        self.recent_list.setVisible(False)
        self.recent_list.itemActivated.connect(lambda item: self._finish(item.text()))
        self.show_at_start = QCheckBox("Show this window at start")
        self.show_at_start.setChecked(show_at_start)
        about = QLabel(f"{PRODUCT_NAME} {__version__}. {LICENSE_TEXT}<br>{REPOSITORY}")
        about.setTextInteractionFlags(Qt.TextSelectableByMouse)
        about.setWordWrap(True)
        close = QDialogButtonBox(QDialogButtonBox.Close)
        close.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(grid)
        layout.addWidget(self.recent_list)
        layout.addWidget(self.show_at_start)
        layout.addWidget(about)
        layout.addWidget(close)

    def _pick(self, key: str) -> None:
        if key == "recent":
            self.recent_list.setVisible(not self.recent_list.isVisible())
            if self.recent_list.count() == 0:
                self.recent_list.addItem("(no recent files)")
                self.recent_list.item(0).setFlags(Qt.NoItemFlags)
            return
        self._finish(key)

    def _finish(self, choice: str) -> None:
        self.choice = choice
        self.accept()


class NewFileDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("New file")
        self.group = QButtonGroup(self)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Start from:"))
        for key, label, note in (
            (
                "org32",
                "32-bit &classroom program",
                "ORG 100h, 32-bit registers, RET, and inline data. The default.",
            ),
            (
                "org16",
                "16-bit &classroom program",
                "ORG 100h, 16-bit registers, RET, and inline data.",
            ),
        ):
            radio = QRadioButton(label)
            radio.setObjectName(key)
            radio.setToolTip(note)
            self.group.addButton(radio)
            layout.addWidget(radio)
            hint = QLabel(note)
            hint.setObjectName("muted")
            hint.setContentsMargins(24, 0, 0, 4)
            layout.addWidget(hint)
        self.group.buttons()[0].setChecked(True)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def template_key(self) -> str:
        return self.group.checkedButton().objectName()

    def source(self) -> str:
        return TEMPLATES[(self.template_key(), False)]


class FindReplaceDialog(QDialog):
    """Non-modal find and replace over one QPlainTextEdit at a time."""

    message = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Find and replace")
        self.editor: QPlainTextEdit | None = None
        self.find_text = QLineEdit()
        self.replace_text = QLineEdit()
        self.case = QCheckBox("&Match case")
        form = QFormLayout()
        form.addRow("&Find:", self.find_text)
        form.addRow("Re&place with:", self.replace_text)
        form.addRow(self.case)
        row = QHBoxLayout()
        for label, slot in (
            ("Find &next", self.find_next),
            ("&Replace", self.replace),
            ("Replace &all", self.replace_all),
        ):
            button = QPushButton(label)
            button.clicked.connect(slot)
            row.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(row)
        self.find_text.returnPressed.connect(self.find_next)

    def _flags(self) -> QTextDocument.FindFlag:
        return (
            QTextDocument.FindCaseSensitively
            if self.case.isChecked()
            else QTextDocument.FindFlag(0)
        )

    def find_next(self) -> bool:
        if self.editor is None or not self.find_text.text():
            return False
        if self.editor.find(self.find_text.text(), self._flags()):
            return True
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.Start)
        self.editor.setTextCursor(cursor)
        found = self.editor.find(self.find_text.text(), self._flags())
        if not found:
            self.message.emit(f"'{self.find_text.text()}' was not found")
        return found

    def _selection_matches(self) -> bool:
        selected = self.editor.textCursor().selectedText()
        wanted = self.find_text.text()
        return selected == wanted if self.case.isChecked() else selected.lower() == wanted.lower()

    def replace(self) -> None:
        if self.editor is None:
            return
        if self._selection_matches():
            self.editor.textCursor().insertText(self.replace_text.text())
        self.find_next()

    def replace_all(self) -> int:
        if self.editor is None or not self.find_text.text():
            return 0
        cursor = self.editor.textCursor()
        cursor.beginEditBlock()  # one undo step for the whole replace
        cursor.movePosition(cursor.MoveOperation.Start)
        self.editor.setTextCursor(cursor)
        count = 0
        while self.editor.find(self.find_text.text(), self._flags()):
            self.editor.textCursor().insertText(self.replace_text.text())
            count += 1
        cursor.endEditBlock()
        self.message.emit(f"{count} replaced")
        return count


class OptionsDialog(QDialog):
    def __init__(
        self,
        theme: str,
        font_size: int,
        show_welcome: bool,
        max_steps: int,
        parent: QWidget | None = None,
        reduce_motion: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Options")
        self.resize(720, 610)
        self._keywords = {}
        for name in (
            "instructions",
            "registers",
            "number",
            "string",
            "comment",
            "directive",
            "routines",
        ):
            self._keywords[name] = {
                "fg": settings.get_str(f"syntax/{name}/fg", ""),
                "bg": settings.get_str(f"syntax/{name}/bg", ""),
                "style": settings.get_str(f"syntax/{name}/style", "Default"),
            }
        self._backgrounds = {
            name: settings.get_str(f"background/{name}", "")
            for name in ("Source editor", "Screen", "Output")
        }
        self.editor_font = fixed_font()
        saved_font = settings.get_str("editor_font", "")
        if saved_font:
            self.editor_font.fromString(saved_font)

        content = QWidget()
        groups = QVBoxLayout(content)
        groups.setContentsMargins(12, 12, 12, 12)
        groups.setSpacing(12)

        behavior = QGroupBox("Editor behavior")
        behavior_form = QFormLayout(behavior)
        self.auto_indent = QComboBox()
        self.auto_indent.addItems(["Off", "Follow previous line", "Indent after label"])
        self.auto_indent.setCurrentText(settings.get_str("auto_indent", "Follow previous line"))
        self.confine_caret = QCheckBox("Confine caret to text")
        self.confine_caret.setChecked(settings.get_bool("confine_caret", True))
        self.normalize_keywords = QCheckBox("Normalize keyword case while typing")
        self.normalize_keywords.setChecked(settings.get_bool("normalize_keywords", False))
        self.thumb_line_numbers = QCheckBox("Show line numbers while dragging scroll thumb")
        self.thumb_line_numbers.setChecked(settings.get_bool("thumb_line_numbers", True))
        behavior_form.addRow("Auto-indent mode:", self.auto_indent)
        for control in (self.confine_caret, self.normalize_keywords, self.thumb_line_numbers):
            behavior_form.addRow(control)
        groups.addWidget(behavior)

        keywords = QGroupBox("Keywords and syntax colors")
        keywords_form = QFormLayout(keywords)
        self.keyword_category = QComboBox()
        self.keyword_category.addItems(list(self._keywords))
        self.keyword_foreground = QLineEdit()
        self.keyword_background = QLineEdit()
        self.keyword_style = QComboBox()
        self.keyword_style.addItems(["Default", "Normal", "Bold", "Italic", "Bold italic"])
        keywords_form.addRow("Item:", self.keyword_category)
        keywords_form.addRow("Foreground color:", self._color_row(self.keyword_foreground))
        keywords_form.addRow("Background color:", self._color_row(self.keyword_background))
        keywords_form.addRow("Font style:", self.keyword_style)
        self.keyword_category.currentTextChanged.connect(self._load_keyword)
        self._load_keyword(self.keyword_category.currentText())
        groups.addWidget(keywords)

        fonts = QGroupBox("Fonts and colors")
        fonts_form = QFormLayout(fonts)
        self.control = QComboBox()
        self.control.addItems(list(self._backgrounds))
        self.control_background = QLineEdit()
        self.font_button = QPushButton("Set font…")
        self.font_button.clicked.connect(self._choose_font)
        self.font_name = QLabel(self.editor_font.family() or "System monospace")
        fonts_form.addRow("Control:", self.control)
        fonts_form.addRow("Background color:", self._color_row(self.control_background))
        font_row = QWidget()
        font_layout = QHBoxLayout(font_row)
        font_layout.setContentsMargins(0, 0, 0, 0)
        font_layout.addWidget(self.font_button)
        font_layout.addWidget(self.font_name, 1)
        fonts_form.addRow("Source code font:", font_row)
        self.control.currentTextChanged.connect(self._load_control)
        self._load_control(self.control.currentText())
        groups.addWidget(fonts)

        tabs = QGroupBox("Tabs")
        tabs_form = QFormLayout(tabs)
        self.tab_size = QSpinBox()
        self.tab_size.setRange(1, 16)
        self.tab_size.setValue(settings.get_int("tab_size", 8))
        self.tabs_to_spaces = QCheckBox("Convert tabs to spaces while typing")
        self.tabs_to_spaces.setChecked(settings.get_bool("tabs_to_spaces", True))
        tabs_form.addRow("Tab size:", self.tab_size)
        tabs_form.addRow(self.tabs_to_spaces)
        groups.addWidget(tabs)

        numbers = QGroupBox("Line numbers")
        numbers_form = QFormLayout(numbers)
        self.line_style = QComboBox()
        self.line_style.addItems(["Decimal", "Hexadecimal"])
        self.line_style.setCurrentText(settings.get_str("line_style", "Decimal"))
        self.line_start = QSpinBox()
        self.line_start.setRange(0, 1000000)
        self.line_start.setValue(settings.get_int("line_start", 1))
        numbers_form.addRow("Style:", self.line_style)
        numbers_form.addRow("Start at:", self.line_start)
        groups.addWidget(numbers)

        association = QGroupBox("File associations")
        association_row = QHBoxLayout(association)
        self.associate_files = QPushButton("Associate .asm and .inc files")
        self.associate_files.setEnabled(sys.platform == "win32")
        if sys.platform != "win32":
            self.associate_files.setToolTip("File association is available in the Windows build")
        self.associate_files.clicked.connect(self._associate_files)
        association_row.addWidget(self.associate_files)
        association_row.addStretch(1)
        groups.addWidget(association)

        application = QGroupBox("Application")
        form = QFormLayout(application)
        self.theme = QComboBox()
        for key, label in CHOICES:
            self.theme.addItem(label, key)
        self.theme.setCurrentIndex(max(self.theme.findData(theme), 0))
        self.font_size = QSpinBox()
        self.font_size.setRange(6, 48)
        self.font_size.setValue(font_size)
        self.show_welcome = QCheckBox("Show the welcome window at start")
        self.show_welcome.setChecked(show_welcome)
        self.max_steps = QSpinBox()
        self.max_steps.setRange(1000, 1_000_000_000)
        self.max_steps.setSingleStep(100_000)
        self.max_steps.setValue(max_steps)
        form.addRow("&Theme:", self.theme)
        form.addRow("Editor &font size:", self.font_size)
        form.addRow("&Step limit for Run:", self.max_steps)
        form.addRow(self.show_welcome)
        self.reduce_motion = QCheckBox("Reduce &motion: changed values stay highlighted")
        self.reduce_motion.setToolTip(
            "Without this, the highlight of a value changed by the last step fades out; "
            "the * marker stays either way."
        )
        self.reduce_motion.setChecked(reduce_motion)
        form.addRow(self.reduce_motion)
        groups.addWidget(application)
        groups.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        buttons = QDialogButtonBox(QDialogButtonBox.Close | QDialogButtonBox.Reset)
        buttons.button(QDialogButtonBox.Close).clicked.connect(self.accept)
        buttons.button(QDialogButtonBox.Reset).clicked.connect(self.reset_all)
        layout = QVBoxLayout(self)
        layout.addWidget(scroll)
        layout.addWidget(buttons)

    def _color_row(self, field: QLineEdit) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        button = QPushButton("Choose…")
        button.clicked.connect(lambda: self._choose_color(field))
        layout.addWidget(field, 1)
        layout.addWidget(button)
        return row

    def _choose_color(self, field: QLineEdit) -> None:
        color = QColorDialog.getColor(QColor(field.text()), self, "Choose color")
        if color.isValid():
            field.setText(color.name())

    def _choose_font(self) -> None:
        font, chosen = QFontDialog.getFont(
            self.editor_font, self, "Source code font", QFontDialog.MonospacedFonts
        )
        if chosen:
            self.editor_font = font
            self.font_name.setText(font.family())
            self.font_size.setValue(font.pointSize())

    def _load_keyword(self, name: str) -> None:
        previous = getattr(self, "_current_keyword", None)
        if previous:
            self._keywords[previous] = {
                "fg": self.keyword_foreground.text().strip(),
                "bg": self.keyword_background.text().strip(),
                "style": self.keyword_style.currentText(),
            }
        values = self._keywords[name]
        self.keyword_foreground.setText(values["fg"])
        self.keyword_background.setText(values["bg"])
        self.keyword_style.setCurrentText(values["style"])
        self._current_keyword = name

    def _load_control(self, name: str) -> None:
        previous = getattr(self, "_current_control", None)
        if previous:
            self._backgrounds[previous] = self.control_background.text().strip()
        self.control_background.setText(self._backgrounds[name])
        self._current_control = name

    def values(self) -> dict[str, object]:
        self._load_keyword(self.keyword_category.currentText())
        self._load_control(self.control.currentText())
        values: dict[str, object] = {
            "auto_indent": self.auto_indent.currentText(),
            "confine_caret": self.confine_caret.isChecked(),
            "normalize_keywords": self.normalize_keywords.isChecked(),
            "thumb_line_numbers": self.thumb_line_numbers.isChecked(),
            "tab_size": self.tab_size.value(),
            "tabs_to_spaces": self.tabs_to_spaces.isChecked(),
            "line_style": self.line_style.currentText(),
            "line_start": self.line_start.value(),
            "editor_font": self.editor_font.toString(),
        }
        for name, fields in self._keywords.items():
            for key, value in fields.items():
                values[f"syntax/{name}/{key}"] = value
        for name, value in self._backgrounds.items():
            values[f"background/{name}"] = value
        return values

    def accept(self) -> None:
        values = self.values()
        for key, value in values.items():
            is_color = key.startswith("background/") or (
                key.startswith("syntax/") and key.rsplit("/", 1)[-1] in {"fg", "bg"}
            )
            if is_color:
                if value and not QColor(str(value)).isValid():
                    QMessageBox.warning(
                        self, "Invalid color", f"'{value}' is not a color for {key}"
                    )
                    return
        super().accept()

    def reset_all(self) -> None:
        self.auto_indent.setCurrentText("Follow previous line")
        self.confine_caret.setChecked(True)
        self.normalize_keywords.setChecked(False)
        self.thumb_line_numbers.setChecked(True)
        self.tab_size.setValue(8)
        self.tabs_to_spaces.setChecked(True)
        self.line_style.setCurrentText("Decimal")
        self.line_start.setValue(1)
        self._keywords = {name: {"fg": "", "bg": "", "style": "Default"} for name in self._keywords}
        self._backgrounds = {name: "" for name in self._backgrounds}
        self._current_keyword = None
        self._current_control = None
        self._load_keyword(self.keyword_category.currentText())
        self._load_control(self.control.currentText())
        self.editor_font = fixed_font()
        self.font_name.setText("System monospace")
        self.theme.setCurrentIndex(max(self.theme.findData(theme.DEFAULT_THEME), 0))
        self.font_size.setValue(11)
        self.show_welcome.setChecked(True)
        self.max_steps.setValue(100_000_000)
        self.reduce_motion.setChecked(False)

    def _associate_files(self) -> None:
        if sys.platform != "win32":
            return
        try:
            import winreg

            command = (
                f'"{sys.executable}" "%1"'
                if getattr(sys, "frozen", False)
                else f'"{sys.executable}" -m emu32 "%1"'
            )
            root = r"Software\Classes"
            for extension in (".asm", ".inc"):
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, root + "\\" + extension) as key:
                    winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "emu32.source")
            with winreg.CreateKey(
                winreg.HKEY_CURRENT_USER, root + r"\emu32.source\shell\open\command"
            ) as key:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, command)
        except OSError as error:
            QMessageBox.warning(self, "File association", f"Could not associate files: {error}")
            return
        QMessageBox.information(self, "File association", ".asm and .inc files now open in emu32")


def component_versions() -> list[tuple[str, str, str]]:
    """(name, version, license) for each engine and library inside emu32."""

    def version(module: str) -> str:
        try:
            return str(__import__(module).__version__)
        except Exception:  # noqa: BLE001 - a missing version must never stop the dialog
            return ""

    return [
        ("Unicorn (emulator)", version("unicorn"), "GPL-2.0"),
        ("Keystone (assembler)", version("keystone"), "GPL-2.0"),
        ("Capstone (disassembler)", version("capstone"), "BSD-3-Clause"),
        ("Qt for Python", version("PySide6"), "LGPL-3.0 / GPL"),
        ("Python", platform.python_version(), "PSF-2.0"),
    ]


class AboutDialog(QDialog):
    """Name and version, the license, the parts emu32 is built from, and where to find it."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"About {PRODUCT_NAME}")
        logo = QLabel()
        logo.setObjectName("logo")
        logo.setPixmap(app_icon().pixmap(72, 72))
        name = QLabel(PRODUCT_NAME)
        font = name.font()
        font.setPointSize(TYPE_SCALE[-1] + 8)
        font.setBold(True)
        name.setFont(font)
        version = QLabel(f"version {__version__}")
        version.setFont(fixed_font())
        subtitle = QLabel("32-bit x86 assembly learning tool")
        for label in (logo, name, version, subtitle):
            label.setAlignment(Qt.AlignCenter)

        license_box = QGroupBox("License")
        license_text = QLabel(
            f"{LICENSE_TEXT}<br>Use, copy, change and share it freely. "
            "No registration or internet connection is needed."
        )
        license_text.setWordWrap(True)
        license_text.setAlignment(Qt.AlignCenter)
        QVBoxLayout(license_box).addWidget(license_text)

        built_box = QGroupBox("Built with")
        grid = QGridLayout(built_box)
        grid.setHorizontalSpacing(16)
        for row, (part, ver, lic) in enumerate(component_versions()):
            cells = [QLabel(part), QLabel(ver), QLabel(lic)]
            cells[1].setFont(fixed_font())
            cells[2].setObjectName("muted")
            for column, cell in enumerate(cells):
                grid.addWidget(cell, row, column)
        notices = QLabel("Full license texts: THIRD_PARTY_NOTICES.md, in the program folder.")
        notices.setObjectName("muted")
        notices.setWordWrap(True)
        grid.addWidget(notices, len(component_versions()), 0, 1, 3)

        copyright_ = QLabel(f"Created by {AUTHOR}<br>{PRODUCT_NAME} is an independent project.")
        copyright_.setAlignment(Qt.AlignCenter)
        copyright_.setWordWrap(True)
        link = QLabel(REPOSITORY)
        link.setTextInteractionFlags(Qt.TextSelectableByMouse)
        link.setAlignment(Qt.AlignCenter)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok)
        buttons.accepted.connect(self.accept)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(8)
        for widget in (logo, name, version, subtitle):
            layout.addWidget(widget)
        layout.addSpacing(8)
        layout.addWidget(license_box)
        layout.addWidget(built_box)
        layout.addWidget(copyright_)
        layout.addWidget(link)
        layout.addWidget(buttons)
        # A minimum, not a fixed width: a wider system font must not cut the text off.
        self.setMinimumWidth(480)
        # Wrapped text needs more height at this width than the default size hint gives.
        self.resize(480, max(self.sizeHint().height(), layout.totalHeightForWidth(480)))


def check_local_path(path: Path) -> int:
    """Reject links and Windows reparse points on the path to a selected file."""
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise OSError(f"linked paths are not supported: {part}")
    return info.st_mode


def read_source(path: str | Path) -> tuple[str, bool]:
    """Read a source file as UTF-8. Returns (text, fell_back): files that are not valid
    UTF-8 are read as Windows-1252 so old course files still open."""
    path = Path(path).absolute()
    if ".." in path.parts or path.drive.startswith("\\\\") or ":" in path.name:
        raise OSError("select a local file without parent-directory components")
    if not stat.S_ISREG(check_local_path(path)):
        raise OSError(f"not a regular file: {path}")
    with path.open("rb") as file:
        data = file.read(MAX_SOURCE_BYTES + 1)
    if len(data) > MAX_SOURCE_BYTES:
        raise OSError(f"source files are limited to {MAX_SOURCE_BYTES:,} bytes")
    if b"\x00" in data:
        raise OSError("expected assembly source text, not a binary file")
    try:
        return data.decode("utf-8-sig"), False
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace"), True


_INTEL_HINT = re.compile(r"^\s*section\s+\.", re.MULTILINE | re.IGNORECASE)


def looks_like_intel(text: str) -> bool:
    """Guess Intel/NASM syntax from a `section .text` style line."""
    return bool(_INTEL_HINT.search(text))
