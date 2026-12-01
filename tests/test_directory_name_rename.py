import unittest
from pathlib import Path
from video_optimizer.rename_gui import proposed_path, RenameOptions

class DirectoryNameRenameTests(unittest.TestCase):
    def test_whole_filename_uses_each_parent_and_preserves_extension(self):
        options = RenameOptions(whole_filename=True, directory_name=True, replacement='ignored')
        for folder, suffix in [('Movie One (2025)', '.mp4'), ('Other Movie', '.mkv'), ('Third', '.AVI')]:
            path = Path('/media') / folder / ('old'+suffix)
            self.assertEqual(proposed_path(path, options), path.with_name(folder+suffix))
        self.assertEqual(options.replacement, 'ignored')

    def test_find_replace_uses_parent_as_literal_replacement(self):
        path = Path('/media/Movie [2025]/old - trailer.mkv')
        options = RenameOptions(find='old', directory_name=True)
        self.assertEqual(proposed_path(path, options).name, 'Movie [2025] - trailer.mkv')

    def test_other_controls_still_apply_to_directory_name(self):
        path = Path('/media/My Movie/old.mkv')
        options = RenameOptions(whole_filename=True, directory_name=True, prefix='New ', spaces_to_dots=True)
        self.assertEqual(proposed_path(path, options).name, 'New.My.Movie.mkv')

    def test_unchecking_restores_typed_replacement_behavior(self):
        path = Path('/media/My Movie/old.mkv')
        self.assertEqual(proposed_path(path, RenameOptions(whole_filename=True, replacement='Typed')).name, 'Typed.mkv')
