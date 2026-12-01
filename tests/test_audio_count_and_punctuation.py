import json
import tempfile
import unittest
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from video_optimizer.gui import OptimizerGUI, ENCODER_DISPLAY_COLUMNS
from video_optimizer.inspection import InspectionCache, MediaInspection, inspection_from_media
from video_optimizer.models import MediaInfo, Stream
from video_optimizer.rename_gui import RenameOptions, proposed_path, validate_rename_plan
from video_optimizer.config import Config


def result(path, count):
    return MediaInspection(path,100,1,'hevc',1920,1080,1000,60,'OK',count)


class AudioCountTests(unittest.TestCase):
    def test_count_uses_audio_streams_not_channels_or_other_tracks(self):
        media=MediaInfo(Path('/nas/movie.mkv'),60,1000,100,(
            Stream(0,'video','hevc'),Stream(1,'audio','aac',channels=6),
            Stream(2,'audio','ac3',channels=2),Stream(3,'subtitle','srt')))
        with patch.object(Path,'resolve',lambda p:p):
            self.assertEqual(inspection_from_media(media,1).audio_streams,2)
            self.assertEqual(inspection_from_media(replace(media,streams=(media.streams[0],)),1).audio_streams,0)

    def test_audio_column_is_directly_after_media(self):
        self.assertEqual(ENCODER_DISPLAY_COLUMNS[ENCODER_DISPLAY_COLUMNS.index('media')+1],'audio_count')

    def test_inspection_populates_count_without_changing_existing_row_fields(self):
        path=Path('/nas/movie.mkv'); values=['—']*16;values[3]='Completed';values[15]='Present'
        ui=SimpleNamespace(live=SimpleNamespace(items={path:None}),table=Mock())
        ui.table.item.return_value=values
        OptimizerGUI._update_row_media(ui,path,result(path,2))
        updated=ui.table.item.call_args.kwargs['values']
        self.assertEqual(updated[16],'2'); self.assertEqual(updated[15],'Present')
        self.assertEqual(updated[3],'Completed')

    def test_count_update_only_changes_one_cell_and_no_view_or_selection(self):
        path=Path('/nas/movie.mkv')
        ui=SimpleNamespace(inspection_results={path:result(path,3)},table=Mock(),
            apply_media_view=Mock(),_apply_filter_to_path=Mock(),filter_order=[str(path)],filtered_rows=set())
        for count,label in [(1,'1'),(0,'0'),(None,'—')]:
            ui.table.reset_mock()
            OptimizerGUI._set_audio_count(ui,path,count)
            ui.table.set.assert_called_once_with(str(path),'audio_count',label)
            ui.table.move.assert_not_called();ui.table.detach.assert_not_called()
            ui.table.selection_set.assert_not_called();ui.table.item.assert_not_called()
            self.assertEqual(ui.inspection_results[path].audio_streams,count)
        ui.apply_media_view.assert_not_called();ui._apply_filter_to_path.assert_not_called()
        self.assertEqual(ui.filter_order,[str(path)]);self.assertEqual(ui.filtered_rows,set())

    def test_cache_persists_count_and_skips_older_entries_without_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=(root/'movie.mkv').resolve();path.touch();cache=InspectionCache(root/'cache.json')
            original=result(path,4);cache.put(original)
            loaded=InspectionCache(cache.path)
            self.assertEqual(loaded._items[str(path)].audio_streams,4)
            payload=json.loads(cache.path.read_text());payload[str(path)].pop('audio_streams')
            cache.path.write_text(json.dumps(payload))
            self.assertNotIn(str(path),InspectionCache(cache.path)._items)

    def test_revert_gets_restored_audio_count_in_worker_without_refilter(self):
        source=Path('/nas/movie.mp4');output=Path('/nas/movie.mkv');work_items=[]
        ui=SimpleNamespace(completed_outputs={source:output},run_config=Config(),retained_action_paths={},
            inspection_results={source:result(source,1)},table=Mock(),_finish_revert=Mock())
        ui._start_file_task=lambda paths,work,done:work_items.append((work,done)) or True
        with patch('video_optimizer.gui.messagebox.askyesno',return_value=True):
            OptimizerGUI._revert_to_backup(ui,source)
        with patch('video_optimizer.gui._restore_backup_transaction') as restore,patch('video_optimizer.gui.resolve_program',return_value='ffprobe'),patch('video_optimizer.gui.inspect_media',return_value=result(source,3)) as inspect:
            work,done=work_items[0];count=work();done(count,None)
        restore.assert_called_once();inspect.assert_called_once_with(source,'ffprobe')
        self.assertEqual(ui.inspection_results[source].audio_streams,3)
        ui.table.set.assert_called_once_with(str(source),'audio_count','3')


class PunctuationTests(unittest.TestCase):
    def test_requested_combination(self):
        path=Path('/media/Movie_(2024)--Extended,...Cut.mkv')
        self.assertEqual(proposed_path(path,RenameOptions(clean_punctuation=True,spaces_to_dots=True)).name,'Movie.2024.Extended.Cut.mkv')

    def test_cleanup_alone_keeps_words_separate_and_extension_intact(self):
        path=Path('/media/A_(B),C--D__E...F.MP4')
        self.assertEqual(proposed_path(path,RenameOptions(clean_punctuation=True)).name,'A B C D E.F.MP4')

    def test_single_periods_stay_and_off_retains_original(self):
        path=Path('/media/Show.S01E02_(2024).mkv')
        self.assertEqual(proposed_path(path,RenameOptions()),path)
        self.assertEqual(proposed_path(path,RenameOptions(clean_punctuation=True,spaces_to_dots=True)).name,'Show.S01E02.2024.mkv')

    def test_cleanup_runs_before_keep_first_and_after_directory_replacement(self):
        path=Path('/media/Movie_(2024)/old.mkv')
        self.assertEqual(proposed_path(path,RenameOptions(whole_filename=True,directory_name=True,clean_punctuation=True,spaces_to_dots=True,keep_first=10)).name,'Movie.2024.mkv')

    def test_empty_cleanup_or_duplicate_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);paths=[root/'A-B.mkv',root/'A_B.mkv']
            for p in paths:p.touch()
            with self.assertRaises(ValueError):
                validate_rename_plan({p:proposed_path(p,RenameOptions(clean_punctuation=True)) for p in paths})
            empty=root/'_--(),.mkv';empty.touch()
            with self.assertRaises(ValueError):
                validate_rename_plan({empty:proposed_path(empty,RenameOptions(clean_punctuation=True))})
