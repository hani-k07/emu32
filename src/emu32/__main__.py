import sys
from pathlib import Path


def main() -> int:
    if getattr(sys, "frozen", False):
        from emu32.gui.settings import use_portable_home

        use_portable_home(Path(sys.executable).parent)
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
        if not files and not restored:
            if settings.get_bool("show_welcome", True):
                window.show_welcome()
            else:
                window.new_file_dialog()

    # After the event loop starts, so the window is on screen behind any dialog.
    QTimer.singleShot(0, start)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
