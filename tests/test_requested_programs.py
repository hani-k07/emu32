"""The six exact source programs requested for final acceptance."""

import pytest

from emu32.cpu_mode import ORG32_MODEL
from emu32.emulator import StopReason
from emu32.session import Session

CASES = [
    pytest.param(
        """org 100h
mov eax, NUM1
mov ebx, NUM2
add eax, ebx
mov RESULT, eax
ret
NUM1   DD 12345678H
NUM2   DD 87654321H
RESULT DD ?
""",
        2576980377,
        "result",
        2576980377,
        id="requested-1",
    ),
    pytest.param(
        """org 100h
mov ecx, 5
mov eax, 0
again:
    add eax, ecx
    loop again
mov RESULT, eax
ret
RESULT DD ?
""",
        15,
        "result",
        15,
        id="requested-2",
    ),
    pytest.param(
        """org 100h
mov esi, offset nums
mov ecx, 3
xor eax, eax
again:
    add eax, [esi]
    add esi, 4
    loop again
mov TOTAL, eax
ret
nums  DD 10, 20, 30
TOTAL DD ?
""",
        60,
        "total",
        60,
        id="requested-3",
    ),
    pytest.param(
        """org 100h
mov eax, NUM
test eax, 1
jz is_even
mov RESULT, 1
jmp done
is_even:
    mov RESULT, 0
done:
ret
NUM    DD 7
RESULT DD ?
""",
        None,
        "result",
        1,
        id="requested-4",
    ),
    pytest.param(
        """org 100h
mov eax, 21
push eax
call DoubleValue
mov RESULT, eax
ret
DoubleValue:
    pop ebx
    pop eax
    add eax, eax
    push ebx
    ret
RESULT DD ?
""",
        None,
        "result",
        42,
        id="requested-5",
    ),
    pytest.param(
        """org 100h
again:
    jmp again
ret
""",
        None,
        None,
        None,
        id="requested-6",
    ),
]


@pytest.mark.parametrize("source,eax,symbol,value", CASES)
def test_requested_program(source, eax, symbol, value):
    session = Session(max_steps=10000)
    session.model_override = ORG32_MODEL
    session.load(source)
    assert session.mode.key == "org32"
    outcome = session.run()
    if symbol is None:
        assert outcome.reason is StopReason.LIMIT
        assert "program did not terminate" in outcome.message
        assert outcome.steps == 10000
        return
    assert outcome.reason is StopReason.EXITED, outcome.message
    if eax is not None:
        assert session.emulator.register("EAX") == eax
    assert session.evaluate(symbol) == value
