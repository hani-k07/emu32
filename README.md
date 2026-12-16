<img src="docs/images/logo.svg" width="64" height="64" alt="emu32 logo">

# emu32

An offline desktop assembler, emulator, and debugger for **16-bit DOS** and **32-bit
Irvine32 assembly** on Windows and Linux.

[Download for Windows or Linux](https://github.com/hani-k07/emu32/releases/latest)
· [Build from source](#installation)
· [Verification results](VERIFICATION.md)

![emu32 debugger showing disassembly, registers, memory, flags, and simulated screen output](docs/images/emu32-debugger.png)

## Program modes

**File > New** asks which mode to use each time. The toolbar switches the active tab's
mode, and emu32 remembers that choice for saved files on the same machine.

| Mode | Source format | Runtime |
| --- | --- | --- |
| **32-bit Irvine32** | Opens a blank editor. Write instructions and declarations such as `BYTE`, `WORD`, and `DWORD` in the same file. The assembler places them in separate code and data regions. | Common Irvine32 routines are built in, including `WriteString`, `WriteInt`, `ReadInt`, `ReadString`, and `Crlf`. |
| **16-bit DOS** | Starts with `org 100h` and supports inline data and 16-bit registers. | Simulated DOS and BIOS services. |

<img src="docs/images/emu32-mode-selection.png" alt="New File dialog offering 32-bit Irvine32 and 16-bit DOS">

New Irvine32 files can omit `INCLUDE Irvine32.inc`, `.data`, `.code`, `.MODEL`, and
`ORG`. Use `exit` or `ret` to finish execution. Existing 32-bit source with explicit
MASM directives can still be opened in Irvine32 mode. Source beginning with
`org 100h` uses the legacy 32-bit ORG layout when the tab is in 32-bit mode.

## Editor and debugger

- **Compile** (F5) shows diagnostics in the Messages panel. Select a diagnostic to jump to its source location.
- **Emulate** (Ctrl+F5) opens the debugger. Set breakpoints in the source margin and
  inspect registers, flags, memory, stack, variables, and disassembly as the program runs.
- **Run** (F9), **Single step** (F8), **Step over** (F10), **Run to cursor** (Ctrl+F8),
  and **Step back** (Shift+F8) control execution.
- **Screen**, **Output**, and **Input** provide a simulated console. Input queues can be
  replayed after reset or reload, and trace records can be exported.

## Installation

On **Windows**, extract the release ZIP. Run the installer or launch
`portable\emu32.exe` directly. On **Linux x86-64**, extract the release archive and run
the `emu32` executable inside.

<details>
<summary>Run from source</summary>

Use Git and Python 3.11 or later. On Ubuntu 24.04, install the Qt runtime dependencies
`libegl1`, `libgl1`, `libxcb-cursor0`, `libxcb-icccm4`, `libxcb-keysyms1`,
`libxcb-xkb1`, `libxkbcommon-x11-0`, `libfontconfig1`, and `libdbus-1-3`, along
with `python3-venv`.

```bash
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

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m emu32
```

</details>

## Project information

[Architecture](ARCHITECTURE.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) ·
[Changelog](CHANGELOG.md)

Created by **Kareemullah** and **Umar**. Licensed under
[GNU GPL v2 or later](LICENSE).
