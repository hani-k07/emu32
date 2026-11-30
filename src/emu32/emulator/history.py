"""Undo log for single steps: register snapshots plus the old bytes of every memory write."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from emu32.emulator.core import Emulator, MemoryAccess

DEFAULT_LIMIT = 10_000
CONSOLE_HISTORY_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class HistoryEntry:
    registers: dict[str, int]
    writes: tuple[MemoryAccess, ...]
    total_steps: int
    exited: bool
    console_length: int
    fpu: tuple | None = None
    screen: tuple | None = None  # the text screen before the step, if the step changed it
    consumed_input: str = ""
    cleared_output: str | None = None


class History:
    def __init__(
        self, limit: int = DEFAULT_LIMIT, console_budget: int = CONSOLE_HISTORY_BYTES
    ) -> None:
        self._entries: deque[HistoryEntry] = deque()
        self.limit = limit
        self.console_budget = console_budget
        self._console_size = 0

    @staticmethod
    def _console_cost(entry: HistoryEntry) -> int:
        return len(entry.consumed_input) + len(entry.cleared_output or "")

    def __len__(self) -> int:
        return len(self._entries)

    def clear(self) -> None:
        self._entries.clear()
        self._console_size = 0

    def push(self, entry: HistoryEntry) -> None:
        self._entries.append(entry)
        self._console_size += self._console_cost(entry)
        while len(self._entries) > self.limit or (
            len(self._entries) > 1 and self._console_size > self.console_budget
        ):
            self._console_size -= self._console_cost(self._entries.popleft())

    def pop(self) -> HistoryEntry | None:
        if not self._entries:
            return None
        entry = self._entries.pop()
        self._console_size -= self._console_cost(entry)
        return entry


def undo(emu: Emulator, entry: HistoryEntry) -> None:
    # Newest write first, so overlapping writes end with the oldest bytes.
    for access in reversed(entry.writes):
        emu.uc.mem_write(access.address, access.old)
    for name, value in entry.registers.items():
        emu.set_register(name, value)
    if entry.fpu is not None:
        emu.set_fpu_state(entry.fpu)
    emu.total_steps = entry.total_steps
    emu.exited = entry.exited
