import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import pwfauth as pwf

import session


def user_reply(**overrides):
    data = {"success": True, "session_id": "private-session",
            "user": {"support_id": "01234567", "status": "active", "expires_at": None,
                     "license_key": "private-key", "hwid": "private-device"},
            "app": {"name": "Pixel Forge", "version": "2.3.0"},
            "private": "private-data"}
    data.update(overrides)
    return pwf.PwfResponse(data=data, is_enveloped=True)


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock(session_id="test", support_id="01234567")
        self.client.login.return_value = self.client.account_login.return_value = user_reply()

    def test_published_sdk(self):
        self.assertEqual(pwf.__version__, "1.9.1")
        self.assertFalse(pwf.PwfClient("0" * 64).is_signed_in)

    def test_secret(self):
        with patch.dict(os.environ, {"PWFAUTH_SECRET": "A1" * 32}):
            self.assertTrue(session.valid_secret(session.configured_secret()))
            self.assertNotIn("PWFAUTH_SECRET", os.environ)
        for value in ("", "g" * 64, "a" * 63, "a" * 65):
            self.assertFalse(session.valid_secret(value))

    def test_key_and_summary(self):
        result = session.authenticate(self.client, "License key", "private-key")
        self.client.login.assert_called_once_with("private-key")
        self.client.start_heartbeat.assert_called_once()
        self.assertEqual(result.support, "01234567")
        self.assertNotIn("private", repr(result))
        self.assertEqual(set(result.diagnostics(30, 2)), {
            "sample", "sdk", "sign_in", "heartbeat_seconds", "add_ons", "status"})

    def test_account_keeps_password_spaces(self):
        session.authenticate(self.client, "Account", "user", " password ")
        self.client.account_login.assert_called_once_with("user", " password ")
        self.client.login.assert_not_called()
        self.client.start_heartbeat.assert_called_once()

    def test_missing_session_rejected(self):
        self.client.session_id = None
        with self.assertRaises(pwf.PwfSecurityError):
            session.authenticate(self.client, "License key", "test")
        self.client.start_heartbeat.assert_not_called()

    def test_unknown_expiry_is_not_lifetime(self):
        for user in ({}, {"expires_at": "bad date"}):
            self.client.login.return_value = user_reply(user=user)
            with self.assertRaises(pwf.PwfSecurityError):
                session.authenticate(self.client, "License key", "test")
        self.client.start_heartbeat.assert_not_called()

    def test_no_unlock_after_refusal(self):
        self.client.login.return_value = user_reply(success=False, error_code="CLIENT_TOO_OLD")
        with self.assertRaises(pwf.PwfRefusedError) as caught:
            session.authenticate(self.client, "License key", "test")
        self.assertIn("latest release", session.explain(caught.exception))
        self.client.start_heartbeat.assert_not_called()

    def test_move_only_after_reset(self):
        self.client.reset_hardware_id.return_value = user_reply(success=False)
        with self.assertRaises(pwf.PwfRefusedError):
            session.authenticate(self.client, "License key", "test", move=True)
        self.client.login.assert_not_called()
        self.client.reset_hardware_id.return_value = user_reply()
        session.authenticate(self.client, "License key", "test", move=True)
        self.client.login.assert_called_once_with("test")

    def test_safe_errors(self):
        for error in (pwf.PwfHttpError("private", snippet="private"), pwf.PwfCryptoError("private"),
                      pwf.PwfSecurityError("private"), pwf.PwfHardwareIdError("private"),
                      pwf.PwfRefusedError(user_reply(success=False, message="private"))):
            self.assertNotIn("private", session.explain(error))

    def test_counter(self):
        self.client.get_variable.return_value = "7"
        self.assertEqual(session.count_opens(self.client), 8)
        self.client.set_variable.assert_called_once_with("sample_opens", "8")
        self.client.get_variable.return_value = "bad"
        self.assertEqual(session.count_opens(self.client), 1)

    def test_expiry(self):
        now = datetime.now(timezone.utc)
        self.assertEqual(session.expiry_text(None)[0], "Lifetime")
        self.assertEqual(session.expiry_text(now, now)[0], "Expired")
        self.assertEqual(session.expiry_text(now + timedelta(minutes=90), now)[0], "1h 30m")
        self.assertEqual(session.expiry_text(now + timedelta(days=2), now)[0], "2 days 0h")
