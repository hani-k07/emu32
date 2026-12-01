# Writing classroom programs

Choose File > New and keep 32-bit classroom program selected. The toolbar Mode box
chooses instruction width; source files do not contain a mode directive.

```asm
org 100h

mov ecx, 5
xor eax, eax
again:
    add eax, ecx
    loop again
mov total, eax
ret

total dd ?
```

Compile with F5 and Emulate with Ctrl+F5. Single step with F8 or Run with F9.
The result in EAX and total is 15. LOOP uses ECX and CALL/RET use 32-bit stack values.
For 16-bit mode, choose 16-bit in Mode, use AX and CX, and declare total with DW.
LOOP then uses CX and CALL/RET use 16-bit stack values. Both modes start with org 100h.

Use DB for bytes, DW for words and DD for DWORDs. Data labels can appear after RET
or anywhere execution jumps over them. MOV EAX, total loads all four bytes of a DD
variable. MOV total, EAX stores all four bytes. AX, AH and AL still refer to the
corresponding parts of EAX. Explicit BYTE/WORD/DWORD PTR is useful when an operand's
size cannot be inferred.

For an array, point ESI at it with MOV ESI, OFFSET values, read [ESI], and advance
ESI by four for a DWORD. Nested loops save ECX with PUSH ECX and restore it with POP ECX.
A procedure can use a simple label, CALL label, and RET. Stack arguments are DWORDs.

DOS INT 21h services remain available. AH=09h prints the dollar-terminated string at
DX in both classroom modes. AH=02h prints DL, and AH=01h reads and echoes a character. Use RET to end
the program. Built-in ReadInt, ReadString, WriteInt, WriteDec, WriteString and Crlf can
also be called directly within this same structure. WriteString uses a zero-terminated
string at EDX in 32-bit mode or DX in 16-bit mode. WriteDec prints EAX or AX respectively.

Use the Screen panel's Input tab for several responses, one per line. Reset and Reload
replay queued scripts. Live Send submits input to the current run. Step back restores
consumed input and cleared output.

Step back retains at most 10,000 steps. Large console snapshots can shorten that history.
Default Run clears single-step history. Reset clears history and restarts the program.

Select an instruction in Source and choose Run to cursor (Ctrl+F8). Double-click a flag
while paused to toggle it. Enable Record Run trace to keep the most recent 100 steps
during Run, then use Save trace to export the register state and trace.
