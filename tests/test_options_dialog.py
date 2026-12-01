"""Options controls persist and affect the editor and output panels."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QMessageBox

from emu32.gui import dialogs, settings
from emu32.gui.dialogs import OptionsDialog
from emu32.gui.editor_window import EditorWindow
from emu32.gui.panels import ScreenPanel


def test_options_groups_persist_and_change_editor(qtbot, monkeypatch):
    window = EditorWindow()
    monkeypatch.setattr(window, "ask_unsaved", lambda _doc: QMessageBox.Discard)
    qtbot.addWidget(window)
    window.show()
    doc = window.add_document("org 100h\nret\n")

    def choose(dialog):
        dialog.auto_indent.setCurrentText("Indent after label")
        dialog.normalize_keywords.setChecked(True)
        dialog.tab_size.setValue(4)
        dialog.font_size.setValue(17)
        dialog.tabs_to_spaces.setChecked(True)
        dialog.line_style.setCurrentText("Hexadecimal")
        dialog.line_start.setValue(16)
        dialog.keyword_foreground.setText("#8844aa")
        dialog.keyword_style.setCurrentText("Bold italic")
        dialog.keyword_category.setCurrentText("registers")
        dialog.control_background.setText("#fff7df")
        dialog.control.setCurrentText("Output")
        dialog.control_background.setText("#f5f5ff")
        assert dialog.values()["syntax/instructions/fg"] == "#8844aa"
        return 1

    monkeypatch.setattr(OptionsDialog, "exec", choose)
    window.options_dialog()
    assert window.font_size == 17
    assert settings.get_int("tab_size", 8) == 4
    assert doc.tab_size == 4
    assert doc.font().pointSize() == 17
    assert doc.line_style == "Hexadecimal"
    assert doc.line_start == 16
    assert settings.get_str("syntax/instructions/fg", "") == "#8844aa"
    assert doc.highlighter.formats["instructions"].foreground().color().name() == "#8844aa"
    assert doc.highlighter.formats["instructions"].fontItalic()
    assert "#fff7df" in doc.styleSheet()

    doc.setPlainText("org 100h\nlabel:")
    cursor = doc.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    doc.setTextCursor(cursor)
    qtbot.keyPress(doc, Qt.Key_Return)
    assert doc.toPlainText().endswith("label:\n    ")
    qtbot.keyPress(doc, Qt.Key_Tab)
    assert doc.toPlainText().endswith("label:\n        ")
    doc.setPlainText("mov")
    cursor = doc.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    doc.setTextCursor(cursor)
    qtbot.keyPress(doc, Qt.Key_Space)
    assert doc.toPlainText() == "MOV "

    panel = ScreenPanel()
    qtbot.addWidget(panel)
    assert "#f5f5ff" in panel.output.styleSheet()


def test_reset_all_restores_editor_defaults(qtbot):
    dialog = OptionsDialog("light", 14, False, 10000)
    qtbot.addWidget(dialog)
    dialog.tab_size.setValue(3)
    dialog.line_start.setValue(100)
    dialog.reset_all()
    assert dialog.tab_size.value() == 8
    assert dialog.line_start.value() == 1
    assert dialog.auto_indent.currentText() == "Follow previous line"


def test_color_and_monospace_font_pickers_change_values(qtbot, monkeypatch):
    dialog = OptionsDialog("light", 11, True, 10000)
    qtbot.addWidget(dialog)
    monkeypatch.setattr(dialogs.QColorDialog, "getColor", lambda *args: QColor("#123456"))
    dialog._choose_color(dialog.keyword_foreground)
    assert dialog.keyword_foreground.text() == "#123456"
    chosen_font = QFont("Courier New", 15)
    monkeypatch.setattr(dialogs.QFontDialog, "getFont", lambda *args: (chosen_font, True))
    dialog._choose_font()
    assert dialog.font_name.text() == "Courier New"
    assert dialog.font_size.value() == 15


def test_invalid_color_in_another_category_blocks_close(qtbot, monkeypatch):
    dialog = OptionsDialog("light", 11, True, 10000)
    qtbot.addWidget(dialog)
    dialog.keyword_foreground.setText("not a color")
    dialog.keyword_category.setCurrentText("registers")
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *_args: warnings.append(_args))
    dialog.accept()
    assert dialog.result() == 0
    assert warnings


def test_windows_association_writes_current_user_open_command(qtbot, monkeypatch):
    dialog = OptionsDialog("light", 11, True, 10000)
    qtbot.addWidget(dialog)
    calls = []

    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    class FakeWinreg:
        HKEY_CURRENT_USER = 1
        REG_SZ = 1

        @staticmethod
        def CreateKey(root, path):
            calls.append(("key", root, path))
            return Key()

        @staticmethod
        def SetValueEx(_key, name, reserved, kind, value):
            calls.append(("value", name, reserved, kind, value))

    monkeypatch.setattr(dialogs.sys, "platform", "win32")
    monkeypatch.setitem(__import__("sys").modules, "winreg", FakeWinreg)
    monkeypatch.setattr(QMessageBox, "information", lambda *_args: None)
    dialog._associate_files()
    assert sum(call[0] == "key" for call in calls) == 3
    assert any("-m emu32" in call[-1] for call in calls if call[0] == "value")
