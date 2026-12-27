import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from mkvcleaner_gui import SettingsDialog, CleanerGUI
from mkvcleaner_core.config import CleanerConfig
from mkvcleaner_core.models import MediaFile
from mkvcleaner_core.workers import clean_inspected, process_files
from video_optimizer.rename_gui import execute_rename_plan


class ToolRequirementsTests(unittest.TestCase):
    def test_cleaner_settings_lists_ffmpeg_even_when_mkvtoolnix_missing(self):
        ui = SimpleNamespace(vars={'mkvmerge_path': SimpleNamespace(get=lambda: '')}, tool_status=Mock())
        with patch('mkvcleaner_gui.locate_mkvmerge', side_effect=FileNotFoundError()), patch(
                'mkvcleaner_gui.resolve_program', side_effect=lambda name: '/tools/ffprobe.exe' if name == 'ffprobe' else None):
            SettingsDialog._update_tool_status(ui)
        text = ui.tool_status.set.call_args.args[0]
        self.assertIn('mkvmerge.exe: Missing', text)
        self.assertIn('ffmpeg.exe: Missing — required for MP4 cleanup', text)
        self.assertIn('ffprobe.exe: Found — /tools/ffprobe.exe', text)

    def test_missing_mp4_tools_fail_only_mp4s_in_mixed_batch(self):
        mkv = MediaFile(Path('/movies/a.mkv')); mp4 = MediaFile(Path('/movies/b.mp4'))
        def inspect(media, tool, config):
            media.clean_reasons = ['Title']; media.status = 'Ready'
        def clean(media, *args):
            media.status = 'Cleaned'; return media
        with patch('mkvcleaner_core.mp4.resolve_program', return_value=None), patch(
                'mkvcleaner_core.workers.inspect_for_cleaning', side_effect=inspect), patch(
                'mkvcleaner_core.workers.clean_inspected', side_effect=clean):
            process_files([mp4, mkv], Path('mkvmerge'), CleanerConfig(include_mp4=True))
        self.assertEqual(mp4.status, 'Failed'); self.assertIn('ffmpeg', mp4.error)
        self.assertEqual(mkv.status, 'Cleaned')

    def test_mp4_rename_needs_no_media_helpers(self):
        with tempfile.TemporaryDirectory() as directory:
            old = Path(directory) / 'old.mp4'; new = old.with_name('new.mp4'); old.write_bytes(b'original')
            with patch('video_optimizer.tools.resolve_program', side_effect=AssertionError('Rename must not inspect helpers')):
                execute_rename_plan({old: new})
            self.assertEqual(new.read_bytes(), b'original')
