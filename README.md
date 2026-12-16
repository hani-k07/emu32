<img src="docs/images/logo.svg" alt="emu32 chip and anvil logo" width="72">

# emu32

emu32 is an offline x86 assembler, emulator, and debugger for Windows and Linux.

## Program modes

**File > New** (Ctrl+N) asks for a mode every time. Each open tab keeps its own mode, and
the toolbar Mode selector changes the active tab. emu32 remembers the mode per saved file
on the same machine.

- **32-bit Irvine32** opens a blank editor and uses flat 32-bit memory. Write instructions
  and data declarations in the same source. emu32 places data such as `BYTE`, `WORD`, and
  `DWORD` in a separate memory region and makes the Irvine32 routines available. A new
  Irvine32 file needs no `INCLUDE Irvine32.inc`, `.data`, `.code`, `.MODEL`, or `ORG`
  directive. Use `exit` or `ret` to terminate.
- **16-bit DOS** starts with `org 100h` and keeps 16-bit registers, inline data, and simulated
  DOS/BIOS services.

The 32-bit mode provides emu32 implementations of common Irvine32 routines, including
`WriteString`, `WriteInt`, `WriteDec`, `WriteHex`, `ReadInt`, `ReadString`, and `Crlf`.
It also provides screen, string, random number, and floating-point routines. Existing
32-bit sources with explicit MASM section and Irvine32 include directives can still open
in this mode. Existing 32-bit sources beginning with `org 100h` use the 32-bit ORG layout.

## Installation

Download the current Windows and Linux packages from [GitHub Releases](https://github.com/hani-k07/emu32/releases). The Windows ZIP includes an installer and portable folder.

### Windows source checkout

Install Git and Python 3.11 or newer, then run:

```powershell
git clone https://github.com/hani-k07/emu32.git
Set-Location emu32
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m emu32
```

### Linux source checkout

On Ubuntu 24.04, install Qt's system libraries and Python dependencies first:

```bash
sudo apt-get update
sudo apt-get install git python3 python3-venv libegl1 libgl1 libxcb-cursor0 \
  libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxkbcommon0 libxkbcommon-x11-0 \
  libfontconfig1 libdbus-1-3
git clone https://github.com/hani-k07/emu32.git
cd emu32
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m emu32
```

Installation downloads dependencies. The app itself works offline.

## Usage and debugger

- **Compile** reports source errors in Messages. clicking one jumps to its line and known column.
- **Emulate** opens the debugger. **Single step** (F8), **Step over** (F10), **Run** (F9), **Stop** (Esc), **Run to cursor** (Ctrl+F8), and **Step back** (Shift+F8) control execution.
- **Source** and **Disassembly** follow IP or EIP. Click the source margin for breakpoints. Registers, Flags, Memory, Stack, Vars, Debug, CPU, and FPU show execution state.
- **Screen** shows simulated text. **Output** is copyable. **Input** queues responses that replay after Reset/Reload. **Send** supplies a live reply.
- **Record Run trace** captures individual steps more slowly. **Save trace** exports recent records.

## Options

Open **Help > Options** or use the Options toolbar button. The dialog groups editor behavior, keyword colors and style, fonts and panel backgrounds, tabs, line numbers, file associations, and application theme/limits. **Close** saves settings locally. **Reset** restores defaults. On Windows, **Associate .asm and .inc files** registers an open command for the current user. The button is disabled with an explanation on Linux.

## Project structure

- `src/emu32/assembler/` parses and encodes source.
- `src/emu32/emulator/` handles guest execution, memory, and history.
- `src/emu32/runtime/` implements DOS/BIOS services and Irvine32 routines.
- `src/emu32/gui/` contains the editor, debugger, and settings.
- `packaging/` contains the Windows installer, Linux desktop entry, and build configuration.

See [Architecture](ARCHITECTURE.md), [Security](SECURITY.md),
and [Verification results](VERIFICATION.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License and credits

GNU General Public License, version 2 or later. See [LICENSE](LICENSE).

Created by **Kareemullah** and **Umar**.
