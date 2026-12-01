"""Session counters updated from existing Encoder events, without disk queries."""
import time


class SessionStats:
    def __init__(self):
        self.completed = 0
        self.source_bytes = 0
        self.output_bytes = 0
        self.backups = {}
        self.backup_bytes = 0
        self.records = {}
        self.active_source = 0
        self.active_written = 0
        self.active_percent = 0.0
        self.started = None
        self.encode_seconds = 0.0

    def begin(self, size):
        self.active_source = size
        self.active_written = 0
        self.active_percent = 0.0
        self.started = time.monotonic()

    def progress(self, percent, written):
        self.active_percent = min(100.0, max(0.0, percent))
        self.active_written = written

    def finish(self):
        if self.started is not None:
            self.encode_seconds += time.monotonic() - self.started
        self.started = None
        self.active_source = self.active_written = 0
        self.active_percent = 0.0

    def complete(self, before, after, backup, output=None):
        self.completed += 1
        self.source_bytes += before
        self.output_bytes += after
        if backup is not None:
            self.backup_bytes += before - self.backups.get(backup, 0)
            self.backups[backup] = before
        if output is not None:
            self.records[output] = (before, after, backup)

    def backup_deleted(self, path):
        self.backup_bytes -= self.backups.pop(path, 0)

    def rename_paths(self, mapping):
        self.backups = {mapping.get(path, path): size for path, size in self.backups.items()}
        self.records = {mapping.get(path, path): (before, after, mapping.get(backup, backup))
                        for path, (before, after, backup) in self.records.items()}

    def reverted(self, output):
        record = self.records.pop(output, None)
        if record:
            before, after, backup = record
            self.completed -= 1
            self.source_bytes -= before
            self.output_bytes -= after
            self.backup_deleted(backup)

    def snapshot(self):
        seconds = self.encode_seconds
        if self.started is not None:
            seconds += time.monotonic() - self.started
        backup_bytes = self.backup_bytes
        return dict(
            completed=self.completed, original=self.source_bytes,
            encoded=self.output_bytes, saved=self.source_bytes - self.output_bytes,
            backups=backup_bytes,
            reclaimed=self.source_bytes - self.output_bytes - backup_bytes,
            processed=self.source_bytes + int(self.active_source * self.active_percent / 100),
            written=self.output_bytes + self.active_written, seconds=seconds)
