<img src="docs/images/logo.svg" alt="" width="72">

# Forge32

**Learn 32-bit x86 assembly by watching it run.**

## What is Forge32?

Forge32 is an open-source desktop emulator for students and instructors in computer
organization and assembly courses. Write and assemble source in the editor, then
watch registers, flags, and memory as each instruction runs. It supports flat 32-bit
IA-32 and common MASM/Irvine32 course programs. If you learned with EMU8086, you can
also open familiar `org 100h` COM lab sources in the existing real-mode model.

## Screenshots

![Forge32 editor with the sum-array example and a successful compile](docs/images/forge32-editor.png)

![Forge32 debugger with registers, memory, source, and flags at a breakpoint](docs/images/forge32-debugger.png)

## Features

- Flat 32-bit x86 execution and familiar EMU8086-style syntax for existing COM labs.
- MASM directives, Irvine32 console routines, and built-in examples.
- Single step, Step Over, Run, breakpoints, Reset, and Step Back.
- Registers, flags, memory, stack, disassembly, FPU, and simulated screen views.
- Simulated execution with fixed guest memory and a configurable instruction budget.
- Fully offline on Windows and Linux.

## Installation

### Windows

Download the Windows ZIP from [GitHub Releases](https://github.com/hani-k07/emu32/releases).
Extract it, then run the installer. Older releases use the former product name in the
download filename. The installer and portable executable retain their original filenames.
Replace `<version>` with the downloaded version before running these commands.

```powershell
Expand-Archive -LiteralPath '.\Forge32-<version>-windows.zip' -DestinationPath '.\Forge32'
Start-Process -FilePath '.\Forge32\emu32-setup.exe'
```

To run without installing, use the portable executable from the same ZIP.

```powershell
.\Forge32\portable\emu32.exe
```

To run the checkout from source, install Git and Python 3.11 or newer.

```powershell
git clone https://github.com/hani-k07/emu32.git
Set-Location emu32
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\forge32.exe
```

### Linux

Releases that include a Linux build provide an x86-64 tarball and SHA-256 file.
Download both files from [GitHub Releases](https://github.com/hani-k07/emu32/releases).
The release is built on Ubuntu 24.04.

```bash
sha256sum --check 'Forge32-<version>-linux-x86_64.tar.gz.sha256'
tar -xzf 'Forge32-<version>-linux-x86_64.tar.gz'
./Forge32/forge32
```

To add a desktop launcher, keep the extracted folder where you intend to run it and
place the launcher on your desktop session's PATH. On Ubuntu you may need to sign out
and back in after creating the user bin directory.

```bash
install -d "$HOME/.local/bin" "$HOME/.local/share/applications" \
  "$HOME/.local/share/icons/hicolor/256x256/apps"
ln -s "$(realpath Forge32/forge32)" "$HOME/.local/bin/forge32"
install -m 644 Forge32/forge32.desktop "$HOME/.local/share/applications/forge32.desktop"
install -m 644 Forge32/forge32.png "$HOME/.local/share/icons/hicolor/256x256/apps/forge32.png"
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
.venv/bin/forge32
```

The installation commands download dependencies. The application runs offline after
installation.

## Quick Start

Choose **New**, select **32-bit flat**, replace the template with the program below,
then select **Compile** and **Emulate**.

```asm
INCLUDE Irvine32.inc
.code
main PROC
    mov eax, 40
    add eax, 2
    call WriteDec
    call Crlf
    ret
main ENDP
END main
```

Press **Single step** twice. EAX should read `0000002A`. Press **Run** to finish.
The **Screen** panel should show:

```text
42
```

For an existing `org 100h` lab, select **COM** or leave the model on **Auto**.

```asm
org 100h
mov eax, 40
add eax, 2
ret
```

Compile, emulate, and step twice. The EAX value is `0000002A` in the 32-bit
register column. This program has no screen output. COM runs in real mode and
can use EAX on the simulated 386.

## Usage / Debugger Guide

- **Single step** executes one instruction. **Step Over** in the Debug menu runs
  through a procedure call and pauses on return or an earlier breakpoint.
- **Run** continues from IP or EIP. It pauses at a breakpoint or instruction limit.
  **Stop** pauses a running program or cancels pending keyboard input.
- Click the margin beside a source line to toggle a **breakpoint**. The **Source**
  and **Disassembly** panels mark where execution will resume.
- **Step back** restores state recorded by a single step. **Reset** starts the same
  program from its entry point.
- **Registers** shows full and partial register values. **Flags** shows the current
  status bits and their meanings. Changed values are highlighted after a step.
- **Memory** shows bytes around an address or named variable. **Stack** follows the
  stack pointer. **Screen** shows the guest display and accepts simulated input.

For classroom setup and more starter material, see the [instructor guide](docs/classroom.md).

## Project Structure

```text
src/emu32/
  assembler/   Source parsing, MASM expansion, and machine-code encoding
  emulator/    Unicorn execution, guest memory access, and step history
  runtime/     Simulated DOS, BIOS, Irvine32, and console services
  gui/         PySide6 editor, debugger, and tools
  examples/    COM, EXE, and flat IA-32 source examples
  help/        Bundled offline documentation
  session.py   Assembler and debugger controller
packaging/     PyInstaller, Windows installer, and Linux desktop entry
tests/         Emulator, assembly, classroom, and GUI tests
```

Read the [architecture](ARCHITECTURE.md) and [session flow](FLOW.md) for details.

## Security & Sandboxing

The guest CPU operates inside fixed simulated memory. Instruction limits bound a run,
and DOS, BIOS, and Irvine32 services provide simulated I/O. Native engine libraries
share the desktop process, so guest safeguards do not provide OS-level containment.
See [SECURITY.md](SECURITY.md) for full details.

## Roadmap

- Continue verifying IA-32 classroom compatibility and offline packages.
- Consider process isolation for native engines.
- Consider new 16-bit work later. Existing COM and EXE compatibility remains available.

See [ROADMAP.md](ROADMAP.md) for scope and decisions that need maintainer approval.

## Contributing

Bug reports, fixes, and original classroom examples are welcome. Follow the local
test and formatting steps in [CONTRIBUTING.md](CONTRIBUTING.md).

## License

GNU General Public License, version 2 or later. See [LICENSE](LICENSE).

## Credits

Created by **Kareemullah** and **Umar**.
