# MKV Encoder Q 6.0.16

Adds Keep first X characters to the right of Remove from end in Rename Controls.
0 disables it. Positive values keep at most the first X characters of the final
proposed filename stem, after other rename controls. The extension is preserved.
Names shorter than X are unchanged; this option does not pad them.

Preview and actual renaming share the same transformation. Reset Rename Controls
sets this option back to 0. Existing filename validation and collision checks
still apply, so files that would receive the same name are rejected before any
rename occurs.

Includes all previous changes, including the 6.0.15 filtered-row visibility fix.
474 automated tests pass. Windows visual testing remains outstanding.
Source package; run build.bat on Windows to build the executables.
