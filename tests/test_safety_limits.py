import json

import pytest
from PySide6.QtCore import QTimer

from emu32.assembler import AssemblyError
from emu32.emulator import StopReason
from emu32.gui.dialogs import read_source
from emu32.gui.editor_window import EditorWindow
from emu32.gui.worker import SessionRunner
from emu32.runtime import console
from emu32.session import Session


@pytest.mark.parametrize(
    "source",
    [
        ".data\nitems db 1000000000 dup(0)\n.code\nret",
        "section .bss\nitems resd 1000000000\nsection .text\nret",
        "item struct\nfield db 0\nitem ends\n.data\nitems item 1000000000 dup(<>)\n.code\nret",
    ],
)
def test_oversized_data_rejected_during_assembly(source):
    with pytest.raises(AssemblyError, match="data section is larger"):
        Session().compile(source, source.startswith("section"))


def test_empty_repeat_cannot_run_unbounded(monkeypatch):
    monkeypatch.setattr("emu32.assembler.masm_pre.MAX_EXPANSION_WORK", 100)
    with pytest.raises(AssemblyError, match="assembly expansion limit"):
        Session().compile(".code\nrept 1000000000\nendm\nret")


def test_inline_native_directive_is_rejected():
    with pytest.raises(AssemblyError, match="unsupported assembler directive"):
        Session().compile("section .text\nstart: .byte 1\nret", True)


def test_invalid_com_instruction_reports_its_line_with_inline_data():
    with pytest.raises(AssemblyError, match="line 2: unknown instruction"):
        Session().compile("org 100h\ninvalid_mnemonic ax\nret\nitem db 0")


def test_assembler_rejects_large_shift_before_calculating_result():
    with pytest.raises(AssemblyError, match="shift count"):
        Session().compile(".data\nitem dd 1 shl 1000000000\n.code\nret")


def test_guest_memory_fault_returns_to_debugger():
    session = Session()
    session.load(".code\nmov eax, dword ptr [0x10000000]\nret")
    outcome = session.run()
    assert outcome.reason is StopReason.ERROR and outcome.line == 2
    assert "10000000" in outcome.message


def test_guest_service_rejects_oversized_buffer_before_native_read(monkeypatch):
    session = Session()
    session.load(
        ".data\nitem db '1'\n.code\nmov edx, offset item\n"
        "mov ecx, 0FFFFFFFFh\ncall ParseDecimal32\nret"
    )
    engine = session.emulator.uc
    read_memory = engine.mem_read

    def read(address, size):
        assert size <= 1024 * 1024
        return read_memory(address, size)

    monkeypatch.setattr(engine, "mem_read", read)
    outcome = session.run()
    assert outcome.reason is StopReason.ERROR and outcome.line == 6
    assert "cannot read" in outcome.message


def test_guest_input_service_cannot_write_to_executable_code():
    session = Session()
    session.load(".code\nmain: mov edx, offset main\nmov ecx, 8\ncall ReadString\nret")
    session.console.feed("text\n")
    outcome = session.run()
    assert outcome.reason is StopReason.ERROR and outcome.line == 4
    assert "ReadString" in outcome.message


def test_worker_run_stops_at_budget_and_gui_can_process_events(qtbot):
    session = Session(max_steps=100)
    session.load(".code\nagain: jmp again")
    runner = SessionRunner(session)
    ticks = []
    try:
        with qtbot.waitSignal(runner.finished, timeout=5000) as result:
            QTimer.singleShot(0, lambda: ticks.append(runner.busy))
            assert runner.start("run", delay_ms=1)
        outcome = result.args[0]
        assert ticks == [True]
        assert outcome.reason is StopReason.LIMIT and outcome.steps == 100
        assert "program did not terminate" in outcome.message
    finally:
        runner.shutdown()


def test_output_cap_preserves_screen_and_can_be_undone(monkeypatch):
    monkeypatch.setattr(console, "MAX_OUTPUT_CHARS", 4)
    guest = console.Console()
    guest.write("abcd")
    guest.write("ef")
    guest.write("gh")
    assert guest.output() == "abcd" + console.OUTPUT_TRUNCATED
    assert "abcdefgh" in guest.screen.text()
    guest.truncate(4)
    assert guest.output() == "abcd"
    guest.clear_output()
    guest.write("ok")
    assert guest.output() == "ok"


def test_source_reader_rejects_directory_and_parent_components(tmp_path):
    source = tmp_path / "source.asm"
    source.write_text("ret", encoding="utf-8")
    subdirectory = tmp_path / "subdirectory"
    subdirectory.mkdir()
    assert read_source(source) == ("ret", False)
    with pytest.raises(OSError, match="regular file"):
        read_source(subdirectory)
    with pytest.raises(OSError, match="parent-directory"):
        read_source(subdirectory / ".." / source.name)


def test_recovery_only_reads_owned_names_and_does_not_adopt_save_target(qtbot, tmp_path):
    window = EditorWindow()
    qtbot.addWidget(window)
    folder = window.autosave_dir()
    folder.mkdir()
    outside = tmp_path / "outside.asm"
    outside.write_text("outside", encoding="utf-8")
    (folder / "0.asm").write_text("ret", encoding="utf-8")
    info = {"path": str(outside), "title": "recovered.asm", "intel": False}
    (folder / "index.json").write_text(
        json.dumps([{"file": str(outside), **info}, {"file": "0.asm", **info}]), encoding="utf-8"
    )
    window.ask_restore = lambda count: count == 1
    assert window.restore_autosave() == 1
    assert window.current().toPlainText() == "ret"
    assert window.current().path == outside and window.current().confirm_save_path
    assert outside.read_text(encoding="utf-8") == "outside"
    assert len(list(folder.parent.glob("recovery-*/autosave/0.asm"))) == 1
    window.current().document().setModified(False)
