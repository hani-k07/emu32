; Multiply two DWORD variables and store the full result.
; Level: Basic
.386
org 100h

mov eax, first
mul second
mov result_low, eax
mov result_high, edx
call WriteDec
call Crlf
ret

first dd 1000
second dd 3000
result_low dd ?
result_high dd ?
