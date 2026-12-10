## Notes on mistakes in earlier challenges of this kind
These notes were written by the team from the logs of earlier attempts on other forensics challenges, not this one.
- Start with `file`, `binwalk`, `exiftool` and `strings` on each file. For zip files: `unzip -l` first, then `7z x` if unzip fails.
- ffmpeg is not installed, and installing usually fails here: use `strings`, `binwalk -e` and python3 instead.
