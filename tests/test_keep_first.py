import tempfile
import unittest
from pathlib import Path
from video_optimizer.rename_gui import RenameOptions, proposed_path, validate_rename_plan

class KeepFirstTests(unittest.TestCase):
    def test_different_lengths_trim_to_same_prefix(self):
        for filename in ('Series.S01E01.Group.mkv','Series.S01E02.MuchLongerGroup.mkv'):
            path=Path('/media')/filename
            result=proposed_path(path,RenameOptions(keep_first=13))
            self.assertEqual(result.stem,path.stem[:13])
            self.assertEqual(len(result.stem),13)
            self.assertEqual(result.suffix,'.mkv')

    def test_short_filename_is_not_padded(self):
        path=Path('/media/short.MP4')
        self.assertEqual(proposed_path(path,RenameOptions(keep_first=20)),path)

    def test_zero_is_off(self):
        path=Path('/media/long filename.mkv')
        self.assertEqual(proposed_path(path,RenameOptions(keep_first=0)),path)

    def test_limit_applies_after_other_controls_and_preserves_extension(self):
        path=Path('/media/Directory Name/old.mkv')
        options=RenameOptions(whole_filename=True,directory_name=True,prefix='New ',keep_first=9)
        self.assertEqual(proposed_path(path,options).name,'New Direc.mkv')

    def test_truncation_collision_is_rejected_before_rename(self):
        with tempfile.TemporaryDirectory() as folder:
            paths=[Path(folder)/name for name in ('Episode.A.mkv','Episode.B.mkv')]
            for p in paths:p.write_bytes(b'original')
            plan={p:proposed_path(p,RenameOptions(keep_first=7)) for p in paths}
            with self.assertRaisesRegex(ValueError,'More than one'):
                validate_rename_plan(plan)
            self.assertTrue(all(p.read_bytes()==b'original' for p in paths))
