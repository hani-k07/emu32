# emu32 architecture

## Source and layout

The primary source structure is .386, org 100h, instructions, RET, and inline data.
`src/emu32/assembler/cleaner.py` normalizes source and retains source locations.
`masm_pre.py` expands supported assembler constructs under an expansion budget.
`data_pass.py` checks allocation sizes before building DB/DW/DD data.
`encode.py` places code and data in source order and uses successive layout passes
to settle label and variable addresses. Keystone emits IA-32 machine code.
Capstone builds the instruction listing and the address-to-source map.

## CPU, registers and memory

`src/emu32/cpu_mode.py` defines ORG32_MODEL. It uses 32-bit instruction, loop, address,
and stack semantics. The guest starts at offset 100h inside a fixed 64 KiB image.
Code and inline variables share this writable/executable image. The guest has a
separate 1 MiB stack and two 4 KiB pages for exit and library stubs. The loader pushes
an exit-stub address, so RET from the entry level ends the program.

Unicorn fetches, decodes, and executes machine instructions against guest registers
and flags. EAX-family registers, AX-family aliases, and AH/AL share the corresponding
register bits. CALL/RET and PUSH/POP use 32-bit operands by default in ORG32.
There is no guest operating-system boot or protected-mode setup requirement.

`src/emu32/emulator/core.py` maps guest memory, validates service reads and writes,
handles faults, and advances Unicorn in bounded instruction chunks. Writable images
are decoded freshly for instruction counting so changes to inline memory do not
leave stale block counts.

## Runtime and debugger

`src/emu32/runtime/` implements DOS/BIOS services and Irvine-style helpers in Python.
Interrupts and stub calls operate on guest state and the simulated console.
They have no host-file, network, or process-execution service.

`src/emu32/session.py` connects compilation, loading, breakpoints, stepping, watches,
and undo history. The GUI uses `gui/worker.py` to execute debugger commands on a Qt
worker thread. UI updates are batched or throttled. Run to Cursor uses a temporary
breakpoint with cleanup on every stop path. Input scripts replay on Reset/Reload.

Step history contains registers, old memory bytes, screen state, consumed input and
output cleared by services. Console history has a separate aggregate budget. Optional
Run tracing uses the single-step path and retains the latest 100 trace records.

## Packaging and assets

`src/emu32/gui/emu32.svg` is the original chip-and-anvil mark. `gui/logo.py` renders
it for windows and About. `scripts/make_icon.py` exports SVG, PNG, Windows multi-size
ICO and installer BMP files. The README uses `docs/images/emu32-editor.png` and
`docs/images/emu32-debugger.png`, captured from the running Qt app.

The PyInstaller spec builds Windows and Linux distributions. The Windows installer
retains its upgrade identity. Linux CI also checks the X11 plugin. See
[SECURITY.md](SECURITY.md) for native dependency boundaries.
