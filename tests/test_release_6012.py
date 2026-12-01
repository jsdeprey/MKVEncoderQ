import collections
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from video_optimizer.background import run_background
from video_optimizer.session_stats import SessionStats
from video_optimizer.gui import OptimizerGUI, _size_text
from video_optimizer.queueing import LiveQueue, FileState
from video_optimizer.scanner import discover, discover_inventory
from video_optimizer.rename_gui import RenameGUI, execute_rename_plan
from video_optimizer.combined_gui import CombinedApp
from mkvcleaner_core.scanner import scan_iter


class EventLoop:
    def __init__(self):
        self.callbacks = collections.deque()
        self.file_task_active = False
    def after(self, delay, callback):
        self.callbacks.append(callback)
    def pump(self):
        deadline = time.monotonic() + 3
        while self.file_task_active and time.monotonic() < deadline:
            if self.callbacks:
                self.callbacks.popleft()()
            time.sleep(.001)
        if self.file_task_active:
            raise AssertionError('worker did not finish')


class Release6012Tests(unittest.TestCase):
    def test_slow_worker_leaves_ui_free_and_completes_on_ui_thread(self):
        ui = EventLoop()
        entered, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        ui_thread = threading.get_ident()
        calls = []
        def work():
            entered.set()
            release.wait(2)
            return threading.get_ident()
        def finished(result, error):
            calls.append((result, error, threading.get_ident()))
        self.assertTrue(run_background(ui, work, finished))
        self.assertTrue(entered.wait(1))
        self.assertTrue(ui.file_task_active)
        self.assertFalse(run_background(ui, work, finished))
        self.assertEqual(calls, [])
        ui.callbacks.popleft()()  # A UI tick while disk work remains blocked.
        self.assertEqual(calls, [])
        release.set()
        ui.pump()
        self.assertNotEqual(calls[0][0], ui_thread)
        self.assertEqual(calls[0][2], ui_thread)
        self.assertIsNone(calls[0][1])

    def test_worker_error_is_delivered_and_busy_state_cleared(self):
        ui = EventLoop(); done = Mock()
        def work():
            raise PermissionError('NAS unavailable')
        run_background(ui, work, done); ui.pump()
        self.assertIsInstance(done.call_args.args[1], PermissionError)
        self.assertFalse(ui.file_task_active)

    def test_stats_progress_backup_delete_and_revert(self):
        stats = SessionStats()
        with patch('video_optimizer.session_stats.time.monotonic', side_effect=[10, 15, 20]):
            stats.begin(1000); stats.progress(40, 180)
            self.assertEqual(stats.snapshot()['processed'], 400)
            stats.finish()
        self.assertEqual(stats.snapshot()['seconds'], 10)
        stats.complete(1000, 400, Path('old.mp4.bak'), Path('old.mkv'))
        self.assertEqual(stats.snapshot()['saved'], 600)
        self.assertEqual(stats.snapshot()['reclaimed'], -400)
        stats.rename_paths({Path('old.mp4.bak'): Path('new.mp4.bak'), Path('old.mkv'): Path('new.mkv')})
        stats.backup_deleted(Path('new.mp4.bak'))
        self.assertEqual(stats.snapshot()['reclaimed'], 600)
        stats.reverted(Path('new.mkv'))
        self.assertEqual(stats.snapshot()['completed'], 0)
        self.assertEqual(stats.snapshot()['saved'], 0)
        self.assertEqual(SessionStats().snapshot()['written'], 0)
        self.assertEqual(_size_text(-2048), '-2.0 KiB')

    def test_reserved_paths_survive_scan_and_cannot_be_claimed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); old=root/'old.mkv'; new=root/'new.mkv'
            old.touch(); live=LiveQueue(root, 0)
            live.items[old]=FileState(old, status='Waiting')
            self.assertTrue(live.reserve_retained({old, new}))
            old.rename(new)
            live.refresh_incremental(batch_size=1)
            self.assertEqual(live.items[old].status, 'Waiting')
            self.assertNotIn(new, live.items)
            self.assertIsNone(live.claim_waiting())
            live.rename_paths({old:new}); live.release_retained({old,new})
            self.assertEqual(live.claim_waiting().path, new)

    def test_temporary_rename_names_are_ignored_by_both_scanners(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); ordinary=root/'movie.mkv'
            ordinary.touch(); (root/('mkvencoderq-rename-'+'a'*32+'.mkv')).touch()
            self.assertEqual(list(discover(root, '_backups')), [ordinary])
            self.assertEqual(list(discover_inventory(root, '_backups')), [ordinary])
            self.assertEqual([item.path for item in scan_iter(root, True)], [ordinary])

    def test_file_task_reservation_released_even_if_ui_completion_fails(self):
        ui=EventLoop(); ui.inspection_lock=threading.Lock(); ui.inspection_active_path=None
        ui.live=None; ui.retained_action_paths={}; ui.external_cleaning_paths=set()
        ui.reserve_file_paths=lambda paths: OptimizerGUI.reserve_file_paths(ui,paths)
        def finished(result,error):
            raise ValueError('UI callback failed')
        OptimizerGUI._start_file_task(ui,{Path('/tmp/movie.mkv')}, lambda: 1, finished)
        with self.assertRaisesRegex(ValueError,'UI callback'):
            ui.pump()
        self.assertEqual(ui.retained_action_paths,{})

    def test_rename_and_undo_use_worker_and_preserve_backup_extension(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); old=root/'old.mkv'; new=root/'new.mkv'
            backup=root/'old.mp4.bak'; new_backup=root/'new.mp4.bak'
            old.write_bytes(b'encoded'); backup.write_bytes(b'original')
            transaction=execute_rename_plan({old:new,backup:new_backup})
            ui=EventLoop(); ui.last_rename={old:new}; ui.last_rename_all=transaction
            ui.busy_callback=lambda p:(False,''); ui.renamed_callback=Mock()
            ui._replace_paths=Mock(); ui.undo_button=Mock(); ui.status_var=Mock()
            ui._run_file_task=lambda plan,work,done:run_background(ui,work,done)
            with patch.object(RenameGUI,'_append_activity_log'):
                RenameGUI.undo(ui); ui.pump()
            self.assertEqual(old.read_bytes(), b'encoded')
            self.assertEqual(backup.read_bytes(), b'original')
            self.assertFalse(new.exists()); self.assertFalse(new_backup.exists())

    def test_delete_batch_continues_after_failure_and_updates_stats(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); first=root/'first.bak'; absent=root/'absent.bak'; last=root/'last.bak'
            first.touch(); last.touch()
            ui=EventLoop(); ui._finish_deleted_row=Mock(); ui._log=Mock()
            ui.session_stats=SessionStats(); ui.session_stats.complete(100,50,first)
            ui._start_file_task=lambda paths,work,done:run_background(ui,work,done)
            with patch('video_optimizer.gui.messagebox.askyesno',return_value=True), patch('video_optimizer.gui.messagebox.showwarning') as warning:
                OptimizerGUI._delete_backups(ui,[(p,p.with_suffix('.mkv')) for p in (first,absent,last)])
                ui.pump()
            self.assertFalse(first.exists()); self.assertFalse(last.exists())
            self.assertEqual(ui._finish_deleted_row.call_count,2)
            self.assertEqual(ui.session_stats.snapshot()['backups'],0)
            warning.assert_called_once()

    def test_rename_reserves_original_extension_backup_and_destination(self):
        source=Path('/media/old.mp4'); output=Path('/media/old.mkv'); new=Path('/media/new.mkv')
        app=SimpleNamespace(encoder=SimpleNamespace(completed_outputs={source:output},_start_file_task=Mock(return_value=True)),rename_busy=lambda p:(False,''))
        with patch('video_optimizer.combined_gui.load_config',return_value=SimpleNamespace(backup_suffix='.bak')):
            CombinedApp.rename_file_task(app,{output:new},Mock(),Mock())
        paths=app.encoder._start_file_task.call_args.args[0]
        self.assertTrue({source,output,new,Path('/media/old.mp4.bak'),Path('/media/new.mp4.bak')} <= paths)

    def test_cached_rename_does_not_query_nas(self):
        from video_optimizer.inspection import InspectionCache, MediaInspection
        old=Path('/nas/old.mkv'); new=Path('/nas/new.mkv')
        cache=object.__new__(InspectionCache); cache._lock=threading.RLock()
        cache._items={str(old):MediaInspection(old,100,123,'hevc',1920,1080,1000,60,'OK')}
        with patch.object(Path,'stat',side_effect=AssertionError('NAS stat on UI')), patch.object(Path,'resolve',side_effect=AssertionError('NAS resolve on UI')), patch('video_optimizer.inspection.threading.Thread'):
            cache.rename_cached({old:new})
        self.assertEqual(cache._items[str(new)].path,new)
        self.assertEqual(cache._items[str(new)].modified_ns,123)

    def test_cleaner_rename_uses_worker_completion(self):
        from mkvcleaner_gui import CleanerGUI
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); old=root/'old.mkv'; new=root/'new.mkv'
            old.write_bytes(b'video'); ui=EventLoop()
            ui._rename_allowed=lambda paths:True; ui._finish_rename=Mock()
            CleanerGUI._apply_rename_plan(ui,{old:new}); ui.pump()
            self.assertEqual(new.read_bytes(),b'video')
            self.assertFalse(old.exists())
            ui._finish_rename.assert_called_once_with([(old,new)])
