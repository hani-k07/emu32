# How a session works

1. Start a source tab or choose a local assembly file. The editor keeps the original
   source and uses the Model selector to choose or override the detected program model.
2. **Compile** cleans the source, expands supported assembler directives, builds the
   data section and symbol table, and sends instructions to Keystone. Errors appear in
   the editor with links to their source lines and exact columns when available.
3. **Emulate** loads the assembled bytes into Unicorn’s mapped guest memory and opens
   the debugger. The session supplies guest stack, registers, entry address, and
   simulated library and interrupt services.
4. **Step**, **Step Over**, and **Run** execute on the debugger worker. Unicorn fetches,
   decodes, and executes instructions in its guest CPU. The worker reports breakpoints,
   exit, faults, cancellation, or an instruction-limit stop. The Screen accepts input
   when a simulated service asks for it.
5. Inspect the active source line, IP or EIP, disassembly, registers, flags, memory, stack, and
   screen. **Step Back** restores state captured by individual steps. **Reset** reloads
   the current program from its start.
6. After an interrupted session, accepted recovery drafts reopen in the editor. The
   first save asks where to write each restored draft.
