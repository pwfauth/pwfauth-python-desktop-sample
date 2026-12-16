"""Run with python app.py. Tk owns the UI, one worker handles SDK operations."""
from __future__ import annotations

import json
import queue
import tkinter as tk
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from tkinter import filedialog, messagebox, simpledialog, ttk

import pwfauth as pwf

import session
from ui import (ALERT, BG, MINT, MUTED, PANEL, TEXT, WHITE, button, card, divider,
                entry, label, row, setup, wordmark)


class Desktop:
    def __init__(self, root):
        self.root = root
        self.secret = session.configured_secret()
        self.client = self.info = None
        self.busy = self.closing = False
        self.closed = False
        self.opens = self.move_key = None
        self.events = queue.SimpleQueue()
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pwfauth")
        self.page = ""
        self.mode = "License key"
        self.root.title("PWF Auth  /  Python desktop")
        self.root.configure(bg=BG)
        setup(root)
        self.root.geometry("984x676")
        self.root.minsize(860, 625)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        top = row(root)
        top.pack(fill="x", padx=28, pady=15)
        wordmark(top)
        label(top, "  /  Python desktop", 11, MUTED).pack(side="left")
        button(top, "Customer portal  ↗", lambda: webbrowser.open(session.PORTAL)).pack(side="right")
        divider(root)
        footer = row(root)
        footer.pack(side="bottom", fill="x", padx=26, pady=10)
        label(footer, f"Sample {session.VERSION}    /    Python SDK {pwf.__version__}", 9, MUTED).pack(side="left")
        self.status = label(footer, "", 9, MUTED)
        self.status.pack(side="right")
        self.body = row(root)
        self.body.pack(fill="both", expand=True)
        self.login_view()
        self.root.after(70, self.poll)
        self.clock_id = self.root.after(1000, self.tick)

    def clear(self):
        for widget in self.body.winfo_children():
            widget.destroy()
        self.root.unbind("<Return>")
        self.actions = []

    def notice(self, text="", error=False):
        self.message.configure(text=text, fg=ALERT if error else MINT)

    def login_view(self, text="", error=False):
        self.clear()
        self.page = "login"
        self.move_key = None
        self.status.configure(text="Signed out", fg=MUTED)
        form = row(self.body)
        form.place(relx=.5, rely=.5, anchor="center", width=438)
        label(form, "Sign in", 24, WHITE, True).pack(anchor="w")
        label(form, "Use a license or an account for this app.", 11, MUTED).pack(anchor="w", pady=(3, 19))
        tabs = row(form, PANEL)
        tabs.pack(fill="x", pady=(0, 15))
        for mode in ("License key", "Account"):
            b = button(tabs, mode, lambda m=mode: self.pick_mode(m),
                       "selected" if mode == self.mode else "quiet", width=14)
            b.pack(side="left", expand=True, fill="x", padx=2, pady=2)
            self.actions.append(b)
        account = self.mode == "Account"
        label(form, "Username" if account else "License key", 10, TEXT, True).pack(anchor="w")
        self.identifier = entry(form, not account)
        self.identifier.pack(fill="x", ipady=9, pady=(6, 12))
        if account:
            label(form, "Password", 10, TEXT, True).pack(anchor="w")
            self.password = entry(form, True)
            self.password.pack(fill="x", ipady=9, pady=(6, 12))
        self.submit = button(form, "Sign in", self.sign_in, "primary")
        self.submit.pack(fill="x", pady=(5, 6))
        self.actions.append(self.submit)
        self.move_button = button(form, "Move this license to this PC", self.move)
        self.actions.append(self.move_button)
        self.message = label(form, "", 10, MUTED, wraplength=430)
        self.message.pack(fill="x", pady=(4, 0))
        if not session.valid_secret(self.secret):
            config = button(form, "Set app secret for this run", self.configure_secret, "quiet")
            config.pack(anchor="w")
            self.actions.append(config)
        self.notice(text, error)
        self.root.bind("<Return>", lambda _: self.sign_in())
        self.identifier.focus_set()

    def pick_mode(self, mode):
        if not self.busy and self.mode != mode:
            self.mode = mode
            self.login_view()

    def configure_secret(self):
        value = simpledialog.askstring("App settings", "App secret (64 hex characters). Kept in memory only.",
                                       parent=self.root, show="•")
        if value is None:
            return False
        if not session.valid_secret(value.strip()):
            self.notice("Enter the 64-character app secret from App settings.", True)
            return False
        self.secret = value.strip()
        self.notice("App secret set for this run.")
        return True

    def sign_in(self, move=False):
        if self.busy or self.closing or self.page != "login":
            return
        identifier = self.identifier.get().strip()
        mode = self.mode
        password = self.password.get() if mode == "Account" else ""
        if not identifier or (mode == "Account" and not password):
            self.notice("Enter your username and password." if mode == "Account" else "Enter your license key.", True)
            return
        if not session.valid_secret(self.secret) and not self.configure_secret():
            return
        if mode == "Account":
            self.password.delete(0, "end")
        self.move_button.pack_forget()
        self.move_key = None
        client = self.client = pwf.PwfClient(self.secret)
        events = self.events
        client.on_session_ended = lambda code, msg: events.put((client, "ended", code))
        client.on_addons_changed = lambda items: events.put((client, "changed", None))
        self.notice("Moving license…" if move else "Signing in…")
        self.run("login", lambda: session.authenticate(client, mode, identifier, password, move))

    def move(self):
        if self.identifier.get().strip() != self.move_key:
            self.move_button.pack_forget()
            self.notice("Sign in again with the new key.", True)
            return
        if messagebox.askyesno("Move license?", "This unlinks every device on the license. The app’s "
                               "cooldown applies. Move it to this PC?", parent=self.root, default="no"):
            self.sign_in(move=True)

    def run(self, event, task):
        if self.busy or self.closing or not self.client:
            return
        self.set_busy(True)
        owner = self.client
        events = self.events

        def work():
            try:
                result = task()
            except Exception as exc:
                code = getattr(exc, "error_code", None)
                events.put((owner, "error", (event, code, session.explain(exc))))
            else:
                events.put((owner, event, result))

        self.worker.submit(work)

    def set_busy(self, busy):
        self.busy = busy
        for widget in self.actions:
            widget.configure(state="disabled" if busy else "normal")
        if self.page == "login":
            self.identifier.configure(state="disabled" if busy else "normal")
            if self.mode == "Account":
                self.password.configure(state="disabled" if busy else "normal")

    def poll(self):
        while not self.events.empty():
            owner, kind, value = self.events.get()
            if kind == "closed":
                self.root.after_cancel(self.clock_id)
                self.worker.shutdown(wait=False)
                self.root.destroy()
                self.closed = True
                return
            if self.closing:
                continue
            if kind == "signed_out":
                if self.client is None:
                    self.set_busy(False)
                    self.notice("Signed out." if value else "Signed out locally. The server session will time out.")
                continue
            if owner is not None and owner is self.client:
                self.receive(kind, value)
        self.root.after(70, self.poll)

    def receive(self, kind, value):
        if kind == "ended":
            self.end(session.refusal(value, "Your session ended. Sign in again."))
            return
        # The heartbeat can revoke a session before Tk reads the queued login
        # result. Discard stale successes and let "ended" show the actual reason.
        if not self.client.is_signed_in and kind != "error":
            return
        if kind == "changed":
            if self.page == "Add-ons":
                self.fill_addons()
            return
        self.set_busy(False)
        if kind == "error":
            task, code, message = value
            if task == "login":
                client, self.client = self.client, None
                if client.is_signed_in:
                    self.worker.submit(session.close_session, client)
                if self.mode == "License key" and code in session.MOVE_CODES:
                    self.move_key = self.identifier.get().strip()
                    self.move_button.pack(fill="x", before=self.message)
            elif pwf.ends_session(code) or code == "CLIENT_TOO_OLD":
                self.end(message)
                return
            if task == "opens":
                self.opens = "Unavailable"
                if self.page == "Overview":
                    self.open_count.configure(text=self.opens)
                return
            if task == "login" and code == "RATE_LIMITED" and self.mode == "License key":
                message = "Too many requests or a device move cooldown. Check the portal and try later."
            self.notice(message, True)
            return
        if kind == "login":
            self.info = value
            self.opens = "Checking…" if self.mode == "License key" else None
            self.dashboard("Overview")
            if self.opens:
                client = self.client
                self.run("opens", lambda: session.count_opens(client))
        elif kind == "opens":
            self.opens = str(value)
            if self.page == "Overview":
                self.open_count.configure(text=self.opens)
        elif kind == "file":
            self.save_file(value)
        elif kind in ("refresh", "redeem"):
            self.fill_addons()
            self.notice("Add-on redeemed." if kind == "redeem" else "Add-ons updated.")

    def end(self, reason):
        client, self.client = self.client, None
        self.info = self.opens = self.move_key = None
        self.busy = False
        self.login_view(reason, True)
        if client:
            self.worker.submit(session.close_session, client)

    def leave(self, close=False):
        if self.closing:
            return
        self.closing = close
        owner, self.client = self.client, None
        self.info = self.opens = self.move_key = None
        self.login_view("Closing…" if close else "Signing out…")
        self.set_busy(True)
        if close:
            self.root.withdraw()
        events = self.events

        def finish():
            ok = False
            try:
                ok = not owner or session.close_session(owner)
            finally:
                events.put((owner, "closed" if close else "signed_out", ok))

        self.worker.submit(finish)

    def close(self):
        self.leave(close=True)


    def dashboard(self, page):
        if self.busy or not self.client or not self.client.is_signed_in:
            return
        self.clear()
        self.page = page
        self.status.configure(text=f"●  Signed in   ·   Heartbeat every {self.client.heartbeat_interval:g}s", fg=MINT)
        side = row(self.body, PANEL, width=212)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        label(side, "WORKSPACE", 9, MUTED, True).pack(anchor="w", padx=23, pady=(32, 13))
        for name in ("Overview", "Add-ons", "Protected files", "Diagnostics"):
            b = button(side, name, lambda p=name: self.dashboard(p),
                       "selected" if name == page else "quiet", anchor="w")
            b.pack(fill="x", padx=10, pady=2)
            self.actions.append(b)
        button(side, "Sign out", self.leave, "quiet", anchor="w").pack(side="bottom", fill="x", padx=10, pady=18)
        body = row(self.body)
        body.pack(fill="both", expand=True, padx=32, pady=(23, 0))
        title = row(body)
        title.pack(fill="x", pady=(0, 15))
        label(title, page, 21, WHITE, True).pack(side="left")
        label(title, self.info.method, 10, MUTED).pack(side="right")
        self.message = label(body, "", 10, wraplength=545)
        self.message.pack(side="bottom", fill="x", pady=6)
        views = {"Overview": self.overview, "Add-ons": self.addons,
                 "Protected files": self.files, "Diagnostics": self.diagnostics}
        views[page](body)

    def overview(self, body):
        info = self.info
        hero = card(body)
        hero.pack(fill="x")
        title = row(hero)
        title.pack(fill="x")
        label(title, "●  " + info.status, 10, MINT, True).pack(side="right")
        label(title, info.app[:36], 16, WHITE, True).pack(side="left")
        parts = [f"Version {info.version[:18]}" if info.version else "", info.plan[:30],
                 f"Sold by {info.seller[:32]}" if info.seller else ""]
        label(hero, "   ·   ".join(filter(None, parts)), 10, MUTED).pack(anchor="w", pady=(3, 13))
        divider(hero)
        stats = row(hero)
        stats.pack(fill="x", pady=(12, 0))
        self.remaining = self.stat(stats, "Time left")
        self.expiry = self.stat(stats, "Expires (local time)")
        if self.opens is not None:
            self.open_count = self.stat(stats, "Key opens")
            self.open_count.configure(text=self.opens)
        self.refresh_expiry()
        support = card(body)
        support.pack(fill="x", pady=(14, 0))
        if info.support:
            button(support, "Copy ID", lambda: self.copy(info.support)).pack(side="right")
        label(support, "Support ID", 10, MUTED).pack(anchor="w")
        label(support, info.support or "Unavailable", 17, WHITE, True).pack(anchor="w")
        label(support, "Share this number with support. Keep your key and password private.",
              10, MUTED, wraplength=420).pack(anchor="w", pady=(4, 0))

    @staticmethod
    def stat(parent, text):
        cell = row(parent)
        cell.pack(side="left", expand=True, fill="x")
        label(cell, text, 10, MUTED).pack(anchor="w")
        value = label(cell, "", 11, TEXT, True)
        value.pack(anchor="w", pady=(3, 0))
        return value

    def refresh_expiry(self):
        left, expiry = session.expiry_text(self.info.expires)
        self.remaining.configure(text=left)
        self.expiry.configure(text=expiry)

    def tick(self):
        if self.page == "Overview":
            self.refresh_expiry()
        self.clock_id = self.root.after(15000, self.tick)

    def addons(self, body):
        header = row(body)
        header.pack(fill="x", pady=(0, 10))
        self.refresh = button(header, "Refresh", self.refresh_addons)
        self.refresh.pack(side="right")
        label(header, "Access updates on each heartbeat.", 10, MUTED).pack(side="left")
        table = row(body)
        table.pack(fill="x")
        self.table = ttk.Treeview(table, columns=("name", "code", "expiry"), show="headings", height=4)
        for key, title, size in (("name", "Name", 185), ("code", "Code", 135), ("expiry", "Expires", 185)):
            self.table.heading(key, text=title, anchor="w")
            self.table.column(key, width=size, anchor="w")
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(fill="x", expand=True)
        self.fill_addons()
        label(body, "Add-on key", 10, TEXT, True).pack(anchor="w", pady=(18, 7))
        form = row(body)
        form.pack(fill="x")
        self.redeem_button = button(form, "Redeem", self.redeem, "primary")
        self.redeem_button.pack(side="right", padx=(10, 0))
        self.addon_key = entry(form, True)
        self.addon_key.pack(fill="x", ipady=8, expand=True)
        self.actions.extend([self.refresh, self.redeem_button])
        self.addon_key.bind("<Return>", lambda _: self.redeem())

    def fill_addons(self):
        self.table.delete(*self.table.get_children())
        items = self.client.addons
        if not items:
            self.table.insert("", "end", values=("No active add-ons", "", ""))
        for addon in items:
            expiry = "Lifetime" if addon.lifetime else addon.expires_at.astimezone().strftime("%d %b %Y")
            self.table.insert("", "end", values=(addon.name, addon.code, expiry))

    def refresh_addons(self):
        self.notice("Checking access…")
        self.run("refresh", self.client.get_addons)

    def redeem(self):
        if self.busy:
            return
        key = self.addon_key.get().strip()
        if not key:
            self.notice("Enter an add-on key.", True)
            return
        self.addon_key.delete(0, "end")
        client = self.client
        self.notice("Redeeming…")
        self.run("redeem", lambda: client.redeem_addon(key))

    def files(self, body):
        box = card(body)
        box.pack(fill="x")
        label(box, "Download a protected file", 14, WHITE, True).pack(anchor="w")
        label(box, "Enter the exact name from App settings → Files. The server checks your "
              "access and the SDK verifies the file before you choose a save location.",
              11, MUTED, wraplength=510).pack(anchor="w", pady=(8, 24))
        label(box, "File name", 10, TEXT, True).pack(anchor="w")
        self.filename = entry(box)
        self.filename.pack(fill="x", ipady=9, pady=(6, 14))
        self.download = button(box, "Download…", self.fetch, "primary")
        self.download.pack(anchor="w")
        self.actions.append(self.download)
        self.filename.bind("<Return>", lambda _: self.fetch())
        self.filename.focus_set()

    def fetch(self):
        if self.busy:
            return
        name = self.filename.get().strip()
        if not name:
            self.notice("Enter a file name.", True)
            return
        client = self.client
        self.notice("Requesting and verifying the file…")
        self.run("file", lambda: client.get_resource(name))

    def save_file(self, data):
        owner = self.client
        path = filedialog.asksaveasfilename(parent=self.root, initialfile="resource.bin",
                                            title="Save verified file", confirmoverwrite=True)
        if self.client is not owner or not owner.is_signed_in:
            return
        if not path:
            self.notice("Download cancelled. Nothing saved.")
            return
        try:
            with open(path, "wb") as stream:
                stream.write(data)
        except OSError:
            self.notice("Could not save the file. Check permissions and free space.", True)
        else:
            self.notice(f"Saved {len(data):,} verified bytes.")

    def diagnostics(self, body):
        box = card(body)
        box.pack(fill="x")
        label(box, "Session summary", 14, WHITE, True).pack(anchor="w")
        label(box, "Only the fields below are copied. The raw reply stays private.",
              10, MUTED, wraplength=490).pack(anchor="w", pady=(6, 14))
        data = self.info.diagnostics(self.client.heartbeat_interval, len(self.client.addons))
        payload = json.dumps(data, indent=2)
        tk.Label(box, text=payload, font="TkFixedFont", fg=TEXT, bg=PANEL, justify="left").pack(anchor="w")
        button(box, "Copy summary", lambda: self.copy(payload)).pack(anchor="w", pady=(14, 0))

    def copy(self, value):
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.notice("Copied to clipboard.")


if __name__ == "__main__":
    window = tk.Tk()
    Desktop(window)
    window.mainloop()
