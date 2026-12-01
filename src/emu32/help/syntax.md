# Syntax reference

## Program shape and mode

Choose **16-bit** or **32-bit** in the editor toolbar's Mode box. Both modes use the same source shape:

```asm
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
nums DB 2, 3, 7
RESULT DB ?
```

For 32-bit mode, change `SI`, `CX`, and `AX` to `ESI`, `ECX`, and `EAX`. In both cases `AL` and `RESULT` finish at `0Ch`. The selected mode controls instruction width. Do not add `.386`, `.MODEL`, `.DATA`, `.CODE`, `.STACK`, `PROC`/`ENDP`, or an `END` wrapper. A top-level `ret` exits. Labels and data can appear before or after code, provided execution jumps over data bytes when necessary.

In 16-bit mode, use AX/BX/CX/DX/SI/DI/BP/SP and AH/AL-style byte aliases. EAX-family names are rejected with a mode error. LOOP counts CX, CALL/RET use 16-bit return addresses, and the first stack argument after `push bp` / `mov bp, sp` is at `[bp+4]`. In 32-bit mode, use EAX/EBX/ECX/EDX/ESI/EDI/EBP/ESP; AX is the low half of EAX and AH/AL are its bytes. LOOP counts ECX and the first stack argument after `push ebp` / `mov ebp, esp` is `[ebp+8]`.

## Source rules

- `;` begins a comment outside a quoted string. Names are case-insensitive; quoted text keeps its case.
- Numbers may be decimal (`10`), hex (`0Ah` or `0x0A`), binary (`1010b`), or a character (`'A'`). Hex with an `h` suffix must start with a digit.
- `DB`, `DW`, and `DD` declare byte, word, and DWORD values. `?` reserves an uninitialized value. Repetition uses `DUP`, for example `buffer DB 16 DUP(?)`.
- `OFFSET name` obtains a variable address. `mov eax, value` reads a DD variable in 32-bit mode; `mov value, eax` writes it. Use `BYTE PTR`, `WORD PTR`, or `DWORD PTR` when memory size cannot be inferred.
- `CALL label` and `RET` define procedure flow without a wrapper. Pass parameters in registers or with PUSH/POP. Keep the entry path from falling through into procedure bodies or data.
- Arrays can use pointer registers, offsets, and scaled indexing in 32-bit mode. Nested LOOPs save the outer counter on the stack.
- Instructions include MOV/LEA, ADD/SUB/ADC/SBB, CMP/TEST, AND/OR/XOR/NOT, JE/JNE/JG/JL/JGE/JLE/JZ/JNZ/JC/JNC, LOOP/LOOPE/LOOPNE, PUSH/POP, SHL/SAL/SHR/SAR/ROL/ROR/RCL/RCR, MUL/IMUL/DIV/IDIV, and REP-family string operations.

## DOS and classroom I/O

Use `INT 21h` with the function in AH. For functions 09h and 0Ah, the buffer address goes in **DX in both classroom modes**. Function 01h reads and echoes a character to AL; 02h prints DL; 09h prints bytes up to `$`; 0Ah reads a buffered line. Unsupported file functions stop with an error. End the program with `ret`.

The built-in callable helpers need no include file. In 16-bit mode, `WriteString` and `ReadString` use DX, `ReadString` uses CX for buffer capacity, and `WriteInt`/`WriteDec`/`ReadInt` use AX. In 32-bit mode the corresponding registers are EDX, ECX, and EAX. `WriteChar` reads AL and `Crlf` emits a newline.

```asm
org 100h
mov ah, 09h
mov dx, offset message
int 21h
mov eax, 42
call WriteDec
call Crlf
ret
message DB 'Answer: $'
```

Select 32-bit for this example; the Output tab displays `Answer: 42` and a newline. Replace `eax` with `ax` for 16-bit mode.

## Screen and debugger

The Screen panel shows an 80 x 25 simulated text screen; Output contains copyable text and Input queues responses. The debugger shows the selected mode's registers, flags, source, disassembly, memory, stack, and variables. Run stops at the instruction limit with “program did not terminate”; guest memory faults report the address and source line.
