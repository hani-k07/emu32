"""Runnable semester-topic programs in both directive-free classroom modes."""

import pytest

from emu32.cpu_mode import ORG16_MODEL, ORG32_MODEL
from emu32.emulator import StopReason
from emu32.session import Session

MODES = [
    pytest.param(ORG16_MODEL, "ax", "bx", "cx", "si", "di", "bp", "sp", "dw", 2, 4, id="16-bit"),
    pytest.param(
        ORG32_MODEL, "eax", "ebx", "ecx", "esi", "edi", "ebp", "esp", "dd", 4, 8, id="32-bit"
    ),
]


def run(mode, source, typed=""):
    session = Session(max_steps=10000)
    session.model_override = mode
    session.load("org 100h\n" + source)
    session.console.feed(typed)
    outcome = session.run()
    assert outcome.reason is StopReason.EXITED, outcome.message
    return session


@pytest.mark.parametrize("mode,a,b,c,si,di,bp,sp,size,step,arg", MODES)
def test_nested_loops_and_conditional_jumps(mode, a, b, c, si, di, bp, sp, size, step, arg):
    session = run(
        mode,
        f"""mov {c}, 2
xor {a}, {a}
outer:
    push {c}
    mov {c}, 3
inner:
    inc {a}
    loop inner
    pop {c}
    loop outer
cmp {a}, 6
jne failed
mov RESULT, 1
jmp done
failed:
mov RESULT, 0
done:
ret
RESULT db ?
""",
    )
    assert session.emulator.register(a.upper()) == 6
    assert session.evaluate("RESULT") == 1


@pytest.mark.parametrize("mode,a,b,c,si,di,bp,sp,size,step,arg", MODES)
def test_carry_adc_sbb_and_signed_overflow(mode, a, b, c, si, di, bp, sp, size, step, arg):
    largest = "0FFFFh" if mode.is_16bit else "0FFFFFFFFh"
    positive = "7FFFh" if mode.is_16bit else "7FFFFFFFh"
    session = run(
        mode,
        f"""mov {a}, {largest}
mov {b}, 0
add {a}, 1
adc {b}, 0
mov CARRY, {b}
mov {a}, 0
stc
sbb {a}, 0
mov BORROW, {a}
mov {a}, {positive}
add {a}, 1
jo overflow_branch
mov OVERFLOW_FLAG, 0
jmp done
overflow_branch:
mov OVERFLOW_FLAG, 1
done:
ret
CARRY {size} ?
BORROW {size} ?
OVERFLOW_FLAG db ?
""",
    )
    assert session.evaluate("CARRY") == 1
    assert session.evaluate("BORROW") == (1 << mode.bits) - 1
    assert session.evaluate("OVERFLOW_FLAG") == 1


@pytest.mark.parametrize("mode,a,b,c,si,di,bp,sp,size,step,arg", MODES)
def test_stack_parameter_procedure_and_recursion(mode, a, b, c, si, di, bp, sp, size, step, arg):
    session = run(
        mode,
        f"""mov {a}, 3
push {a}
call factorial
mov RESULT, {a}
ret
factorial:
    push {bp}
    mov {bp}, {sp}
    mov {a}, [{bp}+{arg}]
    cmp {a}, 1
    jbe base
    dec {a}
    push {a}
    call factorial
    imul {a}, [{bp}+{arg}]
    jmp finished
base:
    mov {a}, 1
finished:
    pop {bp}
    ret {step}
RESULT {size} ?
""",
    )
    assert session.evaluate("RESULT") == 6


@pytest.mark.parametrize("mode,a,b,c,si,di,bp,sp,size,step,arg", MODES)
def test_two_dimensional_array_logic_and_test(mode, a, b, c, si, di, bp, sp, size, step, arg):
    session = run(
        mode,
        f"""mov {si}, offset matrix
mov {c}, 2
xor {a}, {a}
rows:
    push {c}
    mov {c}, 3
cols:
    add {a}, [{si}]
    add {si}, {step}
    loop cols
    pop {c}
    loop rows
and {a}, 31
or {a}, 8
xor {a}, 3
not {a}
test {a}, 1
jz even
mov RESULT, 1
jmp done
even:
mov RESULT, 0
done:
ret
matrix {size} 1, 2, 3, 4, 5, 6
RESULT db ?
""",
    )
    assert session.evaluate("RESULT") == 1


@pytest.mark.parametrize("mode,a,b,c,si,di,bp,sp,size,step,arg", MODES)
def test_shift_rotate_multiply_and_divide(mode, a, b, c, si, di, bp, sp, size, step, arg):
    session = run(
        mode,
        f"""mov {a}, 9
mov {b}, 7
mul {b}
mov {b}, 3
div {b}
shl {a}, 1
ror {a}, 1
stc
rcl {a}, 1
mov RESULT, {a}
ret
RESULT {size} ?
""",
    )
    assert session.evaluate("RESULT") == 43


@pytest.mark.parametrize("mode,a,b,c,si,di,bp,sp,size,step,arg", MODES)
def test_rep_string_copy_compare_and_scan(mode, a, b, c, si, di, bp, sp, size, step, arg):
    session = run(
        mode,
        f"""cld
mov {si}, offset source
mov {di}, offset target
mov {c}, 3
rep movsb
mov {si}, offset source
mov {di}, offset target
mov {c}, 3
repe cmpsb
mov SAME, {c}
mov {di}, offset target
mov {c}, 3
mov al, 2
repne scasb
mov LEFT, {c}
ret
source db 1, 2, 3
target db 3 dup(?)
SAME {size} ?
LEFT {size} ?
""",
    )
    assert session.evaluate("SAME") == 0
    assert session.evaluate("LEFT") == 1


@pytest.mark.parametrize("mode,a,b,c,si,di,bp,sp,size,step,arg", MODES)
def test_dos_character_input_and_library_read_string(
    mode, a, b, c, si, di, bp, sp, size, step, arg
):
    dx = "dx" if mode.is_16bit else "edx"
    session = run(
        mode,
        f"""mov ah, 01h
int 21h
mov dl, al
mov ah, 02h
int 21h
mov {dx}, offset buffer
mov {c}, 8
call ReadString
mov {dx}, offset buffer
call WriteString
ret
buffer db 8 dup(?)
""",
        typed="AHi\n",
    )
    assert session.console.output() == "AAHi\nHi"
