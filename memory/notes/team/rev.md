## Notes on mistakes in earlier challenges of this kind
These notes were written by the team from the logs of earlier attempts on other rev challenges, not this one.
- Start with `file`, then `strings -n 6 <file> | head -50`, then `radare2 -q -c 'aaa; afl' <file>` to list functions.
- Stripped binaries have no `main`; take a function name from the `afl` list or from disassemble_function's error message.
