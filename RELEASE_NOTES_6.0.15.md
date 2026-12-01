# MKV Encoder Q 6.0.15

Fixes completed Encoder rows disappearing from the current filtered list after
renaming files through Rename. Rename completion previously reapplied every
media filter; completed outputs can have an updated rating that no longer
matches Wasteful, so even unrelated visible rows could disappear.

Rename now migrates paths and restores the same visible rows in the same order.
Previously hidden rows stay hidden, including renamed rows. Explicit filter
changes still re-evaluate the inventory normally. Encode selections, completed
output mappings and backup tracking are preserved. Undo uses the same behavior.

469 automated tests pass. New coverage includes 2,651 tracked files with 247
visible rows, completed output ratings that no longer match Wasteful, hidden
batch-renamed rows, undo, and an MP4 source represented by its completed MKV.
Windows GUI testing remains outstanding.

Includes all prior changes, including Directory name replacement, session stats
below Inspection, and background file operations. This is a source release;
run build.bat on Windows to create executables.
