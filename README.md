# emu32

An offline x86 assembly editor, emulator, and debugger for Windows and Linux.
Run 16-bit DOS and 32-bit Irvine32-style programs and inspect their state as they execute.

[Download the latest release](https://github.com/hani-k07/emu32/releases/latest)

- **Windows:** Extract the ZIP. Run `emu32-setup.exe` to install, or open `portable\emu32.exe`.
- **Linux x86-64:** Extract the archive and run the `emu32` executable inside.

## Program modes

Choose a mode each time you create a file with **File > New**. Switch the active
file’s mode from the toolbar. emu32 remembers your choice for saved files.

| Mode | What to write |
| --- | --- |
| **16-bit DOS** | Start at `ORG 100h`. Use 16-bit registers, inline data, and supported DOS/BIOS interrupts. Finish with `RET`, `INT 20h`, or DOS function `INT 21h/4Ch`. |
| **32-bit Irvine32** | Start in a blank editor. Write instructions and data declarations directly. Built-in routines such as `WriteString`, `ReadInt`, and `ReadString` need no `INCLUDE Irvine32.inc`, `.data`, or `.code`. Finish with `exit` or `ret`. |

Existing Irvine32 source can still use explicit MASM directives. Built-in
Irvine32 routines run in flat 32-bit programs. See [compatibility notes](docs/differences.md)
for supported syntax and runtime limits.

## Run and debug

1. **Compile** with **F5**. Select a diagnostic to jump to its source line.
2. **Emulate** with **Ctrl+F5** to open the debugger. Click the source margin to set a breakpoint.
3. **Run** with **F9**, **Step** with **F8**, or **Step Back** with **Shift+F8**.
   Inspect registers, flags, memory, the stack, and disassembly as you go.
4. Use **Screen**, **Output**, and **Input** for simulated console I/O.

![emu32 New File dialog with the Irvine32 and DOS mode choices](docs/images/emu32-mode-selection.png)

## Build from source

emu32 uses Python 3.11+, PySide6, Keystone, Unicorn, and Capstone.
On Ubuntu 24.04, install `python3-venv`, `libegl1`, `libgl1`, `libxcb-cursor0`,
`libxcb-icccm4`, `libxcb-keysyms1`, `libxcb-xkb1`, `libxkbcommon-x11-0`,
`libfontconfig1`, and `libdbus-1-3` first.

```sh
git clone https://github.com/hani-k07/emu32.git
cd emu32
```

**Windows**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m emu32
```

**Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m emu32
```

## Project information

[Architecture](ARCHITECTURE.md) · [Verification](VERIFICATION.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

Created by **Kareemullah** and **Umar**. Licensed under [GNU GPL v2 or later](LICENSE).
