; Sum the numbers from five to one in EAX.
; Level: Basic
.386
org 100h

mov ecx, 5
mov eax, 0
again:
    add eax, ecx
    loop again
mov RESULT, eax
ret

NUM1 DD 12345678H
NUM2 DD 87654321H
RESULT DD ?
