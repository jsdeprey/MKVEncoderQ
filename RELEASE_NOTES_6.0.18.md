# MKV Encoder Q 6.0.18

Adds Expand / Collapse and Follow log controls to the Activity Log on Encoder,
Cleaner, and Rename.

Expand opens a larger, resizable live-log window for that tab. Collapse, Escape,
or closing the expanded window returns to the compact view. Both views receive
new messages. Expansion does not pause work or change the file list.

Each tab starts with Follow log enabled. Scrolling up with the mouse wheel,
scrollbar, keyboard, or selecting/dragging through the text pauses following.
New messages continue to be recorded without jumping the view to the bottom.
The Paused indicator makes this visible. Re-enable Follow log to jump to the
latest message and resume following; scrolling down alone does not resume it.
The compact and expanded views share one follow setting per tab. Other tabs
keep their own settings. Text remains read-only and copyable, and per-tab disk
logging is unchanged.

494 automated tests pass. New regression coverage checks paused appends, resumed
following, mouse/keyboard/scrollbar controls, independent tab states, live
expanded-window contents, collapse behavior, read-only restoration after errors,
and integration in all three tabs. Python compilation checks pass. Real Windows
GUI sizing, scrolling, and visual testing remain outstanding.

Includes all changes through 6.0.17, including audio stream counts and filename
punctuation cleanup. This is a source release; run build.bat on Windows to build
the executables.
