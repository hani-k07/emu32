"""Starting points for the two classroom source modes."""

ORG32 = """; emu32 32-bit classroom program
org 100h

mov ecx, 5
mov eax, 0

again:
    add eax, ecx
    loop again

ret

NUM1   DD 12345678H
NUM2   DD 87654321H
RESULT DD ?
"""

ORG16 = """; emu32 16-bit classroom program
org 100h

mov si, offset nums
mov cx, 3
xor ax, ax

again:
    add al, [si]
    inc si
    loop again

mov RESULT, al
ret

nums   DB 2, 3, 7
RESULT DB ?
"""

TEMPLATES = {
    ("org16", False): ORG16,
    ("org32", False): ORG32,
}
