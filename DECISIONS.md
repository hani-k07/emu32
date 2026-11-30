# Engineering decisions

## 2026-11-30 — Exact acceptance programs and project copyright

Keep the six programs supplied in the finalization brief as standalone regression
fixtures. Verify their exact register/memory results and instruction-limit outcome
without normalizing them into a different source structure. Existing course tests
continue to cover instruction families, malformed input and repeated sessions.

Add the project copyright for Kareemullah and Umar before the existing GPL text in
LICENSE. Retain the license document's own copyright and terms verbatim. Replacing
that legal notice with project names would misidentify the author of the license.
The proposed extra branding terms still require approval and are not applied here.

## 2026-11-30 — Primary .386 / org 100h classroom model

The latest specification requires the familiar ORG source structure with 32-bit
registers, loop counters and stack frames. Add ORG32_MODEL using Unicorn's 32-bit
instruction semantics at guest address 100h. Code and inline data share a bounded
64 KiB image, while the stack and simulated helper stubs have separate mappings.
This avoids prefix-dependent 16-bit LOOP/CALL behavior and makes CALL WriteDec and
DOS INT 21h available in the same source file. No guest OS setup is required.

The shared image is writable and executable because code and data may be interleaved.
Fresh block decoding handles mutable images. Keeping separate code/data pages would
change variable addresses and conflict with inline declarations. The fixed guest map
and service validation remain in force.

Use the exact requested structure in New, the main guide, and the primary example
group. The owner confirmed that older flat MASM/Irvine and 16-bit COM files remain
openable as compatibility modes, while .386 / org 100h is the default.

The latest brief requests the footer text Created by UaK. Use that text in the light
editor and regenerate screenshots from the actual application.

## 2026-11-30 — Classroom compatibility and restored emu32 branding

Use the supplied EMU386 Classroom source to compare working features and example
behavior. Implement the missing workflows in the existing Qt and Unicorn design.
The six supplied examples now execute without source changes. Flat programs without
an END target or main/_start entry begin at the first instruction, preserving the
setup before loop and procedure labels. Existing explicit entry points retain priority.

Keep the fast default Run path and offer per-step trace recording through an explicit
Debug option. UI notifications are throttled and console undo data has a 2 Mi-character
budget. The latest trace retains 100 records. Multiline Input scripts replay on Reset
and Reload, while live replies belong to the current run. Breakpoint editing is blocked
during execution to keep temporary Run to Cursor hooks consistent.

The owner requested the emu32 name and `by UnK` credit. Apply them to the interface,
README, distribution names, shortcuts and current docs. Earlier dated audit records
remain point-in-time evidence.

The owner requested the bright appearance shown in their reference screenshot. Make
the existing light palette the default and use it for the README screenshots. Its white
surfaces, pale blue headers, syntax colors, and yellow change highlights already match
that request. Options continues to save the selected theme.

Earlier decisions are recorded in the [historical engineering log](docs/decisions.md).

## 2026-11-30 — Bound work at the guest boundary

Keep Unicorn’s fixed memory maps and the Qt worker. Validate guest service read ranges
before calling the native binding, enforce page write permissions for guest services,
size data initializers before allocating, and bound
assembly expansion and the output transcript. Batch screen updates on the UI timer.
The debugger continues to share a `Session` with the worker. Moving compilation and
execution to a restricted process would also contain native crashes, but would require
new debugger transport and platform-specific containment. That design needs approval.

## 2026-11-30 — Validate selected files and recovered drafts

Accept explicitly selected local regular files, including files outside the checkout.
Reject link and reparse-point paths and cap source reads. Restrict recovery to numbered
backups in the recovery directory and require the first save to pass through the file
picker. Preserve incomplete recovery sets beside the active recovery directory. A
workspace allowlist would block legitimate source files from courses and drives.

## 2026-11-30 — Produce release builds without debug launchers

Use optimized Python bytecode and the release bootloader. Strip ELF symbols when building
on Linux. Windows uses the vendor release DLLs and excludes separate symbol files. Keep
the existing Windows CFG compatibility workaround documented in
[decision D45](docs/decisions.md). Rebuilding the native engines or changing the Windows
control-flow configuration requires separate compatibility testing.

## 2026-11-30 — Keep GPL-2.0-or-later and propose a separate branding statement

Retain the existing [license](LICENSE). GPLv2 section 6 limits further redistribution
restrictions, so a mandatory visible credit or logo clause would need a compatibility
review before any license change. The alternative is a separate statement against
misrepresentation of official builds, pending the maintainers’ approval.
[GNU GPL version 2, section 6](https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html)

Proposed wording for review: “emu32 is created by Kareemullah and Umar. You may share
and modify the software under GPL-2.0-or-later. Describe modified builds accurately and
avoid presenting them as official emu32 releases. The software license governs your
right to share and modify the software.”

## 2026-11-30 — Apply emu32 branding in the existing interface

Use an anvil silhouette inside a chip outline. The original SVG uses three colors and
keeps the wordmark separate so the mark reads at 16 pixels. Render app and packaging
icons from that source. Retain the package name, existing executable entry point,
Windows installer ID, and settings location so prior installs and project scripts
keep working. Add the product name to the menus, titles, CLI version, and installer.

Keep the existing panels and control positions. The editor status bar carries the
credit and build feedback. The debugger shows IP or EIP alongside the instruction count.
Diagnostics with a known token position move the cursor to its source column. A new
debugger layout or navigation design is outside this pass.

## 2026-11-30 — Verify a frozen Linux release alongside Windows

Use the same PyInstaller spec on both platforms. Linux CI tests the stripped build
offscreen and under X11. Publish the Windows ZIP and the Linux x86-64 tarball together
after verifying both archives. The Windows installer keeps the install path and
replaces old shortcuts that point to the same executable. Maintaining separate spec
files would duplicate dependency collection and self-test logic.

Collect versioned shared libraries alongside unversioned ones. The Linux Unicorn
binding loads `libunicorn.so.2`, which PyInstaller's default patterns missed. Install
the X11 support libraries before freezing so the X11 plugin's dependencies are present.

## 2026-11-30 — Exclude Qt 6.12.0 on Python 3.11

Ubuntu CI completed its tests before aborting during interpreter shutdown on both the
baseline and hardening commits. Exclude the affected Qt release on older Python versions
so the supported Python 3.11 job can use a working build. Removing Python 3.11 from CI
would leave classroom installations on that interpreter without coverage.
[Qt issue PYSIDE-3509](https://qt-project.atlassian.net/browse/PYSIDE-3509)

## 2026-11-30 — Keep credits and historical records accurate

Use Kareemullah and Umar in current project credits. Keep prior Git metadata,
historical decisions, and third-party notices. The repository checks still reject
attribution markers and local-only configuration. Theme checks apply to Python UI
code so the fixed-color vector mark can be shipped as a design asset.
