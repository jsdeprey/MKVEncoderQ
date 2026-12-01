# MKV Encoder Q 6.0.20

## Encoder layout for smaller windows

Replaces the independently expanding file list and lower details panel with a
vertical split view. Drag the divider to adjust their relative sizes.

The lower pane initially requests space for the current-file details, progress
bar, and seven log lines. Its minimum reserves the other details/progress/log
controls plus at least four log lines, measured using the actual Tk font height.
The file-list pane absorbs window-height changes first, showing fewer rows at
smaller sizes. The initial four-row table request avoids the former sixteen-row
request pushing the lower pane out of view. The footer is reserved before the
expanding split view.

Vertical and horizontal table scrollbars now belong to the file-list pane and
resize with it. Column widths retain readable minimums instead of shrinking to
20 pixels, with horizontal scrolling available for the remaining columns.

The familiar top-control arrangement and side-by-side Home / Remove Missing
Files buttons are retained. Expanded logs and Follow log continue working.
This changes layout only: encoding, file selection, filters and queue behavior
are unchanged. Extremely small windows or very high display scaling can still
require more space than the screen provides.

## Validation

498 automated tests pass, including measured lower-pane sizing at smaller and
larger heights, font scaling, deferred initialization for hidden tabs, and all
prior behavior regressions. Python compilation checks pass. No live Windows GUI
test was available here; actual 1080p/1440p sizing needs user testing.

Suggested Windows checks:

1. Maximize at 1920x1080: current-file information, progress and several log lines
   should remain visible while the file list shows fewer rows.
2. Change from 2560x1440 to 1920x1080 while the app is open, then back again.
3. Drag the divider both directions; the lower panel should retain its minimum.
4. Scroll horizontally and vertically, checking right-click menus and row actions.
5. Expand/collapse the log and confirm paused following stays paused.

Includes all changes through 6.0.19. This is a source release; run build.bat on
Windows to create executables.
