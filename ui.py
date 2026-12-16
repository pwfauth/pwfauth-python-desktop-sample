"""Small Tk widgets using the PWF Auth palette. No extra GUI dependencies."""
import tkinter as tk
from tkinter import font, ttk

BG, PANEL, FIELD, LINE = "#0a0a0a", "#121212", "#191919", "#303030"
WHITE, TEXT, MUTED, MINT, ALERT = "#ffffff", "#ededed", "#adadad", "#3ccf91", "#ff9595"


def setup(root):
    global FAMILY
    FAMILY = "Segoe UI" if "Segoe UI" in font.families(root) else font.nametofont("TkDefaultFont").actual("family")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Vertical.TScrollbar", background=LINE, troughcolor=PANEL, arrowcolor=TEXT,
                    bordercolor=PANEL, lightcolor=LINE, darkcolor=LINE)
    style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                    bordercolor=LINE, lightcolor=LINE, darkcolor=LINE, rowheight=36, borderwidth=0, font=(FAMILY, 10))
    style.configure("Treeview.Heading", foreground=MUTED, background=FIELD,
                    font=(FAMILY, 10, "bold"), padding=6, relief="flat")
    style.map("Treeview", background=[("selected", LINE)], foreground=[("selected", WHITE)])
    style.map("Treeview.Heading", background=[("active", LINE)])


def row(parent, bg=None, **kw):
    return tk.Frame(parent, bg=bg or parent["bg"], **kw)


def label(parent, text, size=11, color=TEXT, bold=False, **kw):
    return tk.Label(parent, text=text, font=(FAMILY, size, "bold" if bold else "normal"),
                    fg=color, bg=parent["bg"], anchor="w", justify="left", bd=0, **kw)


def button(parent, text, action, kind="plain", **kw):
    bg, fg, hover = {
        "primary": (WHITE, BG, "#dedede"),
        "selected": ("#252525", WHITE, "#2c2c2c"),
        "quiet": (parent["bg"], MUTED, FIELD),
        "plain": (FIELD, TEXT, LINE),
    }[kind]
    b = tk.Button(parent, text=text, command=action, cursor="hand2", relief="flat",
                  font=(FAMILY, 10, "bold"), borderwidth=0, padx=14, pady=9,
                  bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                  disabledforeground="#848484", highlightbackground=bg,
                  highlightthickness=1, highlightcolor=MINT, **kw)
    b.bind("<Enter>", lambda _: b.configure(bg=hover))
    b.bind("<Leave>", lambda _: b.configure(bg=bg))
    return b


def entry(parent, secret=False):
    return tk.Entry(parent, bg=FIELD, fg=WHITE, insertbackground=TEXT, relief="flat",
                    highlightcolor=MINT, highlightbackground=LINE, highlightthickness=1,
                    font=(FAMILY, 12), selectbackground="#215b43", exportselection=False,
                    show="•" if secret else "")


def divider(parent):
    row(parent, LINE, height=1).pack(fill="x")


def card(parent):
    return row(parent, PANEL, highlightbackground=LINE, highlightthickness=1, padx=22, pady=15)


def wordmark(parent):
    mark = tk.Canvas(parent, width=32, height=32, bg=parent["bg"], highlightthickness=0)
    mark.create_oval(1, 1, 31, 31, fill=WHITE, outline="")
    mark.create_oval(11, 7, 21, 17, fill=BG, outline="")
    mark.create_polygon(14, 14, 18, 14, 20, 25, 12, 25, fill=BG)
    mark.pack(side="left", padx=(0, 8))
    label(parent, "PWF Auth", 16, WHITE, True).pack(side="left")
