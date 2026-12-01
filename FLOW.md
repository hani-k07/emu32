# A classroom session

1. Open emu32 and choose **16-bit** or **32-bit** in the editor toolbar's Mode box. The choice persists locally. **File > New** offers a template for each mode. Both start with `org 100h` and use instructions, a plain `ret`, and inline `DB`/`DW`/`DD` data. No mode or section directive belongs in a classroom source file.
2. Press **Compile** (F5). The selected model controls register validation, operand width, inline layout, and machine encoding. The assembler cleans and expands source, bounds data allocation, settles addresses, and reports errors in Messages with source line and known column.
3. Choose **Emulate** (Ctrl+F5). The session maps the guest image at offset 100h, initializes registers and stack, and opens the debugger. The 16-bit mode uses AX/CX/SI and 16-bit call/loop semantics; the 32-bit mode uses EAX/ECX/ESI and 32-bit defaults.
4. **Single step** (F8) executes an instruction on the worker. Registers, flags, source, memory, stack, and output update. IP or EIP marks the next instruction. **Step over** (F10) follows a call until return or another stop.
5. Queue input in **Screen > Input**, or type a live reply in **Send**. DOS interrupts and classroom helpers use the simulated console, with no host file or network service.
6. Set a source breakpoint and **Run** (F9), or select an instruction and **Run to cursor**. The worker stops at a breakpoint, entry `ret`, an error, cancellation, or the instruction budget. **Stop** also cancels pending input.
7. Inspect registers, flags, Vars, Memory, Stack, and Output. **Step back** restores a recorded step. **Reset** restarts the loaded program; **Reload** recompiles the source. Queued input replays.
8. **Help > Options** changes indentation, caret behavior, syntax colors, fonts, tabs, line numbers, theme, and run limit. Settings are stored locally in the app-data folder.
9. Save the source before closing. After an interrupted session, autosave recovery reopens drafts and confirms their first save destination.
