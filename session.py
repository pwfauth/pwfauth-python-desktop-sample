"""PWF Auth operations. No Tk calls here, including in the heartbeat callbacks."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone

import pwfauth as pwf

VERSION = "1.2.0"
PORTAL = "https://pwfauth.com/customer"
MESSAGES = {
    "CLIENT_TOO_OLD": "This build is no longer supported. Install the latest release and sign in again.",
    "NETWORK_LOST": "The server stopped confirming your session. Check your connection and sign in again.",
    "CLOCK_SKEW": "Check the date and time on this computer, then sign in again.",
    "INVALID_KEY": "That license key was not accepted. Check the key and try again.",
    "INVALID_CREDENTIALS": "Check your username and password.",
    "SELF_RESET_DISABLED": "Self-service moves are off. Check the customer portal or contact support.",
    "KEY_REDEEMED": "This key was redeemed. Try signing in with your account.",
    "EXPIRED": "Your access has expired. Check your license in the customer portal.",
    "PAUSED": "Your access is paused. Contact support.",
    "BANNED": "Access has been blocked. Contact support.",
    "MAINTENANCE": "The application is under maintenance. Please try again later.",
    "SESSION_EXPIRED": "Your session has expired. Sign in again.",
    "SESSION_REVOKED": "Your session was revoked. Contact support.",
    "HWID_RESET": "Your device link changed. Sign in again.",
    "HWID_MISMATCH": "This license or account is linked to another device.",
    "DEVICE_LIMIT": "All device slots are in use. Review devices in the customer portal.",
    "RATE_LIMITED": "Too many requests. Wait a moment before trying again.",
    "NOT_FOUND": "File unavailable. Check its name and your access to it.",
    "ADDON_KEY_USED": "This add-on key has already been redeemed.",
    "ADDON_KEY_NOT_FOUND": "Check the add-on key and try again.",
    "ADDON_UNAVAILABLE": "This add-on is unavailable.",
}
MOVE_CODES = {"HWID_MISMATCH", "DEVICE_LIMIT"}


def configured_secret():
    # Pop before a child process (e.g. the browser) can inherit the development secret.
    return os.environ.pop("PWFAUTH_SECRET", "").strip()


def valid_secret(value):
    return bool(re.fullmatch(r"[a-fA-F0-9]{64}", value))


def refusal(code, default="The server declined this request."):
    return MESSAGES.get(code, default)


def explain(error):
    # Do not put request data, server snippets or exception text in dialogs.
    if isinstance(error, pwf.PwfSecurityError):
        return "The SDK could not verify the reply or file. The operation was stopped."
    if isinstance(error, pwf.PwfHardwareIdError):
        return "No stable device ID is available on this computer. Contact support."
    if isinstance(error, pwf.PwfCryptoError):
        return "The encrypted reply could not be verified. Check the app secret and system clock."
    if isinstance(error, pwf.PwfHttpError):
        if error.status == 401:
            return "The app secret was refused. Check your configuration."
        if error.status == 429:
            return refusal("RATE_LIMITED")
        return "Could not reach PWF Auth. Check your connection and try again."
    if isinstance(error, pwf.PwfRefusedError):
        return refusal(error.error_code)
    return "Could not complete the request. Check the app configuration and try again."


def expiry_text(expires, now=None):
    if expires is None:
        return "Lifetime", "Never expires"
    now = now or datetime.now(timezone.utc)
    minutes = int((expires - now).total_seconds() // 60)
    if expires <= now:
        remaining = "Expired"
    elif minutes < 60:
        remaining = f"{minutes} min" if minutes else "Under 1 min"
    elif minutes < 1440:
        remaining = f"{minutes // 60}h {minutes % 60}m"
    else:
        days = minutes // 1440
        remaining = f"{days} day{'s' if days != 1 else ''} {minutes % 1440 // 60}h"
    return remaining, expires.astimezone().strftime("%d %b %Y, %H:%M")


@dataclass(frozen=True)
class Summary:
    """Only fields needed by the view survive the login worker."""
    app: str
    version: str
    method: str
    expires: datetime | None
    status: str
    support: str
    seller: str
    plan: str

    def diagnostics(self, interval, count):
        # Explicit allowlist, including when a future SDK adds more login fields.
        return {"sample": VERSION, "sdk": pwf.__version__, "sign_in": self.method,
                "heartbeat_seconds": interval, "add_ons": count, "status": self.status}


def summary(client, response, method):
    user = response.data.get("user")
    lic = response.license
    if not isinstance(client.session_id, str) or not client.session_id.strip() or not isinstance(user, dict) or not lic:
        raise pwf.PwfSecurityError("Incomplete session")
    if "expires_at" not in user or (user["expires_at"] is not None and lic.expires_at is None):
        raise pwf.PwfSecurityError("Missing or invalid expiry")
    app = response.data.get("app") or {}
    seller = response.data.get("seller") or {}
    sid = client.support_id or ""
    status = "Active" if lic.status == "active" else "Signed in"
    return Summary(str(app.get("name") or "Application"), str(app.get("version") or ""),
                   method, lic.expires_at, status, sid if re.fullmatch(r"[0-9]{8}", sid) else "",
                   str(seller.get("name") or ""), str(lic.key_type or "Standard"))


def authenticate(client, method, identifier, password="", move=False):
    if method == "Account":
        reply = client.account_login(identifier, password)
    elif method == "License key":
        if move:
            moved = client.reset_hardware_id(identifier, "Moved with the Python desktop sample")
            if not moved.success:
                raise pwf.PwfRefusedError(moved)
        reply = client.login(identifier)
    else:
        raise ValueError("Unknown login method")
    if not reply.success:
        raise pwf.PwfRefusedError(reply)
    result = summary(client, reply, method)
    client.start_heartbeat()
    return result


def count_opens(client):
    """Illustrative per-key variable, not an atomic usage meter."""
    value = client.get_variable("sample_opens") or "0"
    opens = int(value) + 1 if re.fullmatch("[0-9]{1,12}", value) else 1
    client.set_variable("sample_opens", str(opens))
    return opens


def close_session(client):
    client.stop_heartbeat()
    if not client.is_signed_in:
        return True
    result = client.logout()
    return bool(result and result.success)
