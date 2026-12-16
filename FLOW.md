# Editor and debugger workflow

1. **File > New** asks for **16-bit DOS** or **32-bit Irvine32**. The toolbar follows the active tab, and the app remembers the choice for saved files. The DOS mode uses an ORG image, while Irvine32 uses separate code and data regions.
2. Press **Compile** (F5). The selected model controls register validation, operand width, inline layout, and machine encoding. The assembler cleans and expands source, bounds data allocation, settles addresses, and reports errors in Messages with source line and known column.
3. Choose **Emulate** (Ctrl+F5). The session maps the selected model's guest memory, initializes registers and stack, and opens the debugger. The 16-bit mode uses AX/CX/SI and the 32-bit mode uses EAX/ECX/ESI.
4. **Single step** (F8) executes an instruction on the worker. Registers, flags, source, memory, stack, and output update. IP or EIP marks the next instruction. **Step over** (F10) follows a call until return or another stop.
5. Queue input in **Screen > Input**, or type a live reply in **Send**. ORG programs use simulated DOS and BIOS interrupts. Flat 32-bit programs can call Irvine32 routines.
6. Set a source breakpoint and **Run** (F9), or select an instruction and **Run to cursor**. The worker stops at a breakpoint, entry `ret`, an error, cancellation, or the instruction budget. **Stop** also cancels pending input.
7. Inspect registers, flags, Vars, Memory, Stack, and Output. **Step back** restores a recorded step. **Reset** restarts the loaded program; **Reload** recompiles the source. Queued input replays.
8. **Help > Options** changes indentation, caret behavior, syntax colors, fonts, tabs, line numbers, theme, and run limit. Settings are stored locally in the app-data folder.
9. Save the source before closing. After an interrupted session, autosave recovery reopens drafts and confirms their first save destination.
