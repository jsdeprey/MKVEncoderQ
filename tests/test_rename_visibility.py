import queue
import threading
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from video_optimizer.gui import OptimizerGUI
from video_optimizer.inspection import MediaInspection
from video_optimizer.queueing import LiveQueue


class Table:
    def __init__(self, paths, visible):
        self.rows = {str(p): dict(values=['☰', '', p.name, 'Completed', '100%', '', '', '', '', '', '☑ Encode', str(p.parent), '', 'HEVC', 'OK', 'Present'], tags=()) for p in paths}
        self.visible = [str(p) for p in visible]
    def get_children(self): return tuple(self.visible)
    def exists(self, iid): return iid in self.rows
    def selection(self): return ()
    def index(self, iid): return self.visible.index(iid) if iid in self.visible else 0
    def item(self, iid, field=None, **kwargs):
        if kwargs: self.rows[iid].update(kwargs)
        return self.rows[iid][field] if field else self.rows[iid]
    def delete(self, iid):
        self.rows.pop(iid)
        if iid in self.visible: self.visible.remove(iid)
    def insert(self, parent, index, iid, **kwargs):
        self.rows[iid] = kwargs
        self.visible.insert(min(index,len(self.visible)),iid)
    def detach(self, iid):
        if iid in self.visible: self.visible.remove(iid)
    def move(self, iid, parent, index):
        self.detach(iid); self.visible.append(iid)
    def selection_add(self, iid): pass


def gui_fixture(paths, visible, outputs=None):
    return SimpleNamespace(
        table=Table(paths,visible), live=None, reanalyze_target=None,
        force_encode_paths=set(),clean_paths=set(),file_selection={p:True for p in paths},
        dropped_entries={},deleted_backups=set(),completed_outputs=outputs or {},
        inspection_results={p:MediaInspection(p,100,200,'hevc',1920,1080,1000,60,'OK') for p in paths},
        inspection_errors={},inspection_lock=threading.Lock(),inspection_queue=queue.Queue(),
        inspection_enqueued=set(),inspection_cache=Mock(),
        filter_order=[str(p) for p in paths],filtered_rows={str(p) for p in paths if p not in visible},
        apply_media_view=Mock(side_effect=AssertionError('Rename must not reapply Wasteful filter')),
        _refresh_force_all_heading=Mock(),_refresh_encode_all_heading=Mock(),
        _refresh_clean_all_heading=Mock(),_refresh_missing_button=Mock())


class RenameVisibilityTests(unittest.TestCase):
    def test_completed_rows_remain_in_247_visible_out_of_2651_inventory(self):
        paths=[Path('/nas/series')/f'Episode-{i}.mkv' for i in range(2651)]
        visible=paths[200:447]
        ui=gui_fixture(paths,visible)
        mapping={p:p.with_name(p.stem+'-renamed.mkv') for p in visible[10:20]}
        OptimizerGUI.paths_renamed(ui,mapping)
        self.assertEqual(ui.table.visible,[str(mapping.get(p,p)) for p in visible])
        self.assertEqual(len(ui.table.rows),2651)
        self.assertEqual(len(ui.filtered_rows),2404)
        self.assertEqual(sum(ui.file_selection.values()),2651)
        ui.apply_media_view.assert_not_called()

    def test_hidden_renamed_rows_stay_hidden_and_undo_keeps_visible_order(self):
        a,b,c=[Path('/nas')/name for name in ('a.mkv','b.mkv','c.mkv')]
        ui=gui_fixture([a,b,c],[c,a])
        mapping={a:a.with_name('new-a.mkv'),b:b.with_name('new-b.mkv')}
        OptimizerGUI.paths_renamed(ui,mapping)
        self.assertEqual(ui.table.visible,[str(c),str(mapping[a])])
        self.assertIn(str(mapping[b]),ui.filtered_rows)
        OptimizerGUI.paths_renamed(ui,{new:old for old,new in mapping.items()})
        self.assertEqual(ui.table.visible,[str(c),str(a)])
        self.assertEqual(ui.filtered_rows,{str(b)})

    def test_mp4_logical_row_survives_renamed_completed_mkv(self):
        source=Path('/nas/old.mp4');output=Path('/nas/old.mkv');new=Path('/nas/new.mkv')
        ui=gui_fixture([source],[source],{source:output})
        OptimizerGUI.paths_renamed(ui,{output:new})
        logical=new.with_suffix('.mp4')
        self.assertEqual(ui.table.visible,[str(logical)])
        self.assertEqual(ui.completed_outputs,{logical:new})
        self.assertTrue(ui.table.rows[str(logical)]['values'][2].endswith('new.mkv'))


class RenameCompletedHistoryTests(unittest.TestCase):
    def test_renamed_generated_output_is_not_rediscovered(self):
        for suffix, displayed in [('.mp4', True), ('.mkv', True), ('.mkv', False)]:
            with self.subTest(suffix=suffix, displayed=displayed), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                source = root / ('original' + suffix)
                output = root / 'original.mkv'
                destination = root / 'short.mkv'
                output.write_bytes(b'video')
                paths = [source] if displayed else []
                ui = gui_fixture(paths, paths, {source: output} if displayed else {})
                ui.live = LiveQueue(root, 0)
                ui.live.completed.update({source, output})
                output.rename(destination)
                OptimizerGUI.paths_renamed(ui, {output: destination})
                self.assertIn(destination, ui.live.completed)
                ui.live.refresh()
                ui.live.refresh()
                self.assertNotIn(destination, ui.live.items)
                self.assertFalse(ui.live.has_pending())
                destination.rename(output)
                OptimizerGUI.paths_renamed(ui, {destination: output})
                self.assertIn(output, ui.live.completed)
                ui.live.refresh_incremental()
                self.assertNotIn(output, ui.live.items)
