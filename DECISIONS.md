# Engineering decisions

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

Proposed wording for review: “Forge32 is created by Kareemullah and Umar. You may share
and modify the software under GPL-2.0-or-later. Describe modified builds accurately and
avoid presenting them as official Forge32 releases. The software license governs your
right to share and modify the software.”

## 2026-11-30 — Apply Forge32 branding in the existing interface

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
