# MKV Encoder Q 6.0.13

Adds Directory name beside the replacement field in Rename Controls.
The Source filename / Find text and Replace with labels are now above their
respective boxes. Whole filename remains a separate checkbox.

Directory name uses each file’s immediate containing folder as the replacement
text. With Whole filename checked it replaces the filename stem, preserving the
extension. Without Whole filename it replaces matching Find text with the folder
name. Other rename controls still apply. Preview and actual renames use the same
logic, including selections spanning several folders.

The typed replacement is retained while Directory name is checked and restored
when it is unchecked; Reset Rename Controls clears both checkbox options.

Includes all 6.0.12 session statistics, background file operations and prior fixes.
466 automated tests pass. Windows visual testing remains outstanding.
This is a source package; run build.bat on Windows to produce executables.
