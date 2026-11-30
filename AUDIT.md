# emu32 audit snapshots

## 2026-11-30 — ORG classroom structure follow-up

The earlier COM path accepted inline data and extended registers, but its CPU still
used 16-bit default instruction, loop and stack semantics. DOS services were present,
while built-in Irvine routines were attached only to flat programs. The default New
template and the student guide therefore did not express the requested primary model.

Add a dedicated ORG32 model selected by .386 plus org 100h. It starts at 100h,
executes with 32-bit defaults, keeps inline variable addresses in the image, and
attaches the DOS and Irvine services together. Update New, primary examples and
student guides to use this structure. The entry RET returns to an exit stub.

Course verification covers all register widths, carry, direct DD access, mixed DOS
and helper I/O, recursive stack parameters, 2D arrays, multiply/divide, logic,
shifts/rotates and REP strings. Safety checks include guest file-service rejection,
invalid memory, malformed source and an infinite loop. A 4,000-line program and 50
load/run/reset cycles exercise larger and repeated sessions. These tests cover
Python allocations and thread counts. Native-library containment remains limited
by their shared application process.

## 2026-11-30

This snapshot covers commit `5d6f99b` on `feat/b8-polish`, before the Forge32 changes.

### Emulator and debugger

- Python owns the assembler front end, session, simulated DOS/BIOS/Irvine32 services,
  and debugger. Keystone encodes machine instructions, Unicorn executes them, and
  Capstone disassembles them. All three engines run as native libraries in the app process.
- The PySide6 editor handles source tabs, compile errors, examples, and file operations.
  The emulator window shows source, disassembly, registers, flags, memory, stack,
  variables, watches, FPU state, and the simulated screen. `Session` connects both windows
  to the assembler and emulator without importing Qt.
- Run, Stop, Reset, Step, Step Over, Step Back, breakpoints, and a step delay are already
  implemented. Source and disassembly follow IP or EIP, and changed values are marked.
  Step Back uses bounded history and a full run clears it. Assembly diagnostics point to
  a source line, with no general column tracking. There is no host debugger attachment.

### Security and resource limits

- Flat IA-32 maps 64 KiB each for code and data, 1 MiB for stack, and two 4 KiB stub
  pages with separate read, write, and execute permissions. Existing COM and EXE source
  models use a 64 KiB real-mode map. Unmapped guest accesses become debugger errors.
- Run and Step Over execute on a `QThread` through bounded Unicorn chunks. The default
  run budget is 100 million instructions. Keyboard input can intentionally wait until a
  user responds or presses Stop. Compilation still runs in the UI process and thread.
- DOS and BIOS interrupts and library stubs implement guest screen, keyboard, and other
  supported services in Python. Source `INCLUDE` recognizes built-in names. The reviewed
  runtime paths do not forward guest operations to host file, socket, or process APIs.
  A fault in a native engine can still affect the whole application process.
- Data definitions and structure repetition can allocate buffers before the final size
  check. Preprocessor limits cover macro depth and an individual `WHILE`, while nested
  expansion and guest output still need aggregate bounds. File open resolves links and
  recovery joins filenames from its manifest without checking folder containment.
- Runtime search found no automatic telemetry or update client. About and Welcome have
  external links a user can open. The self-test intercepts socket calls. Release CI uses
  the network to obtain dependencies and publish artifacts. The shipped application and
  local runtime are a separate concern.

### Repository and assets

- The repository includes README, CONTRIBUTING, SECURITY, a GPL-2.0-or-later license,
  and third-party notices. Project metadata, About, and recent commits identify the
  maintainer by the `hani-k07` account name. The existing license and dependency notices
  include upstream legal attributions.
- `src/emu32/gui/logo.py` renders the original icon at 16 through 256 pixels and produces
  SVGs under `docs/images/`. `scripts/make_icon.py` produces the multi-size ICO and Inno
  Setup bitmap sizes. PyInstaller consumes these generated assets. Release builds target
  Windows. The CI test matrix also covers Linux.
- The Windows baseline passed all 515 pytest/pytest-qt tests, the offscreen self-test,
  Ruff lint and format, repository rules, and theme contrast checks. The pytest working
  directory for temporary files was set explicitly within the workspace.
- Ruff's `S` rules reported a theme invariant assertion and a non-cryptographic random
  generator used to simulate a guest library routine. Neither finding indicates a guest
  boundary failure. The native engines are installed as binary dependencies, so this
  Python check cannot inspect their native memory safety.
