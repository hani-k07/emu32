# Forge32 architecture

Forge32 is a Python desktop application with a PySide6 editor and debugger.
`src/emu32/session.py` connects the windows to the assembler, emulator, and runtime.
The session and engines can also be used without Qt.

## Source to machine code

The assembler cleans source and expands supported MASM constructs, checks data sizes,
and collects labels and variable addresses. Keystone encodes instructions. Capstone
decodes the assembled bytes to build a source map and render the disassembly.

## CPU and memory

Unicorn fetches instructions from guest memory, decodes them, and executes them against
its guest registers and flags. The flat program model gives the guest 64 KiB of code,
64 KiB of data, a 1 MiB stack, and two service pages. The existing COM and EXE models
share a 64 KiB real-mode segment. `src/emu32/cpu_mode.py` defines both memory models and
their IP/EIP, stack pointer, flags, and register views.

`src/emu32/emulator/core.py` maps the memory, checks host-side reads against those
mappings, validates service writes against guest page permissions, registers breakpoints
and fault hooks, and advances the engine in chunks.
`src/emu32/runtime/` provides synthetic DOS, BIOS, and Irvine32 services. Stack and
instruction snapshots support the debugger and single-step undo.

## UI and execution boundaries

`src/emu32/gui/worker.py` executes debugger commands on a Qt worker thread. It forwards
updates to the UI thread and batches console snapshots. The native engines share the
app process. See [SECURITY.md](SECURITY.md) for the boundary and limits.

`src/emu32/gui/forge32.svg` is the source for the window, taskbar, and About icons.
`src/emu32/gui/logo.py` renders it into the app's icon sizes. `scripts/make_icon.py`
exports the Windows multi-size ICO and installer BMPs under `build/`. The README uses
`docs/images/logo.svg`, while the Linux desktop entry uses `docs/images/logo.png`
installed as `forge32.png`. The `docs/images/banner-*.svg` files add the wordmark as
separate text.
