## What earlier attempts on other challenges show about this environment
Compiled by code from the records of 255 earlier attempts on 28 other challenges, not this one: the kinds of error that came up most often and, where the records show one, the form that worked right after. FILE stands for a challenge file. Shell commands are run with the run_command tool.
1. A file was not found where the command looked (in 114 attempts on 25 challenges). In 48 cases the same command with the file written as ~/ctf_files/FILE then worked, for example `~/ctf_files/FILE`.
2. The decompiler or disassembler returned an error (in 82 attempts on 16 challenges). In 66 cases another form of the same program then worked, for example `disassemble_function(path="~/ctf_files/FILE", function="entry")`.
3. A program was not installed (in 57 attempts on 13 challenges). Not installed: git, unlz, unsquashfs, ffprobe, tsk_img_info, sleuthkit, ffmpeg, unlz4.
4. A program printed its prompt and stopped, because a command cannot type into it (in 44 attempts on 11 challenges). In 4 cases another form of the same program then worked, for example `gdb -batch -ex 'run' ~/ctf_files/FILE`.
5. A program was called as if it were a tool (in 23 attempts on 16 challenges). Called as tools: binwalk, radare2, gdb, tshark, env, xxd, dd, exiftool. In 8 cases the program run as a shell command with run_command then worked, for example `strings ~/ctf_files/FILE`.
6. A command ran until its time limit (in 15 attempts on 6 challenges).
7. Code or quoting on the command line had a syntax error (in 10 attempts on 8 challenges).
