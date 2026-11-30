# Security policy

Forge32 runs offline. It has no telemetry, update client, or remote crash reporting.

## Guest execution

Unicorn simulates the CPU and maps a fixed amount of guest memory. The flat IA-32 model
maps 64 KiB each for code and data, a 1 MiB stack, and two 4 KiB service pages. Existing
COM and EXE programs use a 64 KiB real-mode map. Unmapped accesses stop the guest with
a debugger error. Guest read ranges and service write permissions are checked before
calling the native binding.
DOS, BIOS, and library calls use local simulated services. Guest assembly has no API
for host files, sockets, or process creation.

Run and Step Over execute on a Qt worker. Run defaults to 100 million instructions and
reports when the program did not terminate within the budget. This is an instruction
budget. An input prompt can intentionally wait until the user responds or presses Stop.
The assembler caps source size, data allocation, and macro expansion. The Output tab
retains the first 256 Ki characters and a truncation marker, while the simulated screen
keeps updating. Recovery reads only numbered backups and confirms the destination on
the first save. If some backups cannot be loaded, Forge32 keeps the recovery files in
a separate directory. Local file checks reject existing symlinks and reparse points. They do
not defend against a concurrent same-user replacement of a checked path.

## Native code and releases

Unicorn, Keystone, and Capstone share the Forge32 process. A defect in a native dependency
can crash or compromise that process. The fixed guest maps and instruction budget are
teaching safeguards and do not provide operating-system isolation for hostile workloads.

Source code is public. Frozen builds use optimized bytecode and a release bootloader.
Linux builds strip native symbols. The Windows build uses release DLLs and excludes
separate debug symbol files. These choices reduce packaging overhead and debugging
metadata. They do not prevent inspection or decompilation. CI downloads dependencies and
publishes builds. Running and installing the application does not require a network.

## Supported versions

Only the latest release receives fixes. Please update before reporting a problem.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private report
instead: open the **Security** tab of this repository and choose **Report a vulnerability**.

Include the Forge32 version (Help > About), your operating system, and the smallest program
or file that shows the problem. You will get a reply as soon as the maintainer can read it,
and a fix is released as a normal version with a note in [CHANGELOG.md](CHANGELOG.md).
