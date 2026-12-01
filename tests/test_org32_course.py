import threading
import tracemalloc

import pytest

from emu32.assembler import AssemblyError
from emu32.cpu_mode import ORG32_MODEL
from emu32.emulator import StopReason
from emu32.session import Session


def run(body, data="", typed="", max_steps=100000):
    session = Session(max_steps=max_steps)
    session.model_override = ORG32_MODEL
    session.load(f"org 100h\n{body}\nret\n{data}")
    session.console.feed(typed)
    result = session.run()
    assert result.reason is StopReason.EXITED, result.message
    assert session.mode.key == "org32"
    return session


def test_exact_requested_skeleton():
    session = run(
        "mov ecx, 5\nmov eax, 0\nagain: add eax, ecx\nloop again",
        "NUM1 DD 12345678H\nNUM2 DD 87654321H\nRESULT DD ?",
    )
    assert session.emulator.register("EAX") == 15
    assert session.emulator.register("ECX") == 0
    assert session.program.code_base == 0x100


def test_halt_is_found_after_inline_data():
    session = run("jmp start\npadding db 0\nstart: hlt\ninc eax")
    assert session.emulator.register("EAX") == 0


@pytest.mark.parametrize(
    "width,register,value",
    [("db", "al", "0ffh"), ("dw", "ax", "0ffffh"), ("dd", "eax", "0ffffffffh")],
)
def test_carry_and_adc_at_each_width(width, register, value):
    session = run(f"mov {register}, item\nadd {register}, 1\nadc ebx, 0", f"item {width} {value}")
    assert session.emulator.register(register.upper()) == 0
    assert session.emulator.register("EBX") == 1


def test_direct_dword_access_aliases_and_memory_result():
    session = run(
        "mov eax, num1\nadd eax, num2\nmov result, eax\nmov ah, 56h\nmov al, 78h\nmov bx, ax",
        "num1 dd 12340000h\nnum2 dd 1234h\nresult dd ?",
    )
    assert session.evaluate("result") == 0x12341234
    assert session.emulator.register("EAX") == 0x12345678
    assert session.emulator.register("BX") == 0x5678


def test_narrow_pointer_checks_the_complete_offset():
    with pytest.raises(AssemblyError, match="cannot hold"):
        run("mov dx, offset value+100000h", "value dd 1")


def test_dos_and_irvine_services_share_org_program():
    session = run(
        "mov edx, 12340000h\nmov ah, 09h\nmov dx, offset dos_text\nint 21h\n"
        "call ReadInt\ncall WriteDec\ncall Crlf\n"
        "mov edx, offset zero_text\ncall WriteString",
        "dos_text db 'Value: $'\nzero_text db 'done',0",
        typed="27\n",
    )
    assert session.console.output() == "Value: 27\n27\ndone"


def test_stack_parameters_and_recursive_calls():
    session = run(
        "mov eax, 6\npush eax\ncall factorial\njmp finished\n"
        "factorial:\npush ebp\nmov ebp, esp\nmov eax, [ebp+8]\n"
        "cmp eax, 1\njbe base_case\ndec eax\npush eax\ncall factorial\n"
        "imul eax, [ebp+8]\njmp return_value\nbase_case: mov eax, 1\n"
        "return_value: pop ebp\nret 4\nfinished:"
    )
    assert session.emulator.register("EAX") == 720


def test_2d_array_and_nested_loops_use_ecx():
    session = run(
        "xor eax, eax\nmov esi, offset matrix\nmov ecx, 2\n"
        "rows: push ecx\nmov ecx, 3\ncolumns: add eax, [esi]\nadd esi, 4\n"
        "loop columns\npop ecx\nloop rows",
        "matrix dd 1,2,3,4,5,6",
    )
    assert session.emulator.register("EAX") == 21


@pytest.mark.parametrize(
    "body,expected",
    [
        ("mov eax, 9\nmov ebx, 7\nmul ebx\nmov ebx, 3\ndiv ebx", 21),
        ("mov eax, -21\ncdq\nmov ebx, 3\nidiv ebx", 0xFFFFFFF9),
        ("mov eax, 1\nshl eax, 5\nror eax, 1\nstc\nrcl eax, 1", 33),
        ("mov eax, 15\nand eax, 7\nxor eax, 3\nor eax, 8\ntest eax, eax", 12),
        ("mov eax, 0\nstc\nsbb eax, 0", 0xFFFFFFFF),
    ],
)
def test_instruction_families(body, expected):
    assert run(body).emulator.register("EAX") == expected


def test_string_copy_compare_and_scan():
    session = run(
        "cld\nmov esi, offset source\nmov edi, offset target\nmov ecx, 3\n"
        "rep movsd\nmov esi, offset source\nmov edi, offset target\nmov ecx, 12\n"
        "repe cmpsb\nmov ebx, ecx\nmov edi, offset target\nmov ecx, 12\n"
        "mov al, 'b'\nrepne scasb",
        "source db 'abc',0,8 dup(0)\ntarget dd 3 dup(?)",
    )
    assert session.emulator.register("EBX") == 0
    assert session.emulator.flags()["ZF"] == 1
    assert session.emulator.register("ECX") == 10


def test_org32_timeout_memory_boundary_and_malformed_source():
    session = Session(max_steps=100)
    session.model_override = ORG32_MODEL
    session.load("org 100h\nagain: jmp again\nret")
    result = session.run()
    assert result.reason is StopReason.LIMIT and "did not terminate" in result.message
    session.load("org 100h\nmov eax, [0FFFFFFF0h]\nret")
    assert session.run().reason is StopReason.ERROR
    with pytest.raises(AssemblyError):
        session.load("org 100h\nnot_an_instruction ???\nret")
    with pytest.raises(AssemblyError):
        session.load("org 100h\nret\nlarge dd 1000000 dup(?)")


def test_dos_file_creation_is_rejected_inside_the_guest(tmp_path):
    target = tmp_path / "guest-created.txt"
    source = (
        "org 100h\nmov ah, 3Ch\nmov dx, offset filename\nint 21h\nret\n"
        f"filename db '{target.as_posix()}',0"
    )
    session = Session()
    session.model_override = ORG32_MODEL
    session.load(source)
    assert session.run().reason is StopReason.ERROR
    assert not target.exists()


def test_thousands_of_lines_and_repeated_reset_cycles():
    session = Session()
    session.model_override = ORG32_MODEL
    session.load("org 100h\nxor eax, eax\n" + "inc eax\n" * 4000 + "ret")
    assert session.run().reason is StopReason.EXITED
    assert session.emulator.register("EAX") == 4000
    threads = threading.active_count()
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    try:
        for _ in range(50):
            session.load("org 100h\nmov eax, 7\nret")
            assert session.run().reason is StopReason.EXITED
            session.reset()
            assert session.step().reason is StopReason.LIMIT
        assert threading.active_count() == threads
        assert tracemalloc.get_traced_memory()[0] - before < 20 * 1024 * 1024
    finally:
        tracemalloc.stop()
