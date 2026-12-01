; Sum a byte array with LOOP in 16-bit mode
; Level: Basic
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
