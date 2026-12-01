"""A draggable file-list/log split with a measured lower-pane minimum."""
import tkinter as tk
from tkinter import ttk, font as tkfont


class LogSplit(tk.PanedWindow):
    def __init__(self, parent):
        super().__init__(parent, orient="vertical", sashwidth=8,
                         sashrelief="raised", showhandle=True, borderwidth=0)
        self.initialized = False
        self.upper = None
        self.lower = None
        self.log = None
        self.bind("<Map>", self._mapped, add="+")
        self.bind("<Configure>", self._resized, add="+")

    def finish(self, upper, lower, log):
        self.upper, self.lower, self.log = upper, lower, log
        self.add(upper, minsize=100, stretch="always")
        self.add(lower, minsize=100, stretch="never")
        self.after_idle(self._initialize)

    def _mapped(self, event=None):
        color = ttk.Style(self).lookup("TLabelframe", "bordercolor")
        if color:
            self.configure(background=color)
        self.after_idle(self._initialize)

    def _resized(self, event=None):
        if not self.initialized:
            self.after_idle(self._initialize)

    def _initialize(self):
        if self.initialized or self.log is None or self.winfo_height() <= 1:
            return
        linespace = tkfont.Font(font=self.log.cget("font")).metrics("linespace")
        requested = self.lower.winfo_reqheight()
        # Seven requested log lines can shrink to four; all other lower-pane
        # controls retain their measured height, including Cleaner progress.
        self.paneconfigure(self.lower, minsize=max(1, requested - 3 * linespace))
        self.sash_place(0, 0, max(100, self.winfo_height() - requested - 8))
        self.initialized = True
