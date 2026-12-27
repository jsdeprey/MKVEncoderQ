import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from video_optimizer.config import Config
from video_optimizer.gui import OptimizerGUI


class BatchRevertTests(unittest.TestCase):
    def test_batch_restores_mixed_formats_and_continues_after_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [root / name for name in ('first.mkv', 'missing.mkv', 'last.mp4')]
            outputs = {source: source.with_suffix('.mkv') for source in sources}
            for output in outputs.values():
                output.write_bytes(b'encoded')
            for source in (sources[0], sources[2]):
                Path(str(source) + '.bak').write_bytes(b'original')
            tasks = []
            ui = SimpleNamespace(run_config=Config(), completed_outputs=outputs,
                                 _finish_revert=Mock(), _log=Mock())
            ui._start_file_task = lambda paths, work, done: tasks.append((paths, work, done)) or True
            with patch('video_optimizer.gui.messagebox.askyesno', return_value=True) as confirm:
                OptimizerGUI._revert_backups(ui, sources + [sources[0]])
            confirm.assert_called_once()
            self.assertEqual(len(tasks), 1)
            paths, work, done = tasks[0]
            self.assertTrue(set(sources) <= paths)
            self.assertTrue(set(outputs.values()) <= paths)
            self.assertTrue({Path(str(p) + '.bak') for p in sources} <= paths)
            with patch('video_optimizer.gui.resolve_program', return_value='ffprobe'), patch(
                    'video_optimizer.gui.inspect_media', return_value=SimpleNamespace(audio_streams=3)):
                result = work()
            with patch('video_optimizer.gui.messagebox.showwarning') as warning, patch.object(
                    OptimizerGUI, '_set_audio_count') as audio:
                done(result, None)
            self.assertEqual(ui._finish_revert.call_count, 2)
            self.assertEqual(audio.call_count, 2)
            warning.assert_called_once()
            for source in (sources[0], sources[2]):
                self.assertEqual(source.read_bytes(), b'original')
                self.assertFalse(Path(str(source) + '.bak').exists())
            self.assertFalse(outputs[sources[2]].exists())
            self.assertEqual(outputs[sources[1]].read_bytes(), b'encoded')

    def test_cancel_starts_no_worker(self):
        ui = SimpleNamespace(run_config=Config(), completed_outputs={}, _start_file_task=Mock())
        with patch('video_optimizer.gui.messagebox.askyesno', return_value=False):
            OptimizerGUI._revert_backups(ui, [Path('/a.mkv'), Path('/b.mkv')])
        ui._start_file_task.assert_not_called()

    def test_single_selection_uses_existing_revert(self):
        ui = SimpleNamespace(_revert_to_backup=Mock())
        OptimizerGUI._revert_backups(ui, [Path('/a.mkv'), Path('/a.mkv')])
        ui._revert_to_backup.assert_called_once_with(Path('/a.mkv'))


class RevertFilenameTests(unittest.TestCase):
    def test_restored_original_filename_and_path_replace_encoded_display(self):
        for extension in ('.mp4', '.avi', '.mkv'):
            with self.subTest(extension=extension):
                source = Path('/media/Movie.1993' + extension)
                output = source.with_suffix('.mkv')
                values = ['', '', output.name, 'Completed'] + [''] * 13
                table = Mock()
                table.item.return_value = values
                ui = SimpleNamespace(
                    table=table, completed_outputs={source: output},
                    deleted_backups=set(), force_encode_paths=set(), clean_paths=set(),
                    file_selection={source: True}, live=Mock(),
                    _refresh_encode_all_heading=Mock(), _refresh_force_all_heading=Mock(),
                    _log=Mock(), mark_filenames_with_spaces=False,
                    mark_filenames_missing_year_or_episode=False)
                with patch.object(OptimizerGUI, '_cleanup_enabled', return_value=False):
                    OptimizerGUI._finish_revert(ui, source, output, Path(str(source) + '.bak'))
                updated = table.item.call_args.kwargs['values']
                self.assertEqual(updated[2], source.name)
                self.assertEqual(updated[11], str(source.parent))
                self.assertEqual(updated[3], 'Reverted')
                self.assertNotIn(source, ui.completed_outputs)
                self.assertFalse(ui.file_selection[source])
                ui.live.mark_reverted.assert_called_once_with(source)
