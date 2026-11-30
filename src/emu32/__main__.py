import os
import sys
from pathlib import Path


def forbid_network() -> list[str]:
    """Make every network connection attempt fail, and record it. emu32 works offline, so
    the self-test fails if anything in the program tries to connect."""
    import socket

    attempts: list[str] = []

    def refuse(*args, **kwargs):
        attempts.append(repr(args[1:] if args and isinstance(args[0], socket.socket) else args))
        raise OSError("emu32 works offline; a network connection was attempted")

    socket.socket.connect = refuse
    socket.socket.connect_ex = refuse
    socket.create_connection = refuse
    socket.getaddrinfo = refuse
    return attempts


def self_test() -> int:
    """Check a built copy works without showing a window: assemble and run an example,
    create both windows offscreen. Exit code 0 means it passed (used by the release build).
    A failure is written to emu32.log in the app-data folder, since a windowed program has
    no console."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import faulthandler
    import traceback

    from emu32.gui.errors import log_path, write_log

    # A crash in native code leaves no Python traceback; this records where it happened.
    crash_log = log_path().open("a", encoding="utf-8")
    faulthandler.enable(file=crash_log)

    attempts = forbid_network()
    try:
        from importlib import resources

        from PySide6.QtWidgets import QApplication

        from emu32.gui.editor_window import EditorWindow, examples
        from emu32.gui.emulator_window import EmulatorWindow
        from emu32.gui.logo import app_icon
        from emu32.session import Session

        # One COM and one 32-bit example; the list also proves every folder was packaged.
        groups = {example.group for example in examples()}
        if groups != {"org32", "com", "exe", "flat"}:
            write_log(f"self-test: example folders found: {sorted(groups)}")
            return 1
        folder = resources.files("emu32") / "examples"
        for name, expected in (
            ("org32/array_sum.asm", "150\n"),
            ("com/sum_array.asm", "Sum: 100"),
            ("flat/sum_array.asm", "Sum: 100\n"),
        ):
            source = (folder / name).read_text(encoding="utf-8")
            session = Session()
            session.load(source)
            session.run()
            output = session.console.output()
            if output != expected:
                write_log(f"self-test: {name} printed {output!r}")
                return 1
        app = QApplication([])
        icon = app_icon()
        if icon.isNull() or icon.pixmap(32, 32).toImage().pixelColor(16, 16).alpha() == 0:
            write_log("self-test: the application icon did not render")
            return 1
        app.setWindowIcon(icon)
        editor, emulator = EditorWindow(), EmulatorWindow()
        ok = emulator.load_source(source) and editor.act["compile"].isEnabled()
        emulator.shutdown()
        app.quit()
        if not ok:
            write_log("self-test: the windows did not load the example")
            return 1
        if attempts:
            write_log(f"self-test: network connections were attempted: {attempts}")
            return 1
        write_log("self-test: passed")
        return 0
    except Exception:  # noqa: BLE001 - every failure must end up in the log
        write_log("self-test failed:\n" + traceback.format_exc())
        return 1


def main() -> int:
    if getattr(sys, "frozen", False):
        from emu32.gui.settings import use_portable_home

        use_portable_home(Path(sys.executable).parent)
    if "--self-test" in sys.argv[1:]:
        return self_test()

    from emu32 import PRODUCT_NAME, __version__

    if sys.argv[1:] == ["--version"]:
        print(f"{PRODUCT_NAME} {__version__}")
        return 0

    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from emu32.gui import settings, theme
    from emu32.gui.editor_window import EditorWindow
    from emu32.gui.errors import install_excepthook
    from emu32.gui.logo import app_icon

    app = QApplication(sys.argv)
    app.setApplicationName("emu32")
    app.setApplicationDisplayName(PRODUCT_NAME)
    app.setDesktopFileName("emu32")
    app.setWindowIcon(app_icon())
    install_excepthook()
    theme.apply(settings.get_str("theme", theme.DEFAULT_THEME))
    window = EditorWindow()
    window.show()
    files = [arg for arg in sys.argv[1:] if not arg.startswith("-")]

    def start() -> None:
        restored = window.restore_autosave()
        for path in files:
            window.open_file(path)
        if not files and not restored and settings.get_bool("show_welcome", True):
            window.show_welcome()
        if not window.documents():
            window.add_document("")  # ready to type, with line numbers, like a new file

    # After the event loop starts, so the window is on screen behind any dialog.
    QTimer.singleShot(0, start)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
