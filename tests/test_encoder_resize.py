import inspect
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from video_optimizer.gui import OptimizerGUI


class EncoderResizeTests(unittest.TestCase):
    def ui(self,total,requested):
        return SimpleNamespace(encoder_panes=Mock(winfo_height=Mock(return_value=total)),
            encoder_detail_frame=Mock(winfo_reqheight=Mock(return_value=requested)),
            encoder_list_frame=object(),log=Mock(),after=Mock())

    def test_smaller_height_reserves_progress_and_four_log_lines(self):
        ui=self.ui(420,360)
        with patch('video_optimizer.gui.tkfont.Font') as font:
            font.return_value.metrics.return_value=18
            OptimizerGUI._initialize_encoder_panes(ui)
        calls=ui.encoder_panes.paneconfigure.call_args_list
        self.assertEqual(calls[0].args,(ui.encoder_detail_frame,))
        self.assertEqual(calls[0].kwargs['minsize'],306)
        ui.encoder_panes.sash_place.assert_called_once_with(0,0,100)
        self.assertGreaterEqual(420-100-8,306)

    def test_font_scaling_increases_the_protected_height(self):
        ui=self.ui(580,430)
        with patch('video_optimizer.gui.tkfont.Font') as font:
            font.return_value.metrics.return_value=25
            OptimizerGUI._initialize_encoder_panes(ui)
        self.assertEqual(ui.encoder_panes.paneconfigure.call_args_list[0].kwargs['minsize'],355)
        ui.encoder_panes.sash_place.assert_called_once_with(0,0,142)

    def test_larger_height_gives_extra_space_to_the_list(self):
        ui=self.ui(1000,360)
        with patch('video_optimizer.gui.tkfont.Font') as font:
            font.return_value.metrics.return_value=18
            OptimizerGUI._initialize_encoder_panes(ui)
        ui.encoder_panes.sash_place.assert_called_once_with(0,0,632)

    def test_hidden_tab_defers_initial_sash_until_mapped(self):
        ui=self.ui(1,360)
        ui._initialize_encoder_panes=Mock()
        OptimizerGUI._initialize_encoder_panes(ui)
        ui.after.assert_called_once_with(50,ui._initialize_encoder_panes)
        ui.encoder_panes.sash_place.assert_not_called()
