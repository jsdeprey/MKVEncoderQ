# MKV Encoder Q 6.0.21

Adds draggable horizontal dividers to Cleaner and Rename, matching Encoder's
split layout introduced in 6.0.20.

Cleaner: drag between Found Files and the lower Current Activity / Worker Status /
Run Summary / Activity Log area. The lower pane reserves those controls and at
least four log lines using measured font height. Spare vertical room goes to the
file list first.

Rename: drag between the file list and Activity Log. The lower pane protects
space for the log controls and at least four log lines. The table has vertical
and horizontal scrollbars inside its pane.

Each tab's divider is independent and keeps its position when switching tabs
within the same session. Hidden tabs initialize their divider when they receive
space, without continuous polling. Divider positions are not saved across app
restarts. Expand / Collapse and Follow log continue to work. No changes to
encoding, cleaning, rename operations, filtering or queue selections.

502 automated tests pass. New coverage includes measured lower minimums, hidden
tab initialization, preserving user positions on tab revisits and independent
pane configuration. Python compilation checks pass. Actual Windows 1080p/1440p
layout and dragging still need user testing.

Includes all earlier changes. Source release; run build.bat on Windows to build
the executables.
