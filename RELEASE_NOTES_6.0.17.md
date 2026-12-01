# MKV Encoder Q 6.0.17

## Audio stream count

Adds a compact Audio column directly after Media in Encoder. It shows the number
of audio streams, not channels. 0 means no audio; a dash means not yet known.
The count comes from the existing inspection stream list. Older inspection-cache
entries without this field are refreshed through normal inspection once.

Encoding and retained-output acceptance reuse the already verified stream list
to update the count for the completed output. Revert refreshes the count by
inspecting the restored original in the file-operation worker; an unavailable
probe leaves a dash rather than a stale output count.

Count-only updates change the affected Audio cell and cached count. They do not
reapply media filters, reorder rows, change selection, or run a directory scan.
Counts survive path migration during rename. The 6.0.15 visibility fix remains.

## Clean punctuation in Rename

Adds an optional Clean punctuation checkbox. It replaces parentheses, commas,
underscores, and hyphens with spaces; collapses whitespace and repeated periods;
and trims leading/trailing spaces and periods from the filename stem. Single
periods and the file extension are preserved.

Cleanup runs before Spaces to dots. Using both options:

    Movie_(2024)--Extended,...Cut.mkv
    Movie.2024.Extended.Cut.mkv

Keep first X characters still applies last. Preview and actual rename use the
same function. Cleanup is off by default and Reset Rename Controls clears it.
Existing collision and empty-name validation still protect batch renames.

## Validation and packaging

485 automated tests pass, including audio track/channel distinction, count-only
updates without view changes, restored counts after revert, inspection-cache
compatibility, punctuation combinations, collision checks, and all prior fixes.
Python compilation checks pass. Windows visual testing remains outstanding.

Source package; run build.bat on Windows to create the executables.
