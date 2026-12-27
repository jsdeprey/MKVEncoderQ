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

    def test_busy_encoder_blocks_folder_operation(self):
        ui = SimpleNamespace(encoder=SimpleNamespace(running=True))
        with patch('video_optimizer.combined_gui.messagebox.showinfo') as info:
            started = CombinedApp.rename_folder_task(ui, {Path('/old'): Path('/new')}, Mock())
        self.assertFalse(started); info.assert_called_once()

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
