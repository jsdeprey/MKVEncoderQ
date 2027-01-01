# MKV Encoder Q 6.0.23 — test build

- Waiting folders in the Encoder queue can now be renamed while an unrelated video is sampling or encoding. Their queued file paths migrate together, preserving state, selection and queue order.
- Folder busy checks now name the actual conflicting work inside the selected folder. Unrelated encoding, inspection, discovery and Cleaner activity no longer cause a blanket block.
- Files in active use, folders owned by an active Cleaner batch, and running Encoder input/output roots remain protected. The folder's files are reserved before mutation and the guard is rechecked after planning, so Encoder cannot claim a queued video halfway through its rename.
- Required binaries are listed prominently near the top of README and the user guide. Cleaner Settings lists Found/Missing status for ffmpeg and ffprobe, with an FFmpeg download link. Encoder Settings also identifies ffmpeg as needed only for MP4 cleanup. Existing dependency behavior is unchanged.
- Includes every v6.0.22 feature and fix.

Validation: 525 automated tests pass, including reservation/queue-order preservation during an unrelated encode and rejection if a file starts sampling while a folder rename is being prepared. Windows interface smoke tests also run during the build. Real NAS testing is still needed.
