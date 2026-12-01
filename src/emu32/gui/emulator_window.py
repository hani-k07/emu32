"""Emulator window (section 8.4): controls, registers, memory, disassembly and tool panels.

Commands run in the worker thread. While one runs, the window reads only the snapshot the
session publishes between chunks; when the engine is idle (finished, or pausing between
steps in step delay mode) it reads the full state under the session lock.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QByteArray, QModelIndex, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QSplitter,
    QTableView,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from emu32 import PRODUCT_NAME
from emu32.assembler import AssemblyError
from emu32.emulator import StopReason
from emu32.emulator.core import FPU_STATUS
from emu32.emulator.flags import FLAG_BITS
from emu32.gui import settings, theme
from emu32.gui.cpu_view import CpuStructureWindow
from emu32.gui.dialogs import AboutDialog, read_source
from emu32.gui.errors import report_exception
from emu32.gui.help_window import show_help
from emu32.gui.icons import icon
from emu32.gui.models import DisassemblyModel, MemoryModel
from emu32.gui.panels import (
    AuxPanel,
    DebugPanel,
    FlagsPanel,
    FpuPanel,
    RegistersPanel,
    ScreenPanel,
    SourcePanel,
    StackPanel,
    VarsPanel,
    count_text,
    fit_columns,
    fixed_font,
    refit_columns,
)
from emu32.gui.tools import show_tool
from emu32.gui.worker import SessionRunner
from emu32.session import Outcome, Session, SessionError

REFRESH_MS = 33  # at most about 30 refreshes per second (section 4)
FILE_FILTER = "Assembly files (*.asm *.s *.inc);;All files (*)"
PROJECTOR_SCALE = 1.6


def scale_fonts(root: QWidget, factor: float) -> None:
    """Scale every widget's font relative to the size it had the first time."""
    for widget in [root, *root.findChildren(QWidget)]:
        base = widget.property("base_point_size")
        if base is None:
            base = widget.font().pointSizeF()
            widget.setProperty("base_point_size", base)
        font = widget.font()
        font.setPointSizeF(max(6.0, float(base) * factor))
        widget.setFont(font)


