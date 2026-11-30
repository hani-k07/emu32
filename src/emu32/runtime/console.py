"""Program console: collected output and blocking input, shared between threads.

The emulator thread reads input and blocks until the user types it. The UI thread feeds text
and can cancel a pending read, which turns into a normal Stop.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from emu32.runtime.screen import TextScreen

# DOS-era code page, so programs that print box-drawing bytes show what students expect.
ENCODING = "cp437"
MAX_OUTPUT_CHARS = 256 * 1024
OUTPUT_TRUNCATED = "\n[output limit reached]\n"


class InputCancelled(Exception):  # noqa: N818 - control signal
    pass


class Console:
    def __init__(self) -> None:
        self._output: list[str] = []  # the plain log (Output tab, tests)
        self._output_length = 0
        self.screen = TextScreen()  # the 80 x 25 screen
        self._input = ""
        self._cancelled = False
        self._cond = threading.Condition()
        self.waiting = False
        # Optional callbacks, called from the emulator thread.
        self.on_output: Callable[[str], None] | None = None
        self.on_wait: Callable[[bool], None] | None = None
        self._consumed: list[str] | None = None
        self._cleared_output: str | None = None

    def begin_step(self) -> None:
        self._consumed = []
        self._cleared_output = None

    def end_step(self) -> tuple[str, str | None]:
        consumed = "".join(self._consumed or [])
        self._consumed = None
        cleared, self._cleared_output = self._cleared_output, None
        return consumed, cleared

    def restore_step(self, consumed: str, output: str | None) -> None:
        with self._cond:
            self._input = consumed + self._input
            if output is not None:
                self._output = [output] if output else []
                self._output_length = len(output)

    # Output

    def write(self, text: str) -> None:
        if text:
            self.screen.teletype(text)
        self.log(text)

    def write_bytes(self, data: bytes) -> None:
        self.write(data.decode(ENCODING))

    def log(self, text: str) -> None:
        """Text for the log only, when a service placed it on the screen itself."""
        text = text.replace("\r", "")
        if not text:
            return
        with self._cond:
            remaining = MAX_OUTPUT_CHARS - self._output_length
            if remaining < 0:
                return
            if len(text) > remaining:
                text = text[:remaining] + OUTPUT_TRUNCATED
            self._output.append(text)
            self._output_length += len(text)
        if self.on_output:
            self.on_output(text)

    def output(self) -> str:
        with self._cond:
            return "".join(self._output)

    def clear_output(self) -> None:
        """Clear the screen (Clrscr). Typed input that is not read yet stays."""
        with self._cond:
            if self._consumed is not None and self._cleared_output is None:
                self._cleared_output = self.output()
            self._output.clear()
            self._output_length = 0
        self.screen.clear()
        if self.on_output:
            self.on_output("")

    def peek_char(self) -> str | None:
        """The next typed character, left for the next read (int 16h/01h)."""
        with self._cond:
            return self._input[0] if self._input else None

    def try_read_char(self) -> str | None:
        """One typed character if there is one, without waiting (ReadKey)."""
        with self._cond:
            if not self._input:
                return None
            char, self._input = self._input[0], self._input[1:]
            if self._consumed is not None:
                self._consumed.append(char)
            return char

    def length(self) -> int:
        return self._output_length

    def truncate(self, length: int) -> None:
        """Drop output past `length` characters (used by step back)."""
        with self._cond:
            text = self.output()[:length]
            self._output = [text] if text else []
            self._output_length = len(text)

    def clear(self) -> None:
        with self._cond:
            self._output.clear()
            self._output_length = 0
            self.screen = TextScreen()
            self._input = ""
            self._cancelled = False

    # Input

    def feed(self, text: str) -> None:
        """Add typed text. A line ends with a newline."""
        with self._cond:
            self._input += text
            self._cancelled = False
            self._cond.notify_all()

    def cancel(self) -> None:
        """Wake a blocked read and make it raise InputCancelled. Does nothing when no read is
        waiting, so a Stop pressed during computation cannot cancel a later read."""
        with self._cond:
            if self.waiting:
                self._cancelled = True
                self._cond.notify_all()

    def read_line(self) -> str:
        self._wait(lambda: "\n" in self._input)
        with self._cond:
            line, separator, self._input = self._input.partition("\n")
            if self._consumed is not None:
                self._consumed.append(line + separator)
            return line.rstrip("\r")

    def read_char(self) -> str:
        self._wait(lambda: bool(self._input))
        with self._cond:
            char, self._input = self._input[0], self._input[1:]
            if self._consumed is not None:
                self._consumed.append(char)
            return char

    def _wait(self, ready: Callable[[], bool]) -> None:
        with self._cond:
            if ready():
                return
            self._set_waiting(True)
            try:
                while not ready():
                    if self._cancelled:
                        self._cancelled = False
                        raise InputCancelled
                    self._cond.wait()
            finally:
                self._set_waiting(False)

    def _set_waiting(self, value: bool) -> None:
        self.waiting = value
        if self.on_wait:
            self.on_wait(value)
