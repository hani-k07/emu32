# Coming from Visual Studio or older MASM projects

The editor now teaches a single classroom source shape in two CPU widths. Choose **16-bit** or **32-bit** in the toolbar Mode box, then start the file with `org 100h`. The older `.MODEL`/`.DATA`/`.CODE`/`PROC`/`ENDP`/`END` wrapper is not accepted in the classroom editor.

## Convert a program

1. Put `org 100h` first.
2. Remove processor, model, section, stack, include, procedure-wrapper, and END directives.
3. Keep procedure labels, CALL/RET, and inline DB/DW/DD declarations. Jump over data placed before executable instructions.
4. Use AX/CX/SI and 16-bit stack offsets for 16-bit mode, or EAX/ECX/ESI and 32-bit offsets for 32-bit mode.
5. End the entry path with a plain `ret`.
6. Call the built-in WriteString, WriteDec, ReadInt and other supported helpers directly. No external Irvine32 file is required.

```asm
org 100h
mov edx, offset message
call WriteString
mov eax, 42
call WriteDec
call Crlf
ret
message DB 'Result: ', 0
```

Select 32-bit for this example. In 16-bit mode, use DX and AX instead. Check the Syntax reference for DOS interrupt conventions, instruction families, and debugger behavior. A Visual Studio project may use directives or external libraries that do not map directly to this classroom structure; convert those parts explicitly rather than relying on an automatic import.
