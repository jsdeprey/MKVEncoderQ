"""Shared copyable live-log controls; all methods run on Tk's thread."""
import tkinter as tk
from tkinter import ttk


class ActivityLogPanel:
    def __init__(self, frame, text, title):
        self.text = text
        self.title = title
        self.following = True
        self.follow_var = tk.BooleanVar(master=frame, value=True)
        self.status_var = tk.StringVar(master=frame, value="Following")
        self.window = None
        self.expanded_text = None
        self.controls = ttk.Frame(frame)
        self.controls.pack(fill="x", before=text, pady=(0, 4))
        self.expand_button = ttk.Button(self.controls, text="Expand", command=self.toggle_expanded)
        self.expand_button.pack(side="right")
        self._follow_controls(self.controls)
        self._wire_scrolling(text)
        text._activity_log_panel = self

    def _follow_controls(self, parent):
        ttk.Checkbutton(parent, text="Follow log", variable=self.follow_var,
                        command=lambda: self.set_follow(self.follow_var.get())).pack(side="left")
        ttk.Label(parent, textvariable=self.status_var).pack(side="left", padx=8)

    def _wire_scrolling(self, text):
        def scroll(*args):
            # Scrollbar movement is a deliberate request to review the log.
            self.set_follow(False)
            text.yview(*args)
        bar = ttk.Scrollbar(text.master, orient="vertical", command=scroll)
        bar.pack(side="right", fill="y", before=text)
        text.configure(yscrollcommand=bar.set)
        for sequence in ("<Button-4>", "<KeyPress-Up>", "<KeyPress-Prior>", "<KeyPress-Home>"):
            text.bind(sequence, lambda event: self.set_follow(False), add="+")
        text.bind("<MouseWheel>", self._mousewheel, add="+")
        text.bind("<B1-Motion>", lambda event: self.set_follow(False), add="+")

    def _mousewheel(self, event):
        if event.delta > 0:
            self.set_follow(False)

    def set_follow(self, enabled):
        self.following = bool(enabled)
        self.follow_var.set(self.following)
        self.status_var.set("Following" if self.following else "Paused")
        if self.following:
            self.text.see("end")
            if self.expanded_text is not None:
                self.expanded_text.see("end")

    @staticmethod
    def _insert(text, message, following):
        text.configure(state="normal")
        try:
            text.insert("end", message)
            if following:
                text.see("end")
        finally:
            text.configure(state="disabled")

    def append(self, message):
        self._insert(self.text, message, self.following)
        if self.expanded_text is not None:
            self._sync_colors()
            self._insert(self.expanded_text, message, self.following)

    def _sync_colors(self):
        if self.expanded_text is not None:
            self.expanded_text.configure(**{
                option: self.text.cget(option) for option in
                ("background", "foreground", "insertbackground", "selectbackground",
                 "selectforeground", "font")})

    def toggle_expanded(self):
        if self.window is not None:
            self.collapse()
            return
        window = tk.Toplevel(self.text.winfo_toplevel())
        self.window = window
        window.title(f"{self.title} — Activity Log")
        window.geometry("1000x600")
        window.minsize(500, 250)
        window.protocol("WM_DELETE_WINDOW", self.collapse)
        toolbar = ttk.Frame(window, padding=8)
        toolbar.pack(fill="x")
        self._follow_controls(toolbar)
        ttk.Button(toolbar, text="Collapse", command=self.collapse).pack(side="right")
        body = ttk.Frame(window, padding=(8, 0, 8, 8))
        body.pack(fill="both", expand=True)
        expanded = tk.Text(body, wrap="word", state="disabled")
        expanded.pack(fill="both", expand=True)
        self.expanded_text = expanded
        self._sync_colors()
        self._wire_scrolling(expanded)
        self._insert(expanded, self.text.get("1.0", "end-1c"), self.following)
        if not self.following:
            expanded.yview(self.text.index("@0,0"))
        self.expand_button.configure(text="Collapse")
        window.bind("<Escape>", lambda event: self.collapse())
        window.bind("<FocusIn>", lambda event: self._sync_colors(), add="+")

    def collapse(self):
        window = self.window
        self.window = None
        self.expanded_text = None
        if window is not None:
            window.destroy()
        self.expand_button.configure(text="Expand")


def append_log(text, message):
    panel = getattr(text, "_activity_log_panel", None)
    if panel is not None:
        panel.append(message)
    else:
        ActivityLogPanel._insert(text, message, True)
