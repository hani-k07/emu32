# emu32 architecture

## Source and mode selection

New File selects `ORG16_MODEL` or `IRVINE32_MODEL` for the document. The toolbar follows that selection and can change the current document's mode. The editor passes the mode through `Session.compile` and into the debugger. Local settings remember saved file modes, and autosave records each recovered tab's mode.

`src/emu32/assembler/cleaner.py` normalizes source while retaining line numbers. `masm_pre.py` expands supported constructs under a work budget. `data_pass.py` bounds allocation before building data. In Irvine32 mode, `encode.py` places recognized declarations in the data region and instructions in the code region. Explicit MASM sections work as well. Inline ORG programs use successive passes to settle instruction and variable addresses. Keystone emits x86 bytes and Capstone decodes them for the listing and source map.

## CPU, registers and memory

`src/emu32/cpu_mode.py` defines the memory layout and register width. ORG16 uses a 64 KiB real-mode image and reserves a helper stub area above program data. Irvine32 uses distinct code, data, stack and runtime stub regions. Legacy 32-bit sources beginning with `ORG` use the inline ORG32 layout. A loader-pushed return address makes entry `ret` end the program.

Unicorn executes guest instructions, registers and flags. In 32-bit mode, AX is the low half of EAX and AH/AL are its byte aliases. In 16-bit mode, the source validator accepts AX/BX/CX/DX/SI/DI/BP/SP and byte aliases, and rejects EAX-family names. The register display uses the selected model's names and widths.

`src/emu32/emulator/core.py` maps guest memory, validates service reads and writes, handles faults, and advances execution in bounded chunks. Writable inline images are freshly decoded for instruction counting after modification.

## Runtime and debugger

`src/emu32/runtime/` implements DOS/BIOS services and classroom helper stubs in Python. ORG16 exposes the common classroom procedures with AX/CX/DX conventions; ORG32 uses EAX/ECX/EDX. Guest file creation and other unsupported DOS functions are rejected. No guest service forwards a file, socket, or process request to the host.

`src/emu32/session.py` connects compilation, loading, breakpoints, stepping, watches, and undo history. `gui/worker.py` runs debugger commands on a Qt worker thread. UI notifications are throttled. Run to cursor uses a temporary breakpoint and removes it on every stop path. Input scripts replay after Reset/Reload. Step history includes registers, old memory bytes, screen state, consumed input, and cleared output. Optional Run tracing retains the latest 100 trace records.

## GUI and settings

`gui/editor_window.py` owns source tabs, the 16/32-bit Mode selector, compilation diagnostics, the permanent bottom-left **Created by UaK** credit, and Options. `gui/dialogs.py` groups editor behavior, keyword colors/style, fonts and backgrounds, tabs, line numbers, file associations, and application settings. `gui/settings.py` stores them in a local INI file. `gui/code_editor.py` applies editor behavior and line numbering; `gui/highlighter.py` applies syntax formats. `gui/panels.py` applies screen and output backgrounds. The debugger retains the existing dock layout and its IP/EIP indicator.

## Packaging and assets

`src/emu32/gui/emu32.svg` is the original chip-and-anvil icon. `gui/logo.py` renders it for windows and About. `scripts/make_icon.py` exports SVG, PNG, Windows ICO, and installer bitmap sizes.

The PyInstaller spec builds Windows and Linux distributions. Native libraries execute in the same application process, which limits crash containment. See [SECURITY.md](SECURITY.md).
