import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from video_optimizer.split_view import LogSplit


class LogSplitTests(unittest.TestCase):
    def ui(self, height=600):
        return SimpleNamespace(initialized=False,upper=object(),lower=Mock(winfo_reqheight=Mock(return_value=360)),
            log=Mock(),winfo_height=Mock(return_value=height),paneconfigure=Mock(),sash_place=Mock(),after_idle=Mock())

    def test_lower_minimum_uses_actual_font_and_list_gets_remainder(self):
        ui=self.ui()
        with patch('video_optimizer.split_view.tkfont.Font') as font:
            font.return_value.metrics.return_value=20
            LogSplit._initialize(ui)
        ui.paneconfigure.assert_called_once_with(ui.lower,minsize=300)
        ui.sash_place.assert_called_once_with(0,0,232)
        self.assertTrue(ui.initialized)

    def test_hidden_tab_waits_without_polling_and_later_initializes(self):
        ui=self.ui(1)
        LogSplit._initialize(ui)
        self.assertFalse(ui.initialized);ui.after_idle.assert_not_called()
        ui._initialize=Mock();LogSplit._resized(ui)
        ui.after_idle.assert_called_once_with(ui._initialize)
        ui.winfo_height.return_value=600
        with patch('video_optimizer.split_view.tkfont.Font') as font:
            font.return_value.metrics.return_value=20
            LogSplit._initialize(ui)
        self.assertTrue(ui.initialized)

    def test_revisiting_tab_does_not_reset_user_divider_position(self):
        ui=self.ui();ui.initialized=True
        LogSplit._initialize(ui)
        LogSplit._resized(ui)
        ui.paneconfigure.assert_not_called();ui.sash_place.assert_not_called();ui.after_idle.assert_not_called()

    def test_panes_stretch_independently_and_keep_their_own_bounds(self):
        first=self.ui();second=self.ui();first.add=Mock();second.add=Mock()
        first._initialize=Mock();second._initialize=Mock()
        for ui in (first,second):LogSplit.finish(ui,ui.upper,ui.lower,ui.log)
        first.add.assert_any_call(first.upper,minsize=100,stretch='always')
        first.add.assert_any_call(first.lower,minsize=100,stretch='never')
        first.initialized=True
        self.assertFalse(second.initialized)
