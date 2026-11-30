; Copy a zero-terminated string with REP MOVSB and print it.
; Level: Intermediate
.386
org 100h

cld
mov esi, offset source
mov edi, offset target
mov ecx, LENGTHOF source
rep movsb
mov edx, offset target
call WriteString
call Crlf
ret

source db 'Copied with REP MOVSB.',0
target db LENGTHOF source dup(?)
