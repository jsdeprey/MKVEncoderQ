import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from video_optimizer.rename_gui import (RenameGUI, RenameOptions, transform_stem,
                                       plan_folder_batch, execute_folder_batch)
from video_optimizer.combined_gui import CombinedApp


class FolderRenameTests(unittest.TestCase):
    def test_tools_transform_full_folder_name_and_preserve_file_extension(self):
        self.assertEqual(transform_stem('Some.Movie.1993.2160p', RenameOptions(dots_to_spaces=True)),
                         'Some Movie 1993 2160p')
        self.assertEqual(transform_stem('Movie.--1993', RenameOptions(clean_punctuation=True, dots_to_spaces=True)),
                         'Movie 1993')

    def test_mapping_includes_nested_files_backups_and_absent_logical_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); folder = root / 'Old.Movie'; new = root / 'Old Movie'
            folder.mkdir(); (folder / 'sub').mkdir()
            files = [folder / 'movie.mkv', folder / 'movie.mp4.bak', folder / 'sub' / 'other.txt']
            for path in files:
                path.write_text('content')
            absent = folder / 'movie.mp4'
            mapping = plan_folder_batch({folder: new}, [absent, root / 'unrelated.mp4'])
            self.assertEqual(mapping[absent], new / absent.name)
            self.assertNotIn(root / 'unrelated.mp4', mapping)
            execute_folder_batch({folder: new})
            for path in files:
                self.assertEqual(mapping[path].read_text(), 'content')
            reverse = {new: folder}
            plan_folder_batch(reverse)
            execute_folder_batch(reverse)
            self.assertTrue(files[0].exists())

    def test_conflicts_nested_folders_and_invalid_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); a = root / 'a'; b = root / 'b'
            a.mkdir(); b.mkdir(); (a / 'child').mkdir()
            for plan in ({a: b}, {a: root / 'CON'}, {a: root / 'bad.'},
                         {a: root / 'new', a / 'child': a / 'renamed'}):
                with self.assertRaises((ValueError, FileExistsError)):
                    plan_folder_batch(plan)
            self.assertTrue(a.exists()); self.assertTrue(b.exists())

    def test_batch_rolls_back_previous_folder_if_later_rename_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); a = root / 'a'; b = root / 'b'
            a.mkdir(); b.mkdir(); real = Path.rename
            def rename(path, destination):
                if path == b:
                    raise PermissionError('injected failure')
                return real(path, destination)
            with patch.object(Path, 'rename', rename), self.assertRaises(PermissionError):
                execute_folder_batch({a: root / 'aa', b: root / 'bb'})
            self.assertTrue(a.exists()); self.assertTrue(b.exists())
            self.assertFalse((root / 'aa').exists())

    def test_checked_videos_in_same_folder_produce_one_folder_operation(self):
        old = Path('/media/Movie.1993')
        ui = SimpleNamespace(options=lambda: RenameOptions(dots_to_spaces=True), _apply_folder_rename=Mock())
        with patch('video_optimizer.rename_gui.messagebox.askyesno', return_value=True):
            RenameGUI._apply_folder_paths(ui, [old / 'a.mp4', old / 'b.mkv'])
        ui._apply_folder_rename.assert_called_once_with({old: old.with_name('Movie 1993')}, on_success=None)

    def test_encoding_inside_folder_blocks_folder_operation(self):
        live = SimpleNamespace(root=Path('/media'), excluded_root=None,
            snapshot=lambda: [SimpleNamespace(path=Path('/media/old/movie.mkv'), status='Encoding')])
        ui = SimpleNamespace(encoder=SimpleNamespace(running=True, live=live))
        with patch('video_optimizer.combined_gui.messagebox.showinfo') as info:
            started = CombinedApp.rename_folder_task(ui, {Path('/media/old'): Path('/media/new')}, Mock())
        self.assertFalse(started)
        self.assertIn('encoding', info.call_args.args[1])

    def test_folder_mode_preview_uses_one_target_for_shared_parent(self):
        folder = Path('/media/Movie.1993')
        paths = [folder / 'a.mp4', folder / 'b.mkv']
        rows = {str(path): ['☑', path.name, path.name, str(folder), 'Ready'] for path in paths}
        table = Mock()
        table.get_children.return_value = list(rows)
        def item(iid, field=None, **kwargs):
            if kwargs:
                rows[iid] = kwargs['values']
            return rows[iid]
        table.item.side_effect = item
        ui = SimpleNamespace(table=table, paths={str(p): p for p in paths},
                             options=lambda: RenameOptions(dots_to_spaces=True, numbering=True),
                             folder_mode_var=SimpleNamespace(get=lambda: True),
                             busy_callback=lambda path: (False, ''))
        RenameGUI.refresh_preview(ui)
        self.assertEqual(rows[str(paths[0])][1], 'Movie.1993')
        self.assertEqual(rows[str(paths[0])][2], rows[str(paths[1])][2])
        self.assertEqual(rows[str(paths[0])][3], '/media')

    def test_coordinated_folder_rename_updates_roots_and_reserves_all_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); folder = root / 'Movie.1993'; folder.mkdir()
            video = folder / 'video.mkv'; video.touch()
            logical = folder / 'video.mp4'
            new = root / 'Movie 1993'
            variable = lambda value: SimpleNamespace(get=lambda: value, set=Mock())
            live = SimpleNamespace(snapshot=lambda: [], completed={video, logical}, root=folder, excluded_root=None)
            encoder = SimpleNamespace(running=False, directory_discovery_active=False,
                _inspection_work_pending=lambda: False, completed_outputs={logical: video},
                input_var=variable(str(folder)), _all_table_rows=lambda: [str(logical)],
                live=live, last_idle_scan_root=folder)
            tasks = []
            def start(paths, work, finished):
                tasks.append(paths)
                finished(work(), None)
                return True
            encoder._start_file_task = start
            ui = SimpleNamespace(encoder=encoder,
                renamer=SimpleNamespace(paths={str(video): video}, input_var=variable(str(folder))),
                cleaner=SimpleNamespace(running=False, input_var=variable(str(folder))))
            def background(owner, work, finished):
                finished(work(), None)
                return True
            done = Mock()
            with patch('video_optimizer.combined_gui.run_background', side_effect=background):
                self.assertTrue(CombinedApp.rename_folder_task(ui, {folder: new}, done))
            mapping, error = done.call_args.args
            self.assertIsNone(error)
            self.assertEqual(mapping[logical], new / logical.name)
            self.assertTrue({logical, video, new / logical.name, new / video.name} <= tasks[0])
            self.assertEqual(live.root, new)
            encoder.input_var.set.assert_called_once_with(str(new))
            self.assertTrue((new / video.name).exists())

    def test_waiting_folder_can_move_during_unrelated_encode_without_reordering(self):
        from video_optimizer.queueing import LiveQueue
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); old = root / 'Waiting.Show'; new = root / 'Waiting Show'
            old.mkdir(); other = root / 'other'; other.mkdir()
            waiting = old / 'episode.mp4'; active = other / 'active.mkv'
            waiting.write_bytes(b'original'); active.write_bytes(b'encoding')
            live = LiveQueue(root, 0)
            live.add_manual([(active, root), (waiting, root)])
            live.set_status(active, 'Encoding'); live.set_status(waiting, 'Waiting')
            item = live.items[waiting]
            variable = lambda value: SimpleNamespace(get=lambda: value, set=Mock())
            encoder = SimpleNamespace(running=True, directory_discovery_active=True,
                inspection_active_path=other / 'inspect.mkv', completed_outputs={},
                input_var=variable(str(root)), _all_table_rows=lambda: [str(active), str(waiting)],
                live=live, last_idle_scan_root=root)
            ui = SimpleNamespace(encoder=encoder,
                renamer=SimpleNamespace(paths={str(waiting): waiting}, input_var=variable(str(old))),
                cleaner=SimpleNamespace(running=True, row_ids={active: 'row'}, input_var=variable(str(other))))
            calls = []
            def start(paths, work, finished):
                self.assertTrue(live.reserve_retained(paths))
                try:
                    self.assertIsNone(live.claim_waiting())
                    finished(work(), None)
                finally:
                    live.release_retained(paths)
                return True
            encoder._start_file_task = start
            def background(owner, work, finished):
                finished(work(), None); return True
            def done(mapping, error):
                self.assertIsNone(error)
                calls.append(mapping)
                live.rename_paths(mapping)
            with patch('video_optimizer.combined_gui.run_background', side_effect=background):
                self.assertTrue(CombinedApp.rename_folder_task(ui, {old: new}, done))
            renamed = new / waiting.name
            self.assertEqual(list(live.items), [active, renamed])
            self.assertIs(live.items[renamed], item)
            self.assertEqual(item.status, 'Waiting')
            self.assertEqual(renamed.read_bytes(), b'original')
            self.assertEqual(live.claim_waiting().path, renamed)
            self.assertEqual(live.items[active].status, 'Encoding')
            self.assertEqual(len(calls), 1)

    def test_current_scan_root_still_needs_stopped_session(self):
        root = Path('/media')
        ui = SimpleNamespace(encoder=SimpleNamespace(running=True,
            live=SimpleNamespace(root=root, excluded_root=None)))
        reason = CombinedApp.folder_rename_busy_reason(ui, {root: root.with_name('newmedia')})
        self.assertIn('input or output root', reason)

    def test_inspection_in_selected_folder_is_busy_but_sibling_is_not(self):
        folder = Path('/media/show'); plan = {folder: folder.with_name('new-show')}
        encoder = SimpleNamespace(running=True, live=None,
            inspection_active_path=folder / 'a.mp4')
        ui = SimpleNamespace(encoder=encoder)
        self.assertIn('inspected', CombinedApp.folder_rename_busy_reason(ui, plan))
        encoder.inspection_active_path = Path('/media/other/a.mp4')
        self.assertEqual(CombinedApp.folder_rename_busy_reason(ui, plan), '')

    def test_newly_active_file_blocks_before_disk_rename(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); old = root / 'show'; old.mkdir(); new = root / 'new-show'
            path = old / 'a.mkv'; path.touch()
            item = SimpleNamespace(path=path, status='Waiting')
            live = SimpleNamespace(root=root, excluded_root=None, completed=set(), snapshot=lambda: [item])
            variable = lambda value: SimpleNamespace(get=lambda: value, set=Mock())
            encoder = SimpleNamespace(running=True, completed_outputs={}, live=live,
                input_var=variable(str(root)), _all_table_rows=lambda: [str(path)], _start_file_task=Mock())
            ui = SimpleNamespace(encoder=encoder, renamer=SimpleNamespace(paths={str(path): path}, input_var=variable(str(old))),
                                 cleaner=SimpleNamespace(running=False, input_var=variable(str(root))))
            def background(owner, work, finished):
                mapping = work(); item.status = 'Sampling'; finished(mapping, None); return True
            done = Mock()
            with patch('video_optimizer.combined_gui.run_background', side_effect=background):
                CombinedApp.rename_folder_task(ui, {old: new}, done)
            encoder._start_file_task.assert_not_called()
            self.assertIsInstance(done.call_args.args[1], RuntimeError)
            self.assertTrue(path.exists()); self.assertFalse(new.exists())
