"""Runs Session commands in a QThread so the window never blocks (section 4)."""

from __future__ import annotations

from threading import Lock
from time import monotonic

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot

from emu32.session import Session


class _Worker(QObject):
    finished = Signal(object)  # Outcome, or the exception that ended the command
    stepped = Signal(object)  # Outcome after each step in step delay mode

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session

    @Slot(str, float, int)
    def execute(self, command: str, delay: float, line: int) -> None:
        session = self.session
        try:
            if command == "run_to_cursor":
                outcome = session.run_to_line(line)
            elif command == "run_trace":
                updated = 0.0

                def report(outcome):
                    nonlocal updated
                    now = monotonic()
                    if now - updated >= 0.033:
                        self.stepped.emit(outcome)
                        updated = now

                outcome = session.run_with_delay(delay, report)
            elif command == "run" and delay > 0:
                outcome = session.run_with_delay(delay, self.stepped.emit)
            else:
                outcome = {
                    "run": session.run,
                    "step": session.step,
                    "step_over": session.step_over,
                }[command]()
        except Exception as error:  # noqa: BLE001 - the window shows a message, never a traceback
            outcome = error
        self.finished.emit(outcome)


class SessionRunner(QObject):
    """Owns the worker thread. Call start() from the UI thread; results arrive as signals."""

    finished = Signal(object)
    stepped = Signal(object)
    output = Signal(str)
    waiting = Signal(bool)
    _request = Signal(str, float, int)

    def __init__(self, session: Session, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.session = session
        self.busy = False
        self._output_lock = Lock()
        self._output_dirty = False
        self._output_timer = QTimer(self)
        self._output_timer.setInterval(33)
        self._output_timer.timeout.connect(self._flush_output)
        self._thread = QThread()
        self._worker = _Worker(session)
        self._worker.moveToThread(self._thread)
        self._request.connect(self._worker.execute)
        self._worker.finished.connect(self._on_finished)
        self._worker.stepped.connect(self.stepped)
        # Console callbacks run in the worker thread; signals carry them to the UI thread.
        session.console.on_output = self._mark_output
        session.console.on_wait = self.waiting.emit
        self._thread.start()

    def start(self, command: str, delay_ms: int = 0, *, line: int = 0) -> bool:
        """Start "run", "step" or "step_over". Returns False if a command is still running."""
        if self.busy:
            return False
        self.busy = True
        self._output_timer.start()
        self._request.emit(command, delay_ms / 1000, line)
        return True

    def stop(self) -> None:
        self.session.stop()

    def shutdown(self) -> None:
        self._output_timer.stop()
        self.session.stop()
        self._thread.quit()
        self._thread.wait()

    @Slot(object)
    def _on_finished(self, outcome: object) -> None:
        self._output_timer.stop()
        self._flush_output()
        self.busy = False
        self.finished.emit(outcome)

    def _mark_output(self, _text: str) -> None:
        with self._output_lock:
            self._output_dirty = True

    def _flush_output(self) -> None:
        with self._output_lock:
            if not self._output_dirty:
                return
            self._output_dirty = False
        self.output.emit(self.session.console.output())
