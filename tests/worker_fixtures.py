"""Synchronous adapter for legacy UI result tests; worker timing is tested separately."""
from video_optimizer.gui import OptimizerGUI
from video_optimizer.rename_gui import RenameGUI


def install_file_worker(ui):
    def run(paths, work, finished):
        try:
            result = work()
        except Exception as error:
            finished(None, error)
        else:
            finished(result, None)
        return True
    if not hasattr(ui, "_log"):
        ui._log = lambda text: None
    ui._start_file_task = run
    ui._run_file_task = run
    ui._delete_backups = lambda entries: OptimizerGUI._delete_backups(ui, entries)
    def deleted(source, retained=False):
        if hasattr(ui, 'table'):
            ui.live = None
            ui.filtered_rows = set()
            ui.table.detach = lambda iid: None
            ui._refresh_encode_all_heading = lambda: None
            OptimizerGUI._finish_deleted_row(ui, source, retained)
        elif retained:
            ui.retained_failed_outputs.pop(source, None)
        else:
            if hasattr(ui, 'deleted_backups'):
                ui.deleted_backups.add(source)
            if hasattr(ui, '_refresh_backup_cell'):
                ui._refresh_backup_cell(source, check_disk=True)
    ui._finish_deleted_row = deleted
