# emu32 architecture

## Source and mode selection

The editor toolbar selects `ORG16_MODEL` or `ORG32_MODEL`. Both classroom models accept `org 100h`, instructions and labels, a plain entry `ret`, and inline `DB`/`DW`/`DD` declarations. The source does not choose CPU width. The selected model is passed from `EditorWindow` through `Session.compile` to the assembler. The assembler rejects a missing `org 100h`, section/mode directives, and 32-bit register names in 16-bit mode with line-specific diagnostics.

`src/emu32/assembler/cleaner.py` normalizes source while retaining line numbers. `masm_pre.py` expands supported constructs under a work budget. `data_pass.py` bounds allocation before building data. `encode.py` lays code and data out in source order and runs successive passes until instruction and variable addresses settle. Keystone emits x86 bytes. Capstone decodes them for the listing and source map. The core retains older parser models for regression fixtures, but the editor exposes only the two classroom modes and rejects old-format source there.

## CPU, registers and memory

`src/emu32/cpu_mode.py` defines both modes. ORG16 uses Unicorn's 16-bit x86 mode and a 64 KiB real-mode image; default calls, returns, loop counters, and stack operations are 16-bit. ORG32 uses Unicorn's 32-bit x86 mode at guest address 100h; its inline image is 64 KiB and it has a separate 1 MiB stack plus exit/helper stub pages. Both modes share code and inline data in a bounded guest image. The 16-bit model reserves a helper stub area above program data. A loader-pushed return address makes entry `ret` end the program.

Unicorn executes guest instructions, registers and flags. In 32-bit mode, AX is the low half of EAX and AH/AL are its byte aliases. In 16-bit mode, the source validator accepts AX/BX/CX/DX/SI/DI/BP/SP and byte aliases, and rejects EAX-family names. The register display uses the selected model's names and widths.

`src/emu32/emulator/core.py` maps guest memory, validates service reads and writes, handles faults, and advances execution in bounded chunks. Writable inline images are freshly decoded for instruction counting after modification.

## Runtime and debugger

`src/emu32/runtime/` implements DOS/BIOS services and classroom helper stubs in Python. ORG16 exposes the common classroom procedures with AX/CX/DX conventions; ORG32 uses EAX/ECX/EDX. Guest file creation and other unsupported DOS functions are rejected. No guest service forwards a file, socket, or process request to the host.

`src/emu32/session.py` connects compilation, loading, breakpoints, stepping, watches, and undo history. `gui/worker.py` runs debugger commands on a Qt worker thread. UI notifications are throttled. Run to cursor uses a temporary breakpoint and removes it on every stop path. Input scripts replay after Reset/Reload. Step history includes registers, old memory bytes, screen state, consumed input, and cleared output. Optional Run tracing retains the latest 100 trace records.

## GUI and settings

`gui/editor_window.py` owns source tabs, the 16/32-bit Mode selector, compilation diagnostics, the permanent bottom-left **Created by UaK** credit, and Options. `gui/dialogs.py` groups editor behavior, keyword colors/style, fonts and backgrounds, tabs, line numbers, file associations, and application settings. `gui/settings.py` stores them in a local INI file. `gui/code_editor.py` applies editor behavior and line numbering; `gui/highlighter.py` applies syntax formats. `gui/panels.py` applies screen and output backgrounds. The debugger retains the existing dock layout and its IP/EIP indicator.

## Packaging and assets

`src/emu32/gui/emu32.svg` is the original chip-and-anvil icon. `gui/logo.py` renders it for windows and About. `scripts/make_icon.py` exports SVG, PNG, Windows ICO, and installer bitmap sizes. The README images under `docs/images/` were captured from the running Qt app after the mode and Options changes.

The PyInstaller spec builds Windows and Linux distributions. The existing public `v0.16.1` ZIP predates this branch's changes; source and CI builds are current. Native libraries execute in the same application process, which limits crash containment. See [SECURITY.md](SECURITY.md).
