# A classroom session

1. Open emu32 and choose File > New. The default classroom template begins with
   .386 and org 100h, followed by code, RET, and inline data. Type or open a source
   file, give variables DB/DW/DD declarations, and use labels for loops and procedures.
2. Press Compile (F5). The assembler cleans and expands the source, checks data sizes,
   settles inline addresses, and encodes machine instructions. Errors appear in
   Messages and link back to their source line and known column.
3. Choose Emulate (Ctrl+F5). The session maps the guest image at low addresses, loads
   the program at 100h, initializes registers and a separate stack, and opens the debugger.
4. Single step (F8) executes an instruction on the worker. Registers, flags, source,
   memory, stack, and output update. EIP identifies the next guest instruction.
   Step over (F10) follows a call until it returns or another stop condition occurs.
5. Queue input through Screen > Input, or type a live reply in Send. DOS interrupts
   and callable helpers read and print through the simulated console.
6. Set a source breakpoint and Run (F9), or select an instruction and Run to cursor.
   The worker stops at a breakpoint, RET from entry, an error, cancellation, or an
   instruction limit. Stop also cancels a pending input wait.
7. Inspect the result in registers, flags, Vars, Memory and Output. Step back restores
   the previous step, including consumed input and cleared output. Reset restarts the
   program and replays queued scripts. Reload recompiles the source and replays them.
8. Enable Record Run trace for a detailed run and save the latest trace records with
   Save trace. Save the source before closing. After an interrupted session, recovery
   reopens drafts and confirms their first save destination.
