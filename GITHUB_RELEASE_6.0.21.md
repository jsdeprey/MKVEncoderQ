## MKV Encoder Q 6.0.21

This release brings GitHub up to date from 6.0.8, including these improvements:

- **Resizable layouts:** draggable horizontal dividers on Encoder, Cleaner and Rename. Encoder reserves room for progress and several log lines at smaller window sizes, with proper table scrollbars.
- **Expandable live logs:** each tab has Expand / Collapse and Follow log controls. Scrolling up pauses following so new messages do not pull the view down.
- **Live session statistics:** completed encodes, processed/written bytes, savings, encode time, remaining session backups and net reclaimed space.
- **Background file operations:** backup/retained-output deletion, reverting, rename and undo run filesystem work outside the interface thread, with affected paths reserved against conflicting work.
- **Audio stream count:** a compact Audio column beside Media, refreshed from inspection and after encoding or reverting without reapplying filters.
- **Rename options:** Directory name replacement, Keep first X characters, and optional punctuation cleanup followed by Spaces to dots.
- **Fixes:** batch backup deletion, backups in normal inventory, Remove Missing Files during unrelated encodes, bounded retries for unchanged corrupt files, and preservation of visible rows/order after renaming in a filtered list.

**Play Both - Compare** remains a major version 6 feature: compare original and encoded video side by side or in separate windows, choose which audio to hear, and hide labels for blind comparisons. It requires matching VLC 3.x.

## Downloads

- **Windows x64:** extract `MKVEncoderQ_v6.0.21_Windows_x64.zip` and run `MKVEncoderQ.exe`. Includes the CLI and HTML User Guide.
- **Source:** extract `MKVEncoderQ_v6.0.21.zip` and run `build.bat` on Windows, or install `requirements.txt` and run `MKVEncoderQ.py` with Python.

HandBrakeCLI, FFmpeg/ffprobe and MKVToolNix are separate external tools; see the included User Guide. VLC is optional unless using Compare.

502 automated tests passed before publication. Actual Windows GUI behavior at 1080p/1440p and playback still need user testing. Read the individual RELEASE_NOTES files for details.