class EmulatorWindow(QMainWindow):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.Window)
        self.setWindowTitle(f"{PRODUCT_NAME} emulator")
        self.resize(1200, 720)
        self.session = Session()
        self.runner = SessionRunner(self.session, self)
        self.mode = self.session.mode
        self.source_provider: Callable[[], str] | None = None
        self.file_path: Path | None = None
        self.title = ""
        self.queued_input = ""
        self.before_registers: dict[str, int] = {}
        self.before_flags: dict[str, int] = {}
        self.dirty = False
        self.font_scale = 1.0
        self.projector = False

        self._build_panels()
        self._build_actions()
        self._build_menus()
        self._build_controls()
        self._build_docks()
        self._connect()
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self._live_refresh)
        self._set_busy(False)
        self.ip_label = QLabel()
        self.ip_label.setFont(fixed_font())
        self.ip_label.setToolTip("Address of the next instruction")
        self.statusBar().addPermanentWidget(self.ip_label)
        self.statusBar().showMessage("Load a program, or press Emulate in the editor")
        geometry = settings.settings().value("emulator_geometry")
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)
        state = settings.settings().value("emulator_state")
        if isinstance(state, QByteArray):
            self.restoreState(state)

    # Building

    def _build_panels(self) -> None:
        fmt = self.mode.format_address
        self.registers = RegistersPanel(self.mode)
        self.memory_model = MemoryModel(fmt)
        self.memory_view = QTableView()
        self.memory_view.setModel(self.memory_model)
        self.memory_view.setFont(fixed_font())
        self.memory_view.verticalHeader().setVisible(False)
        self.memory_view.verticalHeader().setDefaultSectionSize(self.fontMetrics().height() + 4)
        self.memory_view.setSelectionBehavior(QTableView.SelectRows)
        self.memory_view.setAlternatingRowColors(True)
        # Widths from the font: sizing to contents would read all 65,536 rows.
        self.memory_view.setMinimumWidth(fit_columns(self.memory_view, [1, 8, 2, 3, 5]))
        self.address_box = QLineEdit(fmt(self.mode.region("data").start))
        self.address_box.setToolTip("Address in hex, or a variable name. Press Enter to show it.")
        self.disassembly_model = DisassemblyModel(fmt)
        self.disassembly_view = QTableView()
        self.disassembly_view.setModel(self.disassembly_model)
        self.disassembly_view.setFont(fixed_font())
        self.disassembly_view.verticalHeader().setVisible(False)
        self.disassembly_view.verticalHeader().setDefaultSectionSize(
            self.fontMetrics().height() + 4
        )
        self.disassembly_view.setSelectionBehavior(QTableView.SelectRows)
        self.disassembly_view.setAlternatingRowColors(True)
        # Widths from the font: sizing to contents read every row on each refresh, which
        # made a refresh take about 140 ms (D66).
        fit_columns(self.disassembly_view, [2, 4, 8, 26, 10])
        self.disassembly_view.setToolTip("Double-click an instruction to toggle a breakpoint.")
        self.screen = ScreenPanel()
        self.source = SourcePanel()
        self.aux = AuxPanel()
        self.vars = VarsPanel()
        self.debug = DebugPanel()
        self.stack = StackPanel(self.mode)
        self.flags = FlagsPanel()
        self.fpu = FpuPanel()
        self.cpu = CpuStructureWindow(self)
        self.cpu.setWindowFlag(Qt.Window)

        memory = QWidget()
        column = QVBoxLayout(memory)
        column.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.setContentsMargins(8, 4, 8, 4)
        row.addWidget(QLabel("&Address:", buddy=self.address_box))
        row.addWidget(self.address_box)
        column.addLayout(row)
        column.addWidget(self.memory_view)
        splitter = QSplitter()
        for title, widget in (
            ("Registers", self.registers),
            ("Memory", memory),
            ("Disassembly", self.disassembly_view),
        ):
            box = QWidget()
            layout = QVBoxLayout(box)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            heading = QLabel(title)
            heading.setObjectName("panel_title")
            layout.addWidget(heading)
            layout.addWidget(widget)
            splitter.addWidget(box)
        splitter.setSizes([360, 330, 510])
        # On a narrow window Registers keeps its natural width and Disassembly, which has
        # the most columns, gets most of what is left.
        for index, stretch in enumerate((0, 1, 2)):
            splitter.setStretchFactor(index, stretch)
        self.splitter = splitter

    def _action(self, text, slot, shortcut=None, enabled=True) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(lambda _=False: slot())
        action.setEnabled(enabled)
        return action

    def _build_actions(self) -> None:
        self.act = {
            "load": self._action("&Load...", self.load_dialog, "Ctrl+O"),
            "reload": self._action("&Reload", self.reload, "Ctrl+R"),
            "reset": self._action("Rese&t", self.reset, "Ctrl+Shift+R"),
            "close": self._action("&Close", self.close, "Ctrl+W"),
            "step": self._action("&Single step", lambda: self.command("step"), "F8"),
            "step_over": self._action("Step &over", lambda: self.command("step_over"), "F10"),
            "step_back": self._action("Step &back", self.step_back, "Shift+F8"),
            "run": self._action("&Run", lambda: self.command("run"), "F9"),
            "run_to_cursor": self._action(
                "Run to &cursor", lambda: self.command("run_to_cursor"), "Ctrl+F8"
            ),
            "save_trace": self._action("Save &trace...", self.save_trace),
            "stop": self._action("S&top", self.stop, "Esc"),
            "breakpoint": self._action("Toggle &breakpoint", self.toggle_breakpoint_here, "Ctrl+B"),
            "go_to": self._action("&Go to address...", self.focus_address, "Ctrl+G"),
            "cpu": self._action("&CPU structure", self.show_cpu, "Ctrl+Shift+C"),
            "zoom_in": self._action("Zoom &in", lambda: self.zoom(0.1), "Ctrl++"),
            "zoom_out": self._action("Zoom &out", lambda: self.zoom(-0.1), "Ctrl+-"),
            "about": self._action(f"&About {PRODUCT_NAME}", lambda: AboutDialog(self).exec()),
            "calculator": self._action("&Calculator", lambda: show_tool(self, "calculator")),
            "converter": self._action("C&onverter", lambda: show_tool(self, "converter")),
            "ascii": self._action("&ASCII table", lambda: show_tool(self, "ascii")),
            "quickstart": self._action("&Quick start", lambda: show_help(self, "quickstart"), "F1"),
            "syntax": self._action("&Syntax reference", lambda: show_help(self, "syntax")),
            "instructions": self._action(
                "&Instruction reference", lambda: show_help(self, "instructions")
            ),
            "visual_studio": self._action(
                "Coming from &Visual Studio", lambda: show_help(self, "visual_studio")
            ),
            "classroom": self._action(
                "Writing classroom programs", lambda: show_help(self, "classroom")
            ),
        }
        self.act["zoom_in"].setShortcuts([QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")])
        upper = QAction("&Uppercase mnemonics", self)
        upper.setCheckable(True)
        upper.toggled.connect(self._set_uppercase)
        self.act["uppercase"] = upper
        projector = QAction("&Projector mode", self)
        projector.setCheckable(True)
        projector.setShortcut(QKeySequence("Ctrl+Shift+P"))
        projector.toggled.connect(self.set_projector)
        self.act["projector"] = projector
        trace = QAction("Record Run trace", self)
        trace.setCheckable(True)
        trace.setToolTip("Record each step during Run. Large runs are slower in this mode.")
        self.act["record_trace"] = trace
        self.act["clear_trace"] = self._action("Clear trace", self.clear_trace)

    def _build_menus(self) -> None:
        a, bar = self.act, self.menuBar()
        file_menu = bar.addMenu("&File")
        file_menu.addActions([a["load"], a["reload"], a["reset"]])
        file_menu.addSeparator()
        file_menu.addAction(a["close"])
        bar.addMenu("Ma&th").addActions([a["calculator"], a["converter"], a["ascii"]])
        bar.addMenu("&Debug").addActions(
            [
                a["step"],
                a["step_over"],
                a["step_back"],
                a["run"],
                a["run_to_cursor"],
                a["stop"],
                a["breakpoint"],
                a["go_to"],
                a["save_trace"],
                a["record_trace"],
                a["clear_trace"],
            ]
        )
        self.view_menu = bar.addMenu("&View")
        for title in ("E&xternal", "Virtual &devices", "Virtual d&rive"):
            reserved = bar.addMenu(title)
            reserved.setEnabled(False)
        bar.addMenu("&Help").addActions(
            [
                a["quickstart"],
                a["syntax"],
                a["instructions"],
                a["visual_studio"],
                a["classroom"],
                a["about"],
            ]
        )

    def _build_controls(self) -> None:
        top = QToolBar("Controls")
        top.setObjectName("controls")
        top.setMovable(False)
        top.setIconSize(QSize(28, 28))
        self.buttons: dict[str, QToolButton] = {}
        for key, label in (
            ("load", "Load"),
            ("reload", "Reload"),
            ("step_back", "Step back"),
            ("step", "Single step"),
            ("run", "Run"),
            ("stop", "Stop"),
        ):
            button = QToolButton()
            button.setText(label)
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.clicked.connect(self.act[key].trigger)
            button.setToolTip(f"{label} ({self.act[key].shortcut().toString()})")
            top.addWidget(button)
            self.buttons[key] = button
            if key in ("reload", "run"):
                top.addSeparator()
        self.refresh_icons()
        top.addSeparator()
        self.delay = QSlider(Qt.Horizontal)
        self.delay.setRange(0, 1000)
        self.delay.setSingleStep(10)
        self.delay.setPageStep(100)
        self.delay.setFixedWidth(180)
        self.delay_label = QLabel("Step delay: 0 ms")
        self.delay.valueChanged.connect(lambda v: self.delay_label.setText(f"Step delay: {v} ms"))
        top.addWidget(self.delay_label)
        top.addWidget(self.delay)
        top.addSeparator()
        # Run state (spec 9.4), in words and color.
        self.state_pill = QLabel()
        self.state_pill.setObjectName("state_pill")
        self.state_pill.setToolTip("What the program is doing")
        holder = QWidget()  # keeps the label its own height instead of the toolbar's
        column = QVBoxLayout(holder)
        column.setContentsMargins(8, 0, 8, 0)
        column.addWidget(self.state_pill, 0, Qt.AlignVCenter)
        top.addWidget(holder)
        self.set_state("ready" if self.session.program else "empty")
        self.addToolBar(Qt.TopToolBarArea, top)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.splitter, 1)
        row = QHBoxLayout()
        self.bottom_buttons: dict[str, QPushButton] = {}
        for name in (
            "Screen", "Source", "Reset", "Aux", "Vars", "Debug", "Stack", "Flags", "FPU", "CPU",
        ):  # fmt: skip
            button = QPushButton(name)
            row.addWidget(button)
            self.bottom_buttons[name] = button
        layout.addLayout(row)
        self.setCentralWidget(central)

    def _build_docks(self) -> None:
        self.docks: dict[str, QDockWidget] = {}
        placement = {
            "Screen": (self.screen, Qt.BottomDockWidgetArea, True),
            "Source": (self.source, Qt.RightDockWidgetArea, True),
            "Aux": (self.aux, Qt.RightDockWidgetArea, False),
            "Vars": (self.vars, Qt.RightDockWidgetArea, False),
            "Debug": (self.debug, Qt.RightDockWidgetArea, False),
            "Stack": (self.stack, Qt.RightDockWidgetArea, False),
            "Flags": (self.flags, Qt.RightDockWidgetArea, False),
            "FPU": (self.fpu, Qt.RightDockWidgetArea, False),
        }
        for name, (widget, area, visible) in placement.items():
            dock = QDockWidget(name, self)
            dock.setObjectName(name.lower())
            dock.setWidget(widget)
            self.addDockWidget(area, dock)
            dock.setVisible(visible)
            self.docks[name] = dock
            action = dock.toggleViewAction()
            action.setText(f"&{name}")
            self.view_menu.addAction(action)
            self.bottom_buttons[name].clicked.connect(lambda _=False, d=dock: self._toggle_dock(d))
        for name in ("Aux", "Vars", "Debug", "Stack", "Flags", "FPU"):
            self.tabifyDockWidget(self.docks["Source"], self.docks[name])
        self.docks["Source"].raise_()
        # The FPU panel refreshes only while shown; catch up when it appears.
        self.docks["FPU"].visibilityChanged.connect(lambda shown: shown and self.refresh())
        # Keep the main three columns large on a 1366x768 screen.
        self.resizeDocks([self.docks["Screen"]], [150], Qt.Vertical)
        self.resizeDocks([self.docks["Source"]], [300], Qt.Horizontal)
        self.view_menu.addSeparator()
        self.view_menu.addActions(
            [self.act["cpu"], self.act["uppercase"], self.act["projector"], self.act["zoom_in"],
             self.act["zoom_out"]]
        )  # fmt: skip
        self.bottom_buttons["Reset"].clicked.connect(self.reset)
        self.bottom_buttons["CPU"].clicked.connect(self.show_cpu)

    def _connect(self) -> None:
        self.runner.finished.connect(self._finished)
        self.runner.stepped.connect(lambda _outcome: setattr(self, "dirty", True))
        self.runner.output.connect(self._output)
        self.runner.waiting.connect(self._waiting)
        self.screen.submitted.connect(lambda text: self.session.console.feed(text + "\n"))
        self.screen.queued.connect(self.queue_input)
        self.screen.clear_requested.connect(self.clear_screen)
        self.screen.typed.connect(self.session_feed)
        self.registers.show_32.setChecked(settings.get_bool("show_32bit", False))
        self.registers.show_32.toggled.connect(lambda on: settings.put("show_32bit", on))
        self.registers.edit_requested.connect(self.edit_register)
        self.flags.edit_requested.connect(self.edit_flag)
        self.address_box.returnPressed.connect(self.show_address)
        self.disassembly_view.doubleClicked.connect(self._disassembly_double_clicked)
        self.source.breakpoints_changed.connect(self._source_breakpoints_changed)
        self.debug.remove_breakpoint.connect(self._toggle_line)
        self.debug.watches_changed.connect(self.refresh)

    def _toggle_dock(self, dock: QDockWidget) -> None:
        dock.setVisible(not dock.isVisible() or dock.visibleRegion().isEmpty())
        if dock.isVisible():
            dock.raise_()

    # Loading

    def load_source(
        self, source: str, intel: bool = False, breakpoints=(), title: str = "", model=None
    ) -> bool:
        """Assemble and load. Returns False (after showing the errors) if it does not
        assemble. `model` overrides the program model found in the source."""
        if self.runner.busy:
            return False
        self.session.model_override = model
        for line in self.session.breakpoint_lines:
            self.session.toggle_breakpoint(line)
        try:
            self.session.load(source, intel)
        except AssemblyError as error:
            self._show_assembly_errors(error)
            return False
        for line in breakpoints:
            if line not in self.session.breakpoint_lines:
                self.session.toggle_breakpoint(line)
        self.title = title or "program"
        self.queued_input = ""
        self.setWindowTitle(f"{self.title} - {PRODUCT_NAME} emulator")
        self.source.set_source(source, self.session.breakpoint_lines)
        self.screen.set_text("")
        self.vars.reset()
        self.fpu.reset()
        self._after_load()
        return True

    def _after_load(self) -> None:
        if self.session.mode is not self.mode:
            self._apply_model(self.session.mode)
        self.before_registers, self.before_flags = {}, {}
        self.memory_model.show(0, [])
        self._set_busy(False)  # enables Run, Step, Reload and Reset now that a program is in
        self.set_state("ready")
        self.refresh()
        self.statusBar().showMessage(f"Loaded {self.title}")

    def _show_assembly_errors(self, error: AssemblyError) -> None:
        shown = "\n".join(str(e) for e in error.errors[:12])
        more = len(error.errors) - 12
        if more > 0:
            shown += f"\n... and {more} more"
        QMessageBox.warning(self, "The program does not assemble", shown)

    def load_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Load", "", FILE_FILTER)
        if path:
            self.load_file(path)

    def load_file(self, path: str | Path) -> bool:
        path = Path(path).absolute()
        try:
            text, _ = read_source(path)
        except OSError as error:
            QMessageBox.warning(self, "Open assembly source", str(error))
            return False
        self.file_path = path
        self.source_provider = None
        from emu32.cpu_mode import MODELS

        key = settings.get_str("program_mode", "org32")
        model = MODELS[key] if key in ("org16", "org32") else MODELS["org32"]
        return self.load_source(text, False, title=self.file_path.name, model=model)

    def reload(self) -> None:
        if self.runner.busy:
            return
        if self.source_provider is not None:
            source = self.source_provider()
        elif self.file_path is not None:
            try:
                source, _ = read_source(self.file_path)
            except OSError as error:
                QMessageBox.warning(self, "Open assembly source", str(error))
                return
        else:
            source = self.session.source
        if source is None:
            return
        try:
            self.session.reload(source)
        except AssemblyError as error:
            self._show_assembly_errors(error)
            return
        self.session.console.feed(self.queued_input)
        self.source.set_source(source, self.session.breakpoint_lines)
        self.screen.set_text("")
        self.vars.reset()
        self.fpu.reset()
        self._after_load()

    def reset(self) -> None:
        if self.runner.busy or self.session.program is None:
            return
        self.session.reset()
        self.session.console.feed(self.queued_input)
        self.screen.set_text("")
        self.vars.reset()
        self.fpu.reset()
        self._after_load()
        self.statusBar().showMessage("Reset to the start of the program")

    # Commands

    def command(self, name: str) -> None:
        if self.runner.busy or self.session.program is None:
            return
        with self.session.lock:
            self.before_registers = self.session.emulator.registers()
            self.before_flags = self.session.emulator.flags()
        delay = self.delay.value() if name == "run" else 0
        if name == "run" and self.act["record_trace"].isChecked():
            name = "run_trace"
        line = self.source.current_line() if name == "run_to_cursor" else 0
        if self.runner.start(name, delay, line=line):
            self._set_busy(True)

    def step_back(self) -> None:
        if self.runner.busy or self.session.program is None:
            return
        with self.session.lock:
            self.before_registers = self.session.emulator.registers()
            self.before_flags = self.session.emulator.flags()
        if self.session.step_back():
            self.statusBar().showMessage(f"Stepped back to line {self.session.current_line()}")
        else:
            self.statusBar().showMessage("Nothing to step back (Run clears the history)")
        self.refresh()

    def stop(self) -> None:
        self.runner.stop()

    _STATES = {
        "empty": "No program",
        "ready": "Ready",
        "running": "Running",
        "paused": "Paused",
        "finished": "Finished",
        "error": "Error",
        "waiting": "Waiting for input",
    }

    def set_state(self, state: str) -> None:
        self.run_state = state
        self.state_pill.setText(self._STATES[state])
        self.state_pill.setProperty("state", state)
        self.state_pill.style().unpolish(self.state_pill)
        self.state_pill.style().polish(self.state_pill)

    def _set_busy(self, busy: bool) -> None:
        loaded = self.session.program is not None
        for key in (
            "load",
            "reload",
            "reset",
            "step",
            "step_over",
            "step_back",
            "run",
            "run_to_cursor",
            "save_trace",
        ):
            self.act[key].setEnabled(not busy and (loaded or key == "load"))
        self.act["load"].setEnabled(not busy)
        self.act["stop"].setEnabled(busy)
        self.act["breakpoint"].setEnabled(not busy and loaded)
        self.act["clear_trace"].setEnabled(not busy)
        self.act["record_trace"].setEnabled(not busy)
        self.screen.clear_button.setEnabled(not busy)
        for key, button in self.buttons.items():
            button.setEnabled(self.act[key].isEnabled())
        self.bottom_buttons["Reset"].setEnabled(self.act["reset"].isEnabled())
        if busy:
            self.refresh_timer.start(REFRESH_MS)
            self.statusBar().showMessage("Running...")
            self.set_state("running")
        else:
            self.refresh_timer.stop()

    def _finished(self, outcome: object) -> None:
        self._set_busy(False)
        self.screen.set_waiting(False)
        if isinstance(outcome, SessionError):
            self.statusBar().showMessage(str(outcome))
            self.set_state("error")
            return
        if isinstance(outcome, Exception):
            self.set_state("error")
            report_exception(self, outcome)
            return
        if outcome.reason is StopReason.ERROR:
            self.set_state("error")
        elif self.session.emulator.exited:
            self.set_state("finished")
        else:
            self.set_state("paused")
        self.refresh(outcome)
        if outcome.reason is StopReason.ERROR:
            QMessageBox.warning(self, "Run-time error", outcome.message)

    def _waiting(self, waiting: bool) -> None:
        self.screen.set_waiting(waiting)
        self.set_state("waiting" if waiting else "running")
        if waiting:
            self.show_screen()
            self.statusBar().showMessage("Waiting for input in the Screen window")

    def _output(self, text: str) -> None:
        """Program output (int 21h or a library routine): show it, and bring the Screen
        window forward if it was closed, floating behind, or tabbed away."""
        self.screen.set_text(text)
        if text:
            self.show_screen()
        self.screen.show_screen(self.session.console.screen)

    def session_feed(self, text: str) -> None:
        """Keys typed on the screen grid go to the program."""
        self.session.console.feed(text)

    def show_screen(self) -> None:
        dock = self.docks["Screen"]
        if dock.isHidden():
            dock.show()
        dock.raise_()

    # Refreshing

    def _live_refresh(self) -> None:
        """Timer tick while a command runs."""
        if self.session.lock.acquire(blocking=False):
            try:
                if self.dirty:  # step delay mode, between two steps
                    self.dirty = False
                    self._refresh_locked(None, live=True)
            finally:
                self.session.lock.release()
            return
        self.screen.show_screen(self.session.console.screen)  # it has its own lock
        registers, steps = self.session.live
        self.registers.refresh(registers, self.before_registers)
        ip = self.mode.instruction_pointer
        if ip in registers:
            self.ip_label.setText(f"{ip} {self.mode.format_address(registers[ip])}")
        self.aux.counter.setText(f"Instructions executed: {steps:,}")
        self.statusBar().showMessage(f"Running... {steps:,} instructions")

    def refresh(self, outcome: Outcome | None = None) -> None:
        if self.session.program is None:
            return
        with self.session.lock:
            self._refresh_locked(outcome)

    def _refresh_locked(self, outcome: Outcome | None, live: bool = False) -> None:
        session, emu = self.session, self.session.emulator
        registers, flags = emu.registers(), emu.flags()
        eip = registers[self.mode.instruction_pointer]
        self.ip_label.setText(f"{self.mode.instruction_pointer} {self.mode.format_address(eip)}")
        self.registers.refresh(registers, self.before_registers)
        self.flags.refresh(flags, self.before_flags)
        if self.docks["FPU"].isVisible():
            emu = session.emulator
            self.fpu.refresh(emu.fpu_stack(), emu.uc.reg_read(FPU_STATUS))
        self.stack.refresh(registers, session.read_bytes)
        self.vars.refresh(session.variables(), self.mode.format_address)
        session.watches = self.debug.watches
        self.debug.refresh(session.breakpoint_lines, session.watch_values())
        self.aux.refresh(
            emu.total_steps, session.trace, self.mode.format_address, emu.steps_approximate
        )
        self.screen.set_text(session.console.output())
        self.screen.show_screen(session.console.screen)
        start = (
            self.memory_model.start
            if self.memory_model.values
            else self._window_for(self._data_start())
        )
        self.memory_model.show(start, session.read_bytes(start, MemoryModel.WINDOW))
        self.disassembly_model.show(session.listing(), eip, frozenset(emu.breakpoints))
        row = self.disassembly_model.row_of(eip)
        if row is not None:
            self.disassembly_view.scrollTo(self.disassembly_model.index(row, 0))
        line = session.current_line()
        self.source.show_line(line)
        last = session.trace[-1] if session.trace else None
        self.cpu.show_record(last if last is not None and last.address != eip else None)
        if not live:
            where = f"line {line}" if line else self.mode.format_address(eip)
            text = outcome.message if outcome and outcome.message else f"at {where}"
            if emu.exited and not (outcome and outcome.message):
                text = "the program has ended"
            count = count_text(emu.total_steps, emu.steps_approximate)
            self.statusBar().showMessage(f"{text}    instructions: {count}")

    def _apply_model(self, mode) -> None:
        """Panels for another program model (COM, EXE, flat): register names, address
        width, stack words."""
        self.mode = mode
        fmt = mode.format_address
        self.registers.set_mode(mode)
        self.stack.set_mode(mode)
        self.memory_model.format_address = fmt
        self.disassembly_model.format_address = fmt
        self.address_box.setText(fmt(self._data_start()))
        self.statusBar().showMessage(f"{mode.label} program")

    def _data_start(self) -> int:
        program = self.session.program
        return program.data_base if program is not None else self.mode.region("data").start

    # Memory, registers, breakpoints

    def _window_for(self, address: int) -> int:
        return address & ~(MemoryModel.WINDOW - 1)

    def focus_address(self) -> None:
        self.address_box.setFocus()
        self.address_box.selectAll()

    def show_address(self) -> None:
        text = self.address_box.text().strip()
        program = self.session.program
        # A variable name works too, as in Visual Studio's Memory window (`arr` or `&arr`).
        symbol = program.symbols.get(text.lstrip("&").lower()) if program else None
        if symbol is not None:
            address = symbol.address
        else:
            try:
                address = int(text.rstrip("hH"), 16)
            except ValueError:
                self.statusBar().showMessage(
                    "Type an address in hex, for example 00500000, or a variable name"
                )
                return
        start = self._window_for(address)
        if self.session.program is not None and not self.runner.busy:
            with self.session.lock:
                self.memory_model.show(start, self.session.read_bytes(start, MemoryModel.WINDOW))
        self.memory_view.scrollTo(
            self.memory_model.index(address - start, 1), QTableView.PositionAtTop
        )
        self.memory_view.selectRow(address - start)

    def edit_register(self, name: str) -> None:
        if self.runner.busy or self.session.program is None:
            return
        current = self.session.emulator.registers()[name]
        text, ok = QInputDialog.getText(
            self, "Change register", f"New value for {name} (hex):", text=f"{current:08X}"
        )
        if not ok:
            return
        try:
            value = int(text.strip().rstrip("hH"), 16)
        except ValueError:
            self.statusBar().showMessage(f"'{text}' is not a hex number")
            return
        self.before_registers = self.session.emulator.registers()
        self.session.set_register(name, value)
        self.refresh()

    def edit_flag(self, name: str) -> None:
        if self.runner.busy or self.session.program is None:
            return
        self.before_flags = self.session.emulator.flags()
        register = self.mode.flags_register
        value = self.session.emulator.register(register) ^ (1 << FLAG_BITS[name])
        self.session.set_register(register, value)
        self.refresh()

    def queue_input(self, text: str) -> None:
        self.queued_input += text
        self.session.console.feed(text)

    def clear_screen(self) -> None:
        if self.runner.busy:
            return
        self.session.history.clear()
        self.session.console.clear_output()
        self.screen.set_text("")
        self.screen.show_screen(self.session.console.screen)

    def clear_trace(self) -> None:
        if not self.runner.busy:
            self.session.trace.clear()
            self.refresh()

    def save_trace(self) -> None:
        if self.runner.busy or self.session.program is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save trace", "emu32-trace.txt", "Text (*.txt)")
        if not path:
            return
        registers = self.session.emulator.registers()
        rows = [f"{name}={value:08X}" for name, value in registers.items()]
        rows.extend(self.aux.trace.item(i).text() for i in range(self.aux.trace.count()))
        try:
            Path(path).write_text("\n".join(rows) + "\n", encoding="utf-8")
        except OSError as error:
            QMessageBox.warning(self, "Save trace", str(error))

    def _toggle_line(self, line: int) -> None:
        if self.runner.busy:
            return
        self.session.toggle_breakpoint(line)
        self.source.sync_breakpoints(self.session.breakpoint_lines)
        self.refresh()

    def toggle_breakpoint_here(self) -> None:
        line = self.source.current_line() if self.source.hasFocus() else self.session.current_line()
        if line:
            self._toggle_line(line)

    def _disassembly_double_clicked(self, index: QModelIndex) -> None:
        line = self.disassembly_model.rows[index.row()][3]
        if line:
            self._toggle_line(line)

    def _source_breakpoints_changed(self) -> None:
        if self.runner.busy:
            self.source.sync_breakpoints(self.session.breakpoint_lines)
            return
        wanted = set(self.source.breakpoint_lines())
        for line in wanted ^ set(self.session.breakpoint_lines):
            self.session.toggle_breakpoint(line)
        self.source.sync_breakpoints(self.session.breakpoint_lines)
        self.refresh()

    # View

    def _set_uppercase(self, on: bool) -> None:
        self.disassembly_model.uppercase = on
        self.disassembly_view.viewport().update()

    def show_cpu(self) -> None:
        self.cpu.show()
        self.cpu.raise_()

    def zoom(self, step: float) -> None:
        self.font_scale = min(3.0, max(0.6, self.font_scale + step))
        self._apply_scale()

    def _apply_scale(self) -> None:
        factor = self.font_scale * (PROJECTOR_SCALE if self.projector else 1.0)
        scale_fonts(self, factor)
        scale_fonts(self.cpu, factor)
        # Column widths come from the font, so they must follow it or the text is cut off.
        self.registers.table.setMinimumWidth(refit_columns(self.registers.table))
        self.memory_view.setMinimumWidth(refit_columns(self.memory_view))
        refit_columns(self.disassembly_view)

    def refresh_icons(self) -> None:
        """Redraw the control icons in the current theme's colors."""
        for key, button in self.buttons.items():
            button.setIcon(icon("open" if key == "load" else key))

    def set_projector(self, on: bool) -> None:
        """Large fonts and high contrast for showing the program to a class."""
        self.projector = on
        if on:
            self._theme_before = theme.current_name()
            theme.apply("contrast")
        else:
            theme.apply(getattr(self, "_theme_before", theme.DEFAULT_THEME))
        self.source.refresh_theme()
        self.refresh_icons()
        self._apply_scale()
        self.refresh()

    # Closing

    def shutdown(self) -> None:
        self.runner.shutdown()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.runner.stop()
        self.cpu.close()
        settings.put("emulator_geometry", self.saveGeometry())
        settings.put("emulator_state", self.saveState())
        event.accept()
