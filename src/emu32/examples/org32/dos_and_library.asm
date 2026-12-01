; Use DOS string output and built-in numeric input in one program.
; Level: Basic
org 100h

mov ah, 09h
mov dx, offset prompt
int 21h
call ReadInt
add eax, eax
call WriteDec
call Crlf
ret

prompt db 'Enter a number: $'
