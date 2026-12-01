import inspect
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from video_optimizer.activity_log import ActivityLogPanel, append_log
from video_optimizer.gui import OptimizerGUI
from video_optimizer.rename_gui import RenameGUI
from mkvcleaner_gui import CleanerGUI


class Value:
    def __init__(self, value): self.value=value
    def get(self): return self.value
    def set(self, value): self.value=value


class Text:
    def __init__(self):
        self.contents='';self.position='12.0';self.seen=[];self.bindings={};self.master=Mock();self.state='disabled'
    def configure(self, **kwargs):
        self.state=kwargs.get('state', self.state)
    def insert(self, index, message): self.contents+=message
    def see(self, index): self.seen.append(index); self.position='end'
    def yview(self, *args):
        if args:self.position=args
        return (0.1,0.4)
    def index(self, where): return '12.0'
    def get(self, first, last): return self.contents
    def cget(self, option): return 'black'
    def winfo_toplevel(self): return Mock()
    def bind(self, sequence, callback, **kwargs): self.bindings[sequence]=callback
    def pack(self, **kwargs): pass


def panel():
    p=object.__new__(ActivityLogPanel)
    p.text=Text();p.title='Encoder';p.following=True;p.follow_var=Value(True)
    p.status_var=Value('Following');p.window=None;p.expanded_text=None;p.expand_button=Mock()
    p.text._activity_log_panel=p
    return p


class ActivityLogTests(unittest.TestCase):
    def test_following_appends_to_both_views_and_keeps_tailing(self):
        p=panel();p.expanded_text=Text()
        for i in range(100):append_log(p.text,f'{i}\n')
        self.assertEqual(p.text.contents,p.expanded_text.contents)
        self.assertEqual(len(p.text.seen),100)
        self.assertEqual(len(p.expanded_text.seen),100)
        self.assertEqual(p.text.state,'disabled');self.assertEqual(p.expanded_text.state,'disabled')

    def test_paused_appends_do_not_move_either_view(self):
        p=panel();p.expanded_text=Text();p.set_follow(False)
        for i in range(100):p.append(f'{i}\n')
        self.assertEqual(p.text.position,'12.0');self.assertEqual(p.expanded_text.position,'12.0')
        self.assertEqual(p.text.seen,[]);self.assertEqual(p.expanded_text.seen,[])
        self.assertFalse(p.follow_var.get());self.assertEqual(p.status_var.get(),'Paused')

    def test_follow_button_jumps_to_latest_and_resumes(self):
        p=panel();p.expanded_text=Text();p.set_follow(False);p.append('old\n')
        p.set_follow(True);p.append('new\n')
        self.assertEqual(p.text.seen,['end','end']);self.assertEqual(p.expanded_text.seen,['end','end'])
        self.assertTrue(p.follow_var.get());self.assertEqual(p.status_var.get(),'Following')

    def test_scroll_up_and_keyboard_pause_without_suppressing_native_scroll(self):
        p=panel()
        with patch('video_optimizer.activity_log.ttk.Scrollbar') as scrollbar:
            p._wire_scrolling(p.text)
            for key in ('<Button-4>','<KeyPress-Up>','<KeyPress-Prior>','<KeyPress-Home>','<B1-Motion>'):
                p.set_follow(True)
                self.assertIsNone(p.text.bindings[key](SimpleNamespace()))
                self.assertFalse(p.following)
            p.set_follow(True)
            scrollbar.call_args.kwargs['command']('moveto','0.25')
            self.assertFalse(p.following);self.assertEqual(p.text.position,('moveto','0.25'))

    def test_wheel_down_does_not_automatically_resume(self):
        p=panel();p._mousewheel(SimpleNamespace(delta=120));self.assertFalse(p.following)
        p._mousewheel(SimpleNamespace(delta=-120));self.assertFalse(p.following)

    def test_expanded_window_copies_log_then_stays_live_and_collapses_without_jumping(self):
        p=panel();p.set_follow(False);p.append('before\n');expanded=Text();window=Mock()
        with patch('video_optimizer.activity_log.tk.Toplevel',return_value=window),patch('video_optimizer.activity_log.tk.Text',return_value=expanded),patch('video_optimizer.activity_log.ttk.Frame'),patch('video_optimizer.activity_log.ttk.Button'),patch.object(p,'_follow_controls'),patch.object(p,'_wire_scrolling'):
            p.toggle_expanded()
            self.assertEqual(expanded.contents,'before\n')
            self.assertEqual(expanded.position,('12.0',))
            p.append('during\n');self.assertEqual(expanded.contents,'before\nduring\n')
            self.assertEqual(expanded.seen,[])
            self.assertEqual(window.protocol.call_args.args[0],'WM_DELETE_WINDOW')
            p.toggle_expanded()
            self.assertIsNone(p.window);self.assertIsNone(p.expanded_text)
            window.destroy.assert_called_once();self.assertEqual(p.text.seen,[])
            p.append('after\n')
            self.assertEqual(p.text.contents,'before\nduring\nafter\n')
            self.assertFalse(p.following)

    def test_text_is_readonly_again_if_insert_fails(self):
        text=Text();text.insert=Mock(side_effect=RuntimeError('insert failed'))
        with self.assertRaises(RuntimeError):ActivityLogPanel._insert(text,'message',True)
        self.assertEqual(text.state,'disabled')

    def test_each_tab_has_independent_follow_state(self):
        first=panel();second=panel();first.set_follow(False)
        first.append('one\n');second.append('two\n')
        self.assertEqual(first.text.seen,[]);self.assertEqual(second.text.seen,['end'])

    def test_all_three_tabs_use_shared_controls_and_append_behavior(self):
        for cls,attribute in ((OptimizerGUI,'log'),(RenameGUI,'activity_log'),(CleanerGUI,'activity_log')):
            with self.subTest(tab=cls.__name__):
                build=inspect.getsource(cls._build)
                self.assertIn('ActivityLogPanel(log_frame, self.'+attribute,build)
                p=panel();p.set_follow(False);ui=SimpleNamespace(**{attribute:p.text})
                with patch(cls.__module__+'.write_log') as disk:
                    (cls._log if cls is OptimizerGUI else cls._append_activity_log)(ui,'hello')
                self.assertEqual(p.text.contents,'hello\n');self.assertEqual(p.text.seen,[])
                disk.assert_called_once()
