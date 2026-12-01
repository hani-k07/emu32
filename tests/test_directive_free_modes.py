"""The two classroom modes use the same directive-free source shape."""

import pytest

from emu32.assembler import AssemblyError
from emu32.cpu_mode import ORG16_MODEL, ORG32_MODEL
from emu32.emulator import StopReason
from emu32.gui import settings
from emu32.gui.editor_window import EditorWindow
from emu32.gui.emulator_window import EmulatorWindow
from emu32.session import Session


@pytest.mark.parametrize(
    "mode,index,counter,accumulator",
    [
        (ORG32_MODEL, "esi", "ecx", "eax"),
        (ORG16_MODEL, "si", "cx", "ax"),
    ],
    ids=["32-bit", "16-bit"],
)
def test_exact_db_array_loop_without_sections(mode, index, counter, accumulator):
    source = f"""org 100h

mov {index}, offset nums
mov {counter}, 3
xor {accumulator}, {accumulator}

again:
    add al, [{index}]
    inc {index}
    loop again

mov RESULT, al
ret

nums   DB 2, 3, 7
RESULT DB ?
"""
    session = Session(max_steps=1000)
    session.model_override = mode
    session.load(source)
    result = session.run()
    assert result.reason is StopReason.EXITED, result.message
    assert session.emulator.register("AL") == 0x0C
    assert session.evaluate("RESULT") == 0x0C


def test_32_bit_register_is_rejected_in_16_bit_mode():
    session = Session()
    session.model_override = ORG16_MODEL
    with pytest.raises(AssemblyError, match=r"EAX.*16-bit"):
        session.load("org 100h\nmov eax, 7\nret\n")


@pytest.mark.parametrize(
    "mode,index,counter,accumulator",
    [(ORG32_MODEL, "esi", "ecx", "eax"), (ORG16_MODEL, "si", "cx", "ax")],
    ids=["32-bit", "16-bit"],
)
def test_inline_data_before_loop_needs_no_sections(mode, index, counter, accumulator):
    source = f"""org 100h
jmp start
nums DB 2, 3, 7
start:
mov {index}, offset nums
mov {counter}, 3
xor {accumulator}, {accumulator}
again:
    add al, [{index}]
    inc {index}
    loop again
mov RESULT, al
ret
RESULT DB ?
"""
    session = Session()
    session.model_override = mode
    session.load(source)
    assert session.run().reason is StopReason.EXITED
    assert session.evaluate("RESULT") == 12


@pytest.mark.parametrize("mode", [ORG32_MODEL, ORG16_MODEL], ids=["32-bit", "16-bit"])
@pytest.mark.parametrize("directive", [".386", ".model flat", ".data", "#make_com#"])
def test_classroom_source_rejects_mode_and_section_directives(mode, directive):
    session = Session()
    session.model_override = mode
    with pytest.raises(AssemblyError, match="set mode in the UI"):
        session.load(f"org 100h\n{directive}\nret\n")


def test_mode_selector_and_credit_are_visible(qtbot):
    window = EditorWindow()
    qtbot.addWidget(window)
    window.show()
    assert window.creator_label.isVisible()
    assert window.creator_label.text() == "Created by UaK"
    assert [window.model_box.itemText(i) for i in range(window.model_box.count())] == [
        "32-bit",
        "16-bit",
    ]
    assert window.session.model_override is ORG32_MODEL
    window.model_box.setCurrentIndex(window.model_box.findData("org16"))
    assert window.session.model_override is ORG16_MODEL
    window.add_document("org 100h\nmov ax, 7\nret\n")
    assert window.compile().mode is ORG16_MODEL


@pytest.mark.parametrize(
    "mode,accumulator",
    [(ORG32_MODEL, "eax"), (ORG16_MODEL, "ax")],
    ids=["32-bit", "16-bit"],
)
def test_dos_and_library_output_in_both_modes(mode, accumulator):
    source = f"""org 100h
mov ah, 09h
mov dx, offset message
int 21h
mov {accumulator}, 42
call WriteDec
call Crlf
ret
message db 'Answer: $'
"""
    session = Session()
    session.model_override = mode
    session.load(source)
    result = session.run()
    assert result.reason is StopReason.EXITED, result.message
    assert session.console.output() == "Answer: 42\n"


@pytest.mark.parametrize(
    "mode,counter,accumulator,size",
    [
        (ORG32_MODEL, "ecx", "eax", "DD"),
        (ORG16_MODEL, "cx", "ax", "DW"),
    ],
    ids=["32-bit", "16-bit"],
)
def test_loop_sum_one_to_five_in_both_modes(mode, counter, accumulator, size):
    source = f"""org 100h
mov {counter}, 5
mov {accumulator}, 0
again:
    add {accumulator}, {counter}
    loop again
mov RESULT, {accumulator}
ret
RESULT {size} ?
"""
    session = Session()
    session.model_override = mode
    session.load(source)
    assert session.run().reason is StopReason.EXITED
    assert session.emulator.register(accumulator.upper()) == 15
    assert session.evaluate("RESULT") == 15


@pytest.mark.parametrize("mode", [ORG32_MODEL, ORG16_MODEL], ids=["32-bit", "16-bit"])
def test_infinite_loop_stops_safely_in_both_modes(mode):
    session = Session(max_steps=500)
    session.model_override = mode
    session.load("org 100h\nagain:\n    jmp again\nret\n")
    result = session.run()
    assert result.reason is StopReason.LIMIT
    assert result.steps == 500
    assert "program did not terminate" in result.message


def test_16_bit_guest_cannot_write_helper_stubs():
    session = Session()
    session.model_override = ORG16_MODEL
    session.load("org 100h\nmov byte ptr [0E000h], 90h\nret\n")
    before = session.emulator.read_memory(0xE000, 1)
    result = session.run()
    assert result.reason is StopReason.ERROR
    assert session.emulator.read_memory(0xE000, 1) == before


@pytest.mark.parametrize("mode", [ORG32_MODEL, ORG16_MODEL], ids=["32-bit", "16-bit"])
@pytest.mark.parametrize("interrupt", ["mov ah, 4Ch\nint 21h", "int 20h"])
def test_classroom_program_exits_with_ret_only(mode, interrupt):
    session = Session()
    session.model_override = mode
    session.load(f"org 100h\n{interrupt}\nret\n")
    result = session.run()
    assert result.reason is StopReason.ERROR
    assert "use RET" in result.message


@pytest.mark.parametrize("mode", [ORG32_MODEL, ORG16_MODEL], ids=["32-bit", "16-bit"])
def test_debugger_file_load_uses_selected_mode(qtbot, tmp_path, mode):
    source = "org 100h\nmov ax, 7\nret\n"
    file = tmp_path / "program.asm"
    file.write_text(source, encoding="utf-8")
    settings.put("program_mode", mode.key)
    window = EmulatorWindow()
    qtbot.addWidget(window)
    try:
        assert window.load_file(file)
        assert window.session.mode is mode
    finally:
        window.shutdown()
