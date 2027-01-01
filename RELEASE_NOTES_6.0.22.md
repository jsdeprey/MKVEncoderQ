# MKV Encoder Q 6.0.22 — test build

- Renaming a completed output now migrates its physical output history along with the logical source row, preventing directory scanning from queuing the renamed encode again.
- Revert to Backup supports multiple selected completed files with one confirmation and one background worker. Each successful restore updates its row; individual failures are reported while the remaining files continue.
- Reverting an MP4 (or other original format) updates the main list back to the restored filename and path.
- Cleaner adds an unchecked **Include MP4 files — remove descriptive metadata** option. It applies to folder discovery, drag-and-drop and selected cleanup. FFmpeg copies all streams into a temporary MP4 without re-encoding; ffprobe verification checks stream counts, codecs, packet counts, timing, language, flags, chapters and playback side data before replacement. Failed or changed-source verification leaves the original intact. The existing Cleaner backup setting applies. MP4 cleanup rewrites the file and may be slow over a NAS. It requires ffmpeg and ffprobe beside the application or on PATH; MKVToolNix is still required for Cleaner availability. MKV-specific cleanup switches do not alter MP4 tracks.
- Rename adds a **Filenames / Folder names** switch, initially Filenames on every application launch. Folder mode uses the existing transformation controls and previews containing-folder names. Shared folders are renamed once even when several videos are checked. Files inside keep their names, all tabs' tracked paths migrate, and Undo Last Rename supports folder batches.
- Rename adds **Dots to spaces**, mutually exclusive with Spaces to dots. File extensions are retained; folder transformations use the entire folder name.
- Waiting subfolders can be renamed while Encoder processes unrelated files. Files actively used inside the folder block the rename; moving the current input/output root still requires stopping Encoder. Existing destinations, invalid names, nested parent/child selections and destination conflicts are rejected. Batch folder moves roll back earlier moves if a later move fails.

## Validation

518 automated tests pass locally, including real FFmpeg MP4 packet-hash comparisons, MP4 verification-failure safety, folder rollback/path migration, batch backup reverts, and rename/undo history. Windows builds additionally perform an interface smoke test. Real NAS and playback testing is still needed before a public stable release.

External tools are not bundled. Keep your existing HandBrakeCLI, ffmpeg, ffprobe, MKVToolNix and VLC installations. Existing saved settings are preserved.
