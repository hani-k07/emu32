; Pass an argument on the 32-bit stack and double it in a procedure.
; Level: Intermediate
.386
org 100h

push 21
call twice
call WriteDec
call Crlf
ret

twice:
    push ebp
    mov ebp, esp
    mov eax, [ebp+8]
    add eax, eax
    pop ebp
    ret 4
