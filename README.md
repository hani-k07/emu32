<img src="docs/images/logo.svg" alt="emu32 chip and anvil logo" width="72">

# emu32

Learn x86 assembly in a bright, offline classroom debugger. Choose 16-bit or 32-bit in the app; write the same `org 100h` source shape in either mode.

## What is this?

emu32 is a desktop tool for computer organization and assembly labs. Select **16-bit** for AX, BX, CX and classic 8086-style stack and loop behavior, or **32-bit** for EAX, EBX, ECX and 32-bit arithmetic. Programs start with `org 100h`, use labels and inline `DB`/`DW`/`DD` data, and finish with a plain `ret`. Assemble, step, run, and inspect registers, flags, memory, stack, source, and output without a network connection.

## Screenshots

![Light editor showing the 32-bit mode selector, directive-free source, and Created by UaK](docs/images/emu32-editor.png)

![Debugger showing registers, memory, disassembly, source, and simulated output](docs/images/emu32-debugger.png)

![Options dialog with editor behavior, syntax colors, fonts, tabs, and line numbers](docs/images/emu32-options.png)

## Features

- Toolbar **Mode** selector with 16-bit and 32-bit classroom modes. The selected mode determines register width; source files do not need `.386` or `.MODEL`.
- Inline `DB`, `DW`, and `DD` data before or after instructions. Labels, arrays, procedures via `CALL`/`RET`, and stack parameters work without section headers.
- 8/16-bit arithmetic in both modes and 32-bit arithmetic in 32-bit mode, including carry, overflow, `ADC`/`SBB`, logic, jumps, nested `LOOP`, shifts, multiply/divide, and string instructions.
- Simulated DOS character and string I/O, plus `WriteString`, `WriteInt`, `WriteDec`, `WriteChar`, `ReadInt`, `ReadString`, and `Crlf`.
- Single step, Step over, Run to cursor, breakpoints, Step back, editable flags, input scripts, and trace export.
- Options for theme, source font, syntax foreground/background/style, indentation, tabs, line numbering, and Windows file associations. Settings are local.
- Fixed guest memory and instruction budgets, a worker thread for Run, autosave recovery, and bundled help.

## Installation

The retained [v0.16.1 GitHub release](https://github.com/hani-k07/emu32/releases/tag/v0.16.1) has a Windows ZIP. It predates the mode and Options changes shown in this README. For the current code, run this branch from source until a new release is published.

### Windows source checkout

Install Git and Python 3.11 or newer, then run:

```powershell
git clone -b feat/b8-polish https://github.com/hani-k07/emu32.git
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
git clone -b feat/b8-polish https://github.com/hani-k07/emu32.git
cd emu32
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m emu32
```

Installation downloads dependencies. The app itself works offline.

## Quick Start

Choose **File > New**, select **32-bit classroom program**, and keep **32-bit** in the toolbar Mode box. Paste this program:

```asm
org 100h
mov esi, offset nums
mov ecx, 3
xor eax, eax
again:
    add al, [esi]
    inc esi
    loop again
mov RESULT, al
ret
nums   DB 2, 3, 7
RESULT DB ?
```

Press **F5** to Compile and **Ctrl+F5** to Emulate. Press **F9** to Run. `AL` and `RESULT` both finish as `0Ch` (12); the program prints nothing.

For **16-bit**, choose **16-bit** in the Mode box and use the same structure with the 16-bit register names:

```asm
org 100h
mov si, offset nums
mov cx, 3
xor ax, ax
again:
    add al, [si]
    inc si
    loop again
mov RESULT, al
ret
nums   DB 2, 3, 7
RESULT DB ?
```

Again `AL = 0Ch` and `RESULT = 0Ch`. Writing `EAX` in 16-bit mode produces an error that names the register and active mode. For a DWORD in 32-bit mode, `mov eax, NUM1` loads all 32 bits directly.

## Usage and debugger

- **Compile** reports source errors in Messages; clicking one jumps to its line and known column.
- **Emulate** opens the debugger. **Single step** (F8), **Step over** (F10), **Run** (F9), **Stop** (Esc), **Run to cursor** (Ctrl+F8), and **Step back** (Shift+F8) control execution.
- **Source** and **Disassembly** follow IP or EIP. Click the source margin for breakpoints. Registers, Flags, Memory, Stack, Vars, Debug, CPU, and FPU show execution state.
- **Screen** shows simulated text. **Output** is copyable. **Input** queues responses that replay after Reset/Reload; **Send** supplies a live reply.
- **Record Run trace** captures individual steps more slowly; **Save trace** exports recent records.

## Options

Open **Help > Options** or use the Options toolbar button. The dialog groups editor behavior, keyword colors and style, fonts and panel backgrounds, tabs, line numbers, file associations, and application theme/limits. **Close** saves settings locally; **Reset** restores defaults. On Windows, **Associate .asm and .inc files** registers an open command for the current user. The button is disabled with an explanation on Linux.

## Project structure

```text
src/emu32/
  assembler/       Source parsing, data layout, encoding and diagnostics
  emulator/        Guest CPU, memory checks, run limits and history
  runtime/         Simulated DOS/BIOS services and classroom helpers
  gui/             Editor, debugger, Options, themes and original icon
  examples/org16/  16-bit classroom examples
  examples/org32/  32-bit classroom examples
  help/            Offline guides
  session.py       Compilation and debugger controller
tests/             Engine, UI, safety, acceptance and stress tests
packaging/         Windows installer, Linux desktop entry and PyInstaller spec
scripts/           Icon, contrast and repository checks
```

See [ARCHITECTURE.md](ARCHITECTURE.md) and [FLOW.md](FLOW.md).

## Security and sandboxing

Guest instructions use mapped emulator memory and simulated services; unsupported file operations do not reach the host. An instruction budget stops infinite loops and Run uses a Qt worker thread. Unicorn, Keystone, and Capstone are native libraries inside the app process, so a native library fault can still affect the app. See [SECURITY.md](SECURITY.md).

## Testing

Install the development dependencies and run the full suite:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

The suite covers the two exact array-and-loop programs, mode mismatch, arithmetic, instruction families, DOS/helpers, malformed source, memory faults, infinite loops, large programs, and repeated sessions. Qt UI tests use an offscreen platform.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for platform checks, native process isolation, and decisions that need maintainer approval.

## Contributing

Original examples and fixes are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for formatting and verification commands.

## License

GNU General Public License, version 2 or later. See [LICENSE](LICENSE).

## Credits

Created by **Kareemullah** and **Umar**.
