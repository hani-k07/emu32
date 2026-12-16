# PyInstaller build of the Windows program folder.
# Run from the repository root:
#   python scripts/make_icon.py build/emu32.ico
#   python scripts/make_icon.py build/wizard    (images for the installer)
#   pyinstaller --noconfirm --distpath build/dist --workpath build/work packaging/emu32.spec
# The result, build/dist/emu32, is both the portable folder and the installer's source.
import os
import sys
from runpy import run_path

from PyInstaller.utils.hooks import (
    PY_DYLIB_PATTERNS,
    collect_dynamic_libs,
    collect_submodules,
)

root = os.path.abspath(os.path.join(SPECPATH, ".."))  # noqa: F821 - set by PyInstaller
is_windows = sys.platform == "win32"
is_linux = sys.platform.startswith("linux")
metadata = run_path(os.path.join(root, "src", "emu32", "__init__.py"))
version_info = None
if is_windows:
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo,
        StringFileInfo,
        StringStruct,
        StringTable,
        VarFileInfo,
        VarStruct,
        VSVersionInfo,
    )

    version = metadata["__version__"]
    version_parts = (*map(int, version.split(".")), 0)
    strings = {
        "CompanyName": metadata["AUTHORS"],
        "FileDescription": metadata["DESCRIPTION"],
        "FileVersion": version,
        "LegalCopyright": metadata["COPYRIGHT"],
        "OriginalFilename": "emu32.exe",
        "ProductName": metadata["PRODUCT_NAME"],
        "ProductVersion": version,
    }
    version_info = VSVersionInfo(
        ffi=FixedFileInfo(filevers=version_parts, prodvers=version_parts),
        kids=[
            StringFileInfo(
                [StringTable("040904B0", [StringStruct(key, value) for key, value in strings.items()])]
            ),
            VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),
        ],
    )

# The engines load their DLL from their own package folder, so keep that layout.
# Unicorn also imports its architecture modules by name at run time.
engine_libraries, engine_modules = [], []
for package in ("keystone", "unicorn", "capstone"):
    engine_libraries += collect_dynamic_libs(
        package, search_patterns=[*PY_DYLIB_PATTERNS, "lib*.so.*"]
    )
    engine_modules += collect_submodules(package)

analysis = Analysis(  # noqa: F821
    [os.path.join(root, "packaging", "launch.py")],
    pathex=[os.path.join(root, "src")],
    binaries=engine_libraries,
    hiddenimports=engine_modules,
    datas=[(os.path.join(root, "src", "emu32", "gui", "emu32.svg"), "emu32/gui")],
    excludes=["tkinter", "unittest", "pytest", "pydoc"],
    optimize=1,
)
pyz = PYZ(analysis.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name=metadata["PRODUCT_NAME"],
    version=version_info,
    icon=os.path.join(root, "build", "emu32.ico") if is_windows else None,
    debug=False,
    strip=is_linux,
    # EMU32_CONSOLE=1 builds with a console window, to see errors while debugging a build.
    console=os.environ.get("EMU32_CONSOLE") == "1",
    upx=False,
)
COLLECT(  # noqa: F821
    exe,
    analysis.binaries,
    analysis.datas,
    name="emu32",
    strip=is_linux,
    upx=False,
)

# Unicorn recovers from some memory faults with longjmp. With Control Flow Guard on, Windows
# rejects that jump and ends the process (0xC0000409). python.exe is built without CFG, so the
# launcher is set to match. See docs/decisions.md D45.
import struct  # noqa: E402

if is_windows:
    launcher = os.path.join(DISTPATH, "emu32", "emu32.exe")  # noqa: F821
    with open(launcher, "r+b") as file:
        image = bytearray(file.read())
        header = struct.unpack_from("<I", image, 0x3C)[0]
        if image[header : header + 4] != b"PE\0\0":
            raise ValueError("not a PE file")
        field = header + 24 + 70  # OptionalHeader.DllCharacteristics
        flags = struct.unpack_from("<H", image, field)[0]
        struct.pack_into("<H", image, field, flags & ~0x4000)  # IMAGE_DLLCHARACTERISTICS_GUARD_CF
        file.seek(0)
        file.write(image)
