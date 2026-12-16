# emu32 v0.17.0 update verification

| Check | Result |
| --- | --- |
| Existing assembler, MASM, CPU, DOS, runtime and debugger session suite | 230 passed before the test files were removed. |
| New File and mode selection | Both modes were selectable on every invocation. Cancel preserved open tabs. The toolbar followed the selected tab. |
| File mode and recovery | A saved 16-bit file reopened in 16-bit mode. Autosave restored a 32-bit Irvine32 tab with its mode intact. |
| Directive-free Irvine32 | A blank 32-bit tab compiled and ran code with data declarations before and between instructions. String output, integer input, and a write to a declared variable matched expectations. |
| Source mapping | A breakpoint stopped on its original source line. An invalid instruction reported its original line. Data declarations did not become executable lines. |
| Compatibility | An explicit MASM source using Irvine32 and ExitProcess ran. A legacy 32-bit ORG source ran. A 16-bit DOS tab compiled with its original layout. |
| Repository checks | Ruff lint, Ruff formatting and the repository rules check passed. The current tree contains neither tracked test suites nor bundled example, tutorial or lab source files. |
| Windows portable ZIP | The application built with PyInstaller, returned successfully from `--version`, and stayed open after launching offscreen. The ZIP passed an integrity check and contained no bundled examples, tutorials, lab material or test fixtures. |
| Python wheel | Built offline and inspected. It contained the application icon and no examples, tutorials or test suites. |

Local verification ran on Windows. The Windows build uses the existing v0.17.0 version.
The release pipeline builds the Windows installer and Linux archive and verifies their
checksums before publication.
