<img src="docs/images/logo.svg" alt="emu32 chip and anvil logo" width="72">

# **emu32**

Learn 32-bit assembly with the classic org 100h classroom workflow.

## What is emu32?

emu32 is an offline desktop tool for students learning computer organization and assembly.
Write a short program beginning with `.386` and `org 100h`, then compile and step
through it while inspecting registers, flags, memory, and the stack. The familiar
EMU8086-style source structure works with full EAX-family registers and 32-bit
arithmetic, loop counters, and procedure calls. DOS I/O and built-in Irvine-style
helpers are available inside the same program, with a plain RET at the end.

## Screenshots

![emu32 light editor with an ORG classroom program](docs/images/emu32-editor.png)

![emu32 debugger showing registers, source, flags and memory](docs/images/emu32-debugger.png)

## Features

- `.386` and `org 100h`, inline DB/DW/DD variables, labels, CALL/RET, and stack arguments.
- EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, EIP and EFLAGS, with 16-bit and byte aliases.
- MOV, LEA, 8/16/32-bit ADD/SUB, ADC/SBB, carry/overflow flags, and Boolean operations.
- Conditional jumps, nested loops, LOOP/LOOPE/LOOPNE, and recursive procedures.
- 1D/2D arrays, scaled indexing, shifts/rotates, MUL/IMUL and DIV/IDIV.
- MOVSB/MOVSW/MOVSD, CMPS and SCAS, with REP/REPE/REPNE.
- Simulated DOS character/string I/O and callable WriteString, WriteInt, WriteDec,
  WriteChar, ReadInt, ReadString, Crlf, and other classroom helpers.
- Single step, Step over, Run to cursor, breakpoints, Step back, and optional Run tracing.
- Queued input scripts, editable flags, trace export, and source diagnostics.
- Bright light theme, detachable panels, autosave recovery, and bundled offline help.
- Fixed guest memory, instruction budgets, worker execution, and Windows/Linux packages.

## Installation

### Windows

