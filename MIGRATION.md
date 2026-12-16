# Move to the Python desktop sample 1.2.0

This release changes the Tkinter example. It uses the official [pwfauth 1.9.1 wheel](https://pypi.org/project/pwfauth/1.9.1/). The sample and library have separate version numbers.

## Upgrade a checkout

1. Keep a copy of your own edits. Update the checkout or extract the release into a new folder. Keep `app.py`, `session.py`, `ui.py` and `requirements.txt` together.
2. Run `run.bat` on Windows. For an existing virtual environment elsewhere, activate it, run `python -m pip install -r requirements.txt` and then `python -m pip check`.
3. Remove any hardcoded `APP_SECRET` from your fork. If a real secret entered source control, rotate it in App settings and update your own deployments. Use the masked prompt with a test application, or set `PWFAUTH_SECRET` in your development process. The sample reads that value at startup. There is no server URL override.
4. Sign in with a test key and an account. Check that the Support ID matches the panel, then pause a test license and wait for the next heartbeat. Confirm the dashboard closes. Resume the test license afterwards.
5. Check migrations on existing devices before rolling out. SDK 1.8 changed how Windows reads the machine ID. The SDK can send the previous ID during sign-in. Investigate binding errors before resetting a customer’s devices.

## What changed for integrations

- **Session verification.** The SDK checks signed V2 replies and rejects unexpected signatures, oversized replies and invalid file hashes. An unanswered heartbeat cannot count as success. Keep the heartbeat running for the full signed-in session. An SDK can only enforce checks in a client that actually runs them.
- **Device transfers.** A self-service move can disconnect all devices. The sample requires confirmation. When self-service is disabled, use the customer portal or contact the developer.
- **Diagnostics.** Replace any dependency on the raw JSON view with fields from the SDK in your own code. The sample copies a small allowlist. It omits credentials, session IDs, device IDs, user variable values and contact details. The Support ID has a separate copy button.
- **Variables.** Key sign-ins still update `sample_opens`. This read/modify/write example is not an atomic counter. The UI no longer lists arbitrary variable values.
- **Files.** A customer may choose where to save verified data. The example never launches downloaded files. Keep authorization checks on the server.

For an existing product, merge the relevant parts instead of replacing its source tree. Read the [SDK changelog](https://github.com/pwfauth/pwfauth-python/blob/main/CHANGELOG.md) and [application settings](https://pwfauth.com/docs/applications) before requiring an update.
