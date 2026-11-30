import pytest

from emu32.emulator import StopReason
from emu32.session import Session, SessionError


@pytest.mark.parametrize("directive", ["BITS 32", "USE32"])
def test_raw_classroom_source_starts_before_the_first_label(directive):
    session = Session()
    session.load(f"{directive}\nmov eax, 3\nloop_here:\ninc ebx\ndec eax\njnz loop_here\nhlt")
    assert session.mode.key == "flat"
    assert session.run().reason is StopReason.EXITED
    assert session.emulator.register("EBX") == 3


def test_top_level_call_starts_before_procedure():
    session = Session()
    session.load(
        ".code\nmov eax, 21\npush eax\ncall twice\nhlt\n"
        "twice PROC\npush ebp\nmov ebp, esp\nmov eax, [ebp+8]\n"
        "add eax, eax\npop ebp\nret 4\ntwice ENDP"
    )
    assert session.run().reason is StopReason.EXITED
    assert session.emulator.register("EAX") == 42


def test_run_to_line_preserves_breakpoints_and_cleans_up():
    session = Session()
    session.load(".code\nmov eax, 1\ninc eax\ninc eax\nhlt")
    session.toggle_breakpoint(3)
    assert session.run_to_line(4).line == 3
    assert session.breakpoint_lines == {3}
    assert len(session.emulator.breakpoints) == 1
    assert session.run_to_line(4).line == 4
    assert session.emulator.register("EAX") == 2
    assert session.run_to_line(4).steps == 0
    with pytest.raises(SessionError):
        session.run_to_line(1)


def test_run_to_line_limit_removes_temporary_breakpoint():
    session = Session(max_steps=100)
    session.load(".code\nagain: jmp again\nhlt")
    assert session.run_to_line(3).reason is StopReason.LIMIT
    assert not session.emulator.breakpoints


def test_step_back_restores_consumed_input_without_losing_new_input():
    session = Session()
    session.load(".code\ncall ReadInt\ncall ReadInt\nhlt")
    session.console.feed("17\n")
    session.step()
    assert session.emulator.register("EAX") == 17
    session.console.feed("23\n")
    assert session.step_back()
    session.step()
    assert session.emulator.register("EAX") == 17
    session.step()
    assert session.emulator.register("EAX") == 23


def test_step_back_restores_output_cleared_by_library():
    session = Session()
    session.load(".code\ncall Clrscr\nhlt")
    session.console.write("earlier output")
    session.step()
    assert session.console.output() == ""
    assert session.step_back()
    assert session.console.output() == "earlier output"


def test_flags_can_change_the_next_branch(qtbot):
    from emu32.gui.emulator_window import EmulatorWindow

    window = EmulatorWindow()
    qtbot.addWidget(window)
    try:
        assert window.load_source(".code\njz done\nmov eax, 1\ndone: hlt")
        window.edit_flag("ZF")
        assert window.session.run().reason is StopReason.EXITED
        assert window.session.emulator.register("EAX") == 0
    finally:
        window.shutdown()


def test_queued_input_replays_after_reset(qtbot):
    from emu32.gui.emulator_window import EmulatorWindow

    window = EmulatorWindow()
    qtbot.addWidget(window)
    try:
        assert window.load_source(".code\ncall ReadInt\ncall ReadInt\nhlt")
        window.screen.input_queue.setPlainText("12\n34")
        window.screen._queue_input()
        for _ in range(2):
            assert window.session.run().reason is StopReason.EXITED
            assert window.session.emulator.register("EAX") == 34
            window.reset()
        window.reload()
        assert window.session.run().reason is StopReason.EXITED
        assert window.session.emulator.register("EAX") == 34
    finally:
        window.shutdown()


def test_worker_trace_updates_are_coalesced(qtbot):
    from emu32.gui.worker import SessionRunner

    session = Session(max_steps=1000)
    session.load(".code\nagain: inc eax\njmp again")
    runner = SessionRunner(session)
    updates = []
    runner.stepped.connect(updates.append)
    try:
        with qtbot.waitSignal(runner.finished, timeout=10000) as result:
            runner.start("run_trace")
        assert result.args[0].reason is StopReason.LIMIT
        assert len(session.trace) == 100
        assert len(updates) < 100
    finally:
        runner.shutdown()


def test_console_undo_budget_discards_old_snapshots():
    from emu32.emulator.history import History, HistoryEntry

    history = History(console_budget=8)
    for _ in range(10):
        history.push(HistoryEntry({}, (), 0, False, 0, cleared_output="text"))
    assert len(history) == 2
    assert history.pop().cleared_output == "text"
    history.clear()
    assert not len(history)


def test_queue_preserves_blank_response(qtbot):
    from emu32.gui.panels import ScreenPanel

    panel = ScreenPanel()
    qtbot.addWidget(panel)
    submitted = []
    panel.queued.connect(submitted.append)
    panel.input_queue.setPlainText("12\n\n")
    panel._queue_input()
    assert submitted == ["12\n\n"]


def test_run_to_cursor_action_uses_the_selected_source_line(qtbot):
    from emu32.gui.emulator_window import EmulatorWindow

    window = EmulatorWindow()
    qtbot.addWidget(window)
    try:
        assert window.load_source(".code\nmov eax, 1\ninc eax\nhlt")
        window.source.go_to_line(3)
        with qtbot.waitSignal(window.runner.finished, timeout=5000) as result:
            window.act["run_to_cursor"].trigger()
            assert not window.act["breakpoint"].isEnabled()
        assert result.args[0].line == 3
        assert window.session.emulator.register("EAX") == 1
    finally:
        window.shutdown()
