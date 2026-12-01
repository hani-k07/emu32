# Security policy

emu32 runs offline, with no telemetry, update client, analytics, or remote crash reporting.

## Guest boundary

Both classroom models use bounded guest memory. ORG32 has a fixed 64 KiB inline image,
a separate 1 MiB stack, and two 4 KiB service pages. ORG16 has a guest image below
E000h, a read/execute helper page at E000h, and a read/write stack page at F000h.
Code and inline variables share each image, which is writable and executable.
Programs can change their own guest memory, but cannot write the ORG16 helper page.
Guest addresses cannot name host Python memory or native pointers.

Unicorn executes guest instructions. DOS/BIOS interrupts and Irvine-style helpers
use simulated services. Guest code has no supported operation for opening host files,
network sockets, or host processes. Unknown services stop with a debugger error.
Guest service memory ranges are checked before the native binding allocates a buffer.

## Resource and input controls

Run and Step Over have instruction budgets and execute on a Qt worker. The default
limit is 100 million instructions and can be changed in Options. A program that does
not finish within its budget stops with a clear message. Keyboard input can wait
until the user supplies input or presses Stop.

Assembly input, data allocation and macro expansion have limits. The Output tab keeps
the first 256 Ki characters and a truncation marker. Console undo data has a 2 Mi-character
budget, retaining the most recent entry when necessary. Trace retention is 100 records
and worker trace notifications are throttled.

Source reads accept bounded local regular files and reject link/reparse paths and
parent-directory components. Recovery checks numbered backups, retains incomplete
recovery sets, and confirms a recovered draft's first save destination. A concurrent
same-user replacement between a path check and file open remains possible.

## Native libraries and public releases

Unicorn, Keystone and Capstone run in the desktop process. A native dependency defect
can crash or compromise that process. OS process isolation for those engines remains
a separate design decision. Instruction limits and guest maps do not guarantee
containment of defects in native libraries.

The source is public under GPL-2.0-or-later. Optimized bytecode, release bootloaders,
and stripped Linux symbols reduce release metadata. The Windows launcher has no
COFF symbols or separate debug-symbol files. Builds can still be inspected.
No secret, key or registration service is needed to run emu32.

CI downloads build dependencies and publishes artifacts. The installed application
runs without a network connection. Proposed branding terms are recorded in
[DECISIONS.md](DECISIONS.md) for maintainer approval.

## Reporting

The latest release receives fixes. Report a security issue through this repository's
Security tab using Report a vulnerability. Include the version from Help > About,
your operating system, and a small source program or file reproducing the issue.
Use the private report for security issues and the public issue tracker for ordinary bugs.
