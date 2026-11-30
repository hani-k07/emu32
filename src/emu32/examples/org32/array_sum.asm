; Add a DWORD array and print its sum with a built-in helper.
; Level: Basic
.386
org 100h

mov esi, offset values
mov ecx, 5
xor eax, eax
again:
    add eax, [esi]
    add esi, 4
    loop again
call WriteDec
call Crlf
ret

values dd 10, 20, 30, 40, 50
