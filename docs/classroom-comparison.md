# EMU386 Classroom comparison

Compared on 30 November 2026 against the supplied EMU386 Classroom 1.3 source project.
The comparison covers implemented behavior and the six supplied assembly examples.
Features described only in that project's backlog are outside this comparison.

The latest emu32 requirement uses .386 / org 100h as its primary source structure.
It now combines 32-bit instruction semantics, inline variables, DOS I/O and callable
helpers. The comparison below records the additional workflows checked against EMU386.

| Workflow or feature | emu32 result |
|---|---|
| New, Open, Save, examples, Compile, Emulate | Available, with source tabs and autosave recovery |
| MASM/Irvine32, data declarations, procedures and arrays | Available |
| Raw BITS 32 and USE32 instruction streams | Added to MASM-style source and model detection |
| Code before the first loop label or procedure | Fixed flat-model entry selection to execute setup code |
| Registers, aliases, changed values and editable main registers | Available |
| Flags inspection and editing | Double-click a flag while paused to toggle it |
| Source, disassembly, memory, stack, variables and watches | Available in detachable panels |
| Single Step, Step Over, Run, Stop, Reset and breakpoints | Available |
| Run to Cursor | Added through Debug and Ctrl+F8, using the selected Source line |
| Program input script | Added in Screen > Input, with replay on Reset and Reload |
| Step Back restores input and cleared output | Added, with bounded console undo history |
| Debug trace during Run | Available through Record Run trace, retaining the latest 100 records |
| Clear screen and clear/save trace | Added to Screen and Debug respectively |
| Calculator, converter, ASCII table, and offline help | Available |
| Student syntax and conversion guide | Added under Help > Writing classroom programs |
| Instruction and memory limits | Existing configurable run budget and fixed guest maps retained |
| Distribution | Windows installer and portable ZIP, plus a Linux archive |

The supplied array example prints `150`, and its procedure example prints `42`.
The raw conversion example finishes with EAX and ECX equal to `3100`. The hello,
bit/flag, and string examples also finish. The examples were executed directly from
the supplied folder, with independent regression cases added to emu32's test suite.

emu32 assembles real machine instructions. Its source map and EIP show guest byte
addresses. EMU386 Classroom's managed engine advances through parsed instruction
records. Raw addresses from one program should therefore be recalculated in emu32
using OFFSET, labels, and the Memory panel.

The reference's Flags Analyse button and variable-format selector have no connected
actions in the inspected source. Its register aliases are read-only. The implemented
comparison does not count those controls as working features.