Download the Windows ZIP from [GitHub Releases](https://github.com/hani-k07/emu32/releases).
Extract it, then run the installer. Older releases use the former product name in the
download filename. The installer and portable executable retain their original filenames.
Replace `<version>` with the downloaded version before running these commands.

```powershell
Expand-Archive -LiteralPath '.\emu32-<version>-windows.zip' -DestinationPath '.\emu32'
Start-Process -FilePath '.\emu32\emu32-setup.exe'
```

To run without installing, use the portable executable from the same ZIP.

```powershell
.\emu32\portable\emu32.exe
```

To run the checkout from source, install Git and Python 3.11 or newer.

```powershell
git clone https://github.com/hani-k07/emu32.git
Set-Location emu32
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\emu32.exe
```

### Linux

Releases that include a Linux build provide an x86-64 tarball and SHA-256 file.
Download both files from [GitHub Releases](https://github.com/hani-k07/emu32/releases).
The release is built on Ubuntu 24.04.

```bash
sha256sum --check 'emu32-<version>-linux-x86_64.tar.gz.sha256'
tar -xzf 'emu32-<version>-linux-x86_64.tar.gz'
./emu32/emu32
```

To add a desktop launcher, keep the extracted folder where you intend to run it and
place the launcher on your desktop session's PATH. On Ubuntu you may need to sign out
and back in after creating the user bin directory.

```bash
install -d "$HOME/.local/bin" "$HOME/.local/share/applications" \
  "$HOME/.local/share/icons/hicolor/256x256/apps"
ln -s "$(realpath emu32/emu32)" "$HOME/.local/bin/emu32"
install -m 644 emu32/emu32.desktop "$HOME/.local/share/applications/emu32.desktop"
install -m 644 emu32/emu32.png "$HOME/.local/share/icons/hicolor/256x256/apps/emu32.png"
```

For a source checkout on Ubuntu 24.04, install the Qt system libraries and Python
dependencies, then launch from its virtual environment.

```bash
sudo apt-get update
sudo apt-get install git python3 python3-venv libegl1 libgl1 libxcb-cursor0 \
  libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxkbcommon0 libxkbcommon-x11-0 \
  libfontconfig1 libdbus-1-3
git clone https://github.com/hani-k07/emu32.git
cd emu32
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/emu32
```

The installation commands download dependencies. The application runs offline after
installation.

## Quick Start

Choose **File > New**, keep **32-bit classroom program** selected, and press OK.
Paste this program in the editor.

```asm
.386
org 100h

mov ecx, 5
mov eax, 0

again:
    add eax, ecx
    loop again

ret

NUM1   DD 12345678H
NUM2   DD 87654321H
RESULT DD ?
```

Press **F5** to Compile, then **Ctrl+F5** to Emulate. Press **F8** to execute one
instruction or **F9** to Run. At the end EAX is `0000000F` (15), ECX is zero,
and the program has terminated. This example changes registers and prints no text.

To load a DWORD variable, write `mov eax, NUM1`. To store EAX, write
`mov RESULT, eax`. Data may appear between instructions if control flow jumps over it.

DOS output and Irvine helpers use the same structure.

```asm
.386
org 100h

mov ah, 09h
mov dx, offset message
int 21h
mov eax, 42
call WriteDec
call Crlf
ret

message db 'Answer: $'
```

The Output tab shows `Answer: 42` followed by a newline. Built-in helpers require no
external include file or library installation.

Existing flat MASM/Irvine and 16-bit COM/EXE files remain openable through compatibility
modes. New classroom programs use the default .386 / org 100h template.

## Usage / Debugger Guide

- **Compile** validates and assembles the current tab. Click a diagnostic to reach its
  source line and its column when the parser can identify that position.
- **Emulate** opens the debugger with the compiled program.
- **Single step** (F8) executes an instruction. **Step over** (F10) runs through a call.
- **Run** (F9) continues until exit, a breakpoint, a guest error, or the instruction limit.
  **Stop** (Esc) pauses execution and cancels a pending input wait.
- **Run to cursor** (Ctrl+F8) stops before the instruction selected in Source.
- **Step back** (Shift+F8) restores recorded state, consumed input, and cleared output.
  **Reset** restarts the loaded program. **Reload** recompiles the source.
- **Registers** shows full values and aliases. Double-click a main register to edit it.
  **Flags** shows status bits. Double-click a flag while paused to toggle it.
- **Source** and **Disassembly** track the next instruction. Click a source margin to
  toggle a breakpoint. IP/EIP is also displayed in the status bar.
- **Memory** shows bytes at an address or variable. **Stack** follows ESP. **Vars**
  shows named data. **Debug** lists breakpoints and watch expressions.
- **Screen** shows simulated text, **Output** provides a copyable transcript, and
  **Input** queues a script with one response per line. Reset and Reload replay queued
  scripts. The live Send field supplies a response to the current run.
- **Aux** lists recent trace records. **Record Run trace** records Run at single-step
  granularity and runs more slowly. The latest 100 records can be saved with **Save trace**.
- **CPU** illustrates fetch/decode/execute. **FPU** shows x87 state. Calculator,
  Converter, ASCII table, and Help are available from the existing menus.

## Project Structure

```text
src/emu32/
  assembler/     Source parsing, data layout and machine-code encoding
  emulator/      Guest execution, memory validation and undo history
  runtime/       Simulated DOS, BIOS, Irvine helpers and console
  gui/           PySide6 editor, debugger, theme and original SVG icon
  examples/org32/ Primary classroom programs
  help/          Offline student guides
  session.py     Compilation and debugger controller
tests/           CPU, parser, debugger, safety, GUI and stress tests
packaging/       Windows installer, PyInstaller spec and Linux desktop entry
scripts/         Style, contrast and icon tools
```

See [ARCHITECTURE.md](ARCHITECTURE.md) and [FLOW.md](FLOW.md).

## Security & Sandboxing

Instructions execute against a simulated CPU and fixed guest mappings. Supported
interrupts provide simulated services, and an instruction budget stops runaway code.
Native engine libraries share the desktop process, so their defects can affect the
application. See [SECURITY.md](SECURITY.md) for the boundaries and resource limits.

## Testing

Install the development dependencies and run the full suite with one command.

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

The suite covers the ORG skeleton, instruction families, recursive procedures, mixed
DOS/helper I/O, malformed input, memory faults, infinite loops, a 4,000-line program,
and repeated load/run/reset cycles. Qt tests run offscreen.
The six exact acceptance programs are retained in `tests/test_requested_programs.py`.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for outstanding platform work, native process isolation,
and decisions requiring maintainer approval.

## Contributing

Original examples, bug reports and fixes are welcome. Follow the formatting and
verification commands in [CONTRIBUTING.md](CONTRIBUTING.md).

## License

GNU General Public License, version 2 or later. See [LICENSE](LICENSE).

## Credits

Created by **Kareemullah** and **Umar**.
