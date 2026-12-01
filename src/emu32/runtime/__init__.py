"""Console I/O for programs: DOS and BIOS interrupt services and the library routines."""

from emu32.emulator import Emulator
from emu32.runtime import library_routines
from emu32.runtime.console import Console, InputCancelled
from emu32.runtime.services_bios import handle_int10, handle_int16
from emu32.runtime.services_int21 import handle_int21


def attach(emu: Emulator, console: Console) -> dict[str, int]:
    """Connect console services to an emulator, for this and every later load.

    Returns the library routine addresses to pass to the assembler as externals.
    """
    if emu.mode.key in ("org16", "org32"):
        emu.interrupt_handlers[0x20] = lambda e: e.fail(
            "use RET to end the classroom program", e.register(e.mode.instruction_pointer) - 2
        )
    else:
        emu.interrupt_handlers[0x20] = lambda e: e.exit_program(0)
    emu.interrupt_handlers[0x21] = lambda e: handle_int21(e, console)
    emu.interrupt_handlers[0x10] = lambda e: handle_int10(e, console)
    emu.interrupt_handlers[0x16] = lambda e: handle_int16(e, console)
    if not emu.mode.is_16bit or emu.mode.key == "org16":
        emu.setup_hooks.append(lambda e: library_routines.install(e, console))
        return library_routines.routine_addresses(emu.mode)
    return {}


__all__ = ["Console", "InputCancelled", "attach"]
