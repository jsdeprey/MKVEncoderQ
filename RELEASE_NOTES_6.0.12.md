# MKV Encoder Q 6.0.12

Live session statistics and background file operations for local and NAS drives.

## Live Encoder session statistics

An always-visible row beneath Directory Inventory shows completed encodes,
approximate source bytes processed, output bytes written, savings from completed
encodes, and encode time. The display refreshes once per second. The Session Stats
button opens the original/output totals, savings percentage, remaining session
backups, and net space reclaimed for completed encodes.

Counters reset on a successful Start. Pause/resume and continuous watching stay
in the same session. Encode time includes pauses and excludes idle watching and
sampling. Active source bytes are estimated from HandBrake's percentage; written
bytes use the current temporary output size. Output metadata checks are limited
to once per second in the encode worker, with no extra statistics directory scans.
Totals follow successful encodes and operations performed through the app; external
file changes and failed temporary outputs are not a disk-usage inventory. Keeping
backups can make net reclaimed space negative. Deleting session backups updates
net reclaimed space; renaming preserves backup tracking. Reverting an encode
removes its corresponding completion from the session totals.

## Responsive file operations

Backup deletion, retained-output deletion, Revert to Backup, Rename-tab batch
renames, Undo, and Cleaner's direct renames run filesystem work in background
workers on every drive. Dialogs, row updates, and completion messages stay on Tk's
thread. Batch backup deletion continues after individual failures and reports
which files could not be removed.

Affected source, destination, output, and backup paths are reserved against
Encoder claims, Cleaner work, and media inspection. A different file can keep
encoding. Conflicting file transactions are rejected while the current operation
finishes. Renames retain batch validation/rollback and the original backup
extension; Undo uses the exact recorded transaction. Rename/reset/remove waits
for success before resetting controls or removing rows. Closing is blocked while
a file transaction is active.

Both scanners ignore temporary rename filenames. Reserved files are not marked
missing or rediscovered during a rename. Rename completion migrates cached paths
without querying each file on the NAS. Network preflight work for the transaction
runs in the worker. Directory discovery, media probing, and unrelated existing
UI actions are separate operations; this is not a guarantee against every NAS
latency source.

## Included earlier fixes and features

- 6.0.9: backups remain visible in ordinary inventory; Cleanup helps isolate
  backups and retained failed encodes. Batch backup deletion works before the
  first Encoder Start and handles all selected backups.
- 6.0.10: Remove Missing Files evaluates the full inventory, including filtered
  rows, and remains available during unrelated encodes when missing rows exist.
- 6.0.11: unchanged corrupt files exhaust a bounded inspection retry allowance.
  Growing/changing copies and manual reinspection can restart inspection;
  deleted files stop retrying.
- Version 6's Compare Videos option remains included, along with all earlier
  Encoder, Cleaner, and Rename functionality.

## Validation and running

462 automated tests pass. Python compilation checks pass. Regression tests cover
UI-thread completion, blocked/failed workers, partial batch deletion, reservation
release, scanner races, rename/undo with original-extension backups, Cleaner
renames, cached NAS path migration, and session counters.

This is a source release, not a prebuilt Windows executable. Windows GUI, real
SMB/NAS latency, and comparison playback need testing on the target machine.

To run from source on Windows with Python installed:

    py -m pip install -r requirements.txt
    py MKVEncoderQ.py

To create Windows executables, run build.bat on Windows. It places MKVEncoderQ.exe,
MKVEncoderQ-CLI.exe and USER_GUIDE.html in dist. Existing HandBrakeCLI, FFmpeg/
ffprobe, MKVToolNix and optional VLC requirements still apply. Extract to a new
folder and keep the current executable/settings until the new version is tested.
