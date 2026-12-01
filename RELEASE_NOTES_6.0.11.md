# MKV Encoder Q 6.0.11

Inspection keeps the initial five delayed retries, followed by at most two additional rounds for an unchanged file revision. Persistent failures stay marked Inspection failed and stop restarting inspection.

Changes in file size or modification time reset the retry allowance. Later directory updates can requeue a changed file even after automatic retries were exhausted. Manual Reinspect also resets the allowance. Deferred retries stop for deleted files.

Includes the 6.0.9 backup fixes and 6.0.10 Remove Missing Files fixes.

All 451 automated tests pass. Regression coverage includes unchanged corruption, copy growth after exhaustion, deleted files, cancellation and manual reinspection. Windows GUI testing is still needed.
