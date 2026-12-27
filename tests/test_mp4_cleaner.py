import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mkvcleaner_core.config import CleanerConfig
from mkvcleaner_core.models import MediaFile
from mkvcleaner_core.mp4 import probe, descriptive_tags
from mkvcleaner_core.scanner import scan_iter
from mkvcleaner_core.workers import process_files


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
class MP4CleanerTests(unittest.TestCase):
    def make_file(self, root):
        path = root / 'tagged.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=32x32:rate=5',
                        '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', '1',
                        '-c:v', 'libx264', '-c:a', 'aac', '-metadata', 'title=Private title',
                        '-metadata', 'artist=Private artist', '-metadata:s:a:0', 'language=eng',
                        str(path)], check=True, capture_output=True)
        return path

    def packets(self, path):
        result = subprocess.run(['ffprobe', '-v', 'error', '-show_packets', '-show_data_hash',
                                 'sha256', '-show_entries', 'packet=stream_index,data_hash',
                                 '-of', 'json', str(path)], check=True, capture_output=True, text=True)
        return json.loads(result.stdout)['packets']

    def test_opt_in_real_cleanup_preserves_packets_languages_and_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); path = self.make_file(root)
            original = path.read_bytes(); packets = self.packets(path)
            self.assertEqual(list(scan_iter(root, True)), [])
            self.assertEqual([m.path for m in scan_iter(root, True, include_mp4=True)], [path])
            config = CleanerConfig(include_mp4=True, keep_backup=True)
            media = process_files([MediaFile(path)], Path('unused-mkvmerge'), config)[0]
            self.assertEqual(media.status, 'Cleaned', media.error)
            self.assertTrue(media.verified)
            self.assertEqual(media.backup_path.read_bytes(), original)
            self.assertEqual(self.packets(path), packets)
            self.assertFalse(descriptive_tags(probe(path, 'ffprobe')))
            self.assertEqual(probe(path, 'ffprobe')['streams'][1]['tags']['language'], 'eng')
            again = process_files([MediaFile(path)], Path('unused'), config)[0]
            self.assertEqual(again.status, 'Skipped')

    def test_verification_failure_leaves_original_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.make_file(Path(directory)); original = path.read_bytes()
            with patch('mkvcleaner_core.mp4.verify', side_effect=RuntimeError('injected verification failure')):
                media = process_files([MediaFile(path)], Path('unused'), CleanerConfig(include_mp4=True))[0]
            self.assertEqual(media.status, 'Failed')
            self.assertEqual(path.read_bytes(), original)
            self.assertFalse(list(path.parent.glob('.mkvclean-temp.*')))

    def test_disabled_and_dry_run_do_not_modify_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.make_file(Path(directory)); original = path.read_bytes()
            for config, expected in [(CleanerConfig(), 'Failed'),
                                     (CleanerConfig(include_mp4=True, dry_run=True), 'Dry-run')]:
                media = process_files([MediaFile(path)], Path('unused'), config)[0]
                self.assertEqual(media.status, expected, media.error)
                self.assertEqual(path.read_bytes(), original)
