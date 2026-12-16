"""Drive real Tk widgets and SDK session state without a production account."""
import queue
import tempfile
import threading
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import pwfauth as pwf

import app
from test_session import user_reply


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.errors = queue.Queue()
        self.root.report_callback_exception = lambda typ, err, tb: self.errors.put(err)
        with patch("session.configured_secret", return_value="1" * 64):
            self.ui = app.Desktop(self.root)
        self.client = pwf.PwfClient("1" * 64, hardware_id="local-test")
        for target, options in [
            ("app.pwf.PwfClient", {"return_value": self.client}),
            ("webbrowser.open", {}),
        ]:
            p = patch(target, **options)
            p.start()
            self.addCleanup(p.stop)
        self.envelope = self.mock("post_envelope", return_value=user_reply())
        self.plain = self.mock("post_plain", return_value=user_reply())

    def mock(self, method, **kw):
        p = patch.object(self.client, method, **kw)
        self.addCleanup(p.stop)
        return p.start()

    def wait(self, done):
        deadline = time.monotonic() + 4
        while not done():
            self.root.update()
            if not self.errors.empty():
                raise self.errors.get()
            self.assertLess(time.monotonic(), deadline, "Tk action timed out")
            time.sleep(.01)

    def tearDown(self):
        if not self.ui.closing:
            self.ui.close()
        self.wait(lambda: self.ui.closed)
        self.client.stop_heartbeat()

    def login(self, account=False):
        if account:
            self.ui.pick_mode("Account")
            self.ui.password.insert(0, "abc")
        self.ui.identifier.insert(0, "test")
        self.ui.submit.invoke()
        self.wait(lambda: not self.ui.busy)
        self.assertEqual(self.ui.page, "Overview")

    def test_key_login_and_sign_out(self):
        self.login()
        self.assertEqual(self.ui.opens, "1")
        self.assertIn("Heartbeat", self.ui.status["text"])
        self.assertEqual(self.ui.info.support, "01234567")
        for view in ("Diagnostics", "Protected files", "Add-ons", "Overview"):
            self.ui.dashboard(view)
            self.root.update()
        self.ui.leave()
        self.wait(lambda: not self.ui.busy)
        self.assertFalse(self.client.is_signed_in)
        self.assertIsNone(self.ui.info)
        self.assertEqual(self.ui.page, "login")
        self.assertIn("logout", self.envelope.call_args.args[0])

    def test_account_session_end_from_thread(self):
        self.login(True)
        self.plain.assert_called_once()
        self.assertIsNone(self.ui.opens)
        threading.Thread(target=self.client.on_session_ended, args=("PAUSED", "private")).start()
        self.wait(lambda: self.ui.page == "login")
        self.assertIn("paused", self.ui.message["text"])
        self.assertNotIn("private", self.ui.message["text"])

    def test_reject_unverified_login(self):
        self.envelope.side_effect = pwf.PwfSecurityError("private")
        self.ui.identifier.insert(0, "test")
        self.ui.submit.invoke()
        self.wait(lambda: not self.ui.busy)
        self.assertIsNone(self.ui.info)
        self.assertIn("verify", self.ui.message["text"])

    def test_move_requires_confirmation(self):
        self.envelope.return_value = user_reply(success=False, error_code="DEVICE_LIMIT")
        self.ui.identifier.insert(0, "old")
        self.ui.submit.invoke()
        self.wait(lambda: not self.ui.busy)
        with patch("app.messagebox.askyesno", return_value=False) as ask:
            self.ui.move_button.invoke()
            ask.assert_called_once()
        self.plain.assert_not_called()
        self.ui.identifier.insert("end", "changed")
        self.ui.move_button.invoke()
        self.plain.assert_not_called()

    def test_addon(self):
        self.login()
        self.ui.dashboard("Add-ons")
        addon = {"code": "maps", "name": "Map pack", "lifetime": True}
        self.envelope.return_value = user_reply(addon=addon, addons=[addon])
        self.ui.addon_key.insert(0, "private-key")
        self.ui.redeem_button.invoke()
        self.wait(lambda: not self.ui.busy)
        self.assertEqual(self.ui.addon_key.get(), "")
        self.assertTrue(self.client.has_addon("maps"))
        self.assertIn("Map pack", str(self.ui.table.item(self.ui.table.get_children()[0])))
        self.envelope.return_value = user_reply(addons=[])
        self.ui.refresh.invoke()
        self.wait(lambda: not self.ui.busy)
        self.assertFalse(self.client.addons)

    def test_save_verified_file(self):
        self.login()
        self.ui.dashboard("Protected files")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "file.bin")
            self.mock("get_resource", return_value=b"test data")
            with patch("app.filedialog.asksaveasfilename", return_value=str(path)):
                self.ui.filename.insert(0, "sample")
                self.ui.download.invoke()
                self.wait(lambda: not self.ui.busy)
            self.assertEqual(path.read_bytes(), b"test data")

    def test_invalid_file_not_saved(self):
        self.login()
        self.ui.dashboard("Protected files")
        self.envelope.return_value = user_reply(data="aGk=", sha256="bad")
        with patch("app.filedialog.asksaveasfilename") as save:
            self.ui.filename.insert(0, "sample")
            self.ui.download.invoke()
            self.wait(lambda: not self.ui.busy)
            save.assert_not_called()
        self.assertIn("verify", self.ui.message["text"])

    def test_drop_late_result_after_end(self):
        self.login()
        self.ui.dashboard("Protected files")
        ready = threading.Event()
        self.mock("get_resource", side_effect=lambda name: ready.wait(2) and b"test")
        self.ui.filename.insert(0, "sample")
        with patch("app.filedialog.asksaveasfilename") as save:
            self.ui.download.invoke()
            self.client.on_session_ended("SESSION_REVOKED", "")
            self.wait(lambda: self.ui.page == "login")
            ready.set()
            self.ui.worker.submit(lambda: None).result(timeout=3)
            self.wait(lambda: self.ui.events.empty())
            save.assert_not_called()

    def test_real_heartbeat_ends_session(self):
        self.client.heartbeat_seconds = .05
        self.mock("heartbeat", return_value=user_reply(success=False, error_code="BANNED"))
        self.ui.pick_mode("Account")
        self.ui.identifier.insert(0, "test")
        self.ui.password.insert(0, "password")
        self.ui.submit.invoke()
        self.wait(lambda: "blocked" in self.ui.message["text"])
        self.assertIsNone(self.ui.client)
        self.assertEqual(self.ui.page, "login")

    def test_expired_session_while_choosing_destination(self):
        self.login()
        self.ui.dashboard("Protected files")
        self.mock("get_resource", return_value=b"data")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "file.bin")

            def destination(**kwargs):
                self.client.logout()
                return str(path)

            with patch("app.filedialog.asksaveasfilename", side_effect=destination):
                self.ui.filename.insert(0, "sample")
                self.ui.download.invoke()
                self.wait(lambda: not self.ui.busy)
            self.assertFalse(path.exists())

    def test_close_while_signing_in(self):
        ready = threading.Event()
        self.envelope.side_effect = lambda *args: ready.wait(2) and user_reply()
        self.ui.identifier.insert(0, "test")
        self.ui.submit.invoke()
        self.ui.close()
        ready.set()
        self.wait(lambda: self.ui.closed)
        self.assertFalse(self.client.is_signed_in)

    def test_copy_only_support_number(self):
        self.login()
        with patch.object(self.root, "clipboard_clear"), patch.object(self.root, "clipboard_append") as put:
            self.ui.copy(self.ui.info.support)
            put.assert_called_once_with("01234567")
