# MKV Encoder Q 6.0.9

Fixed batch backup deletion in Cleanup before the first encode of a session. Refreshing the first deleted row could access uninitialized run settings and stop the remaining deletions. Cleanup now falls back to saved settings.

Validation includes deleting four backups through the Cleanup row refresh path before an encode starts, preserving all four videos. All 447 automated tests pass.

Folder scan completion now discovers backup presence for the normal Encoder list. The Backup column and batch delete menu work with those recovered backups without enabling Cleanup.
