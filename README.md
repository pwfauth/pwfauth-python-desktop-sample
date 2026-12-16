<p align="center"><a href="README.md">English</a> · <a href="README.ar.md">العربية</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.zh-CN.md">简体中文</a></p>

# PWF Auth for Python desktop apps

Try license keys and account sign-in in a working Tkinter app. Sign in with a test license, pause it in your PWF Auth dashboard and watch the app return to the sign-in screen on the next heartbeat.

**Sample 1.2.0** · [Python SDK 1.9.1](https://pypi.org/project/pwfauth/1.9.1/) · [SDK guide](https://pwfauth.com/docs/sdk-python) · [Upgrade guide](MIGRATION.md)

![License overview with time left and a copyable Support ID](docs/dashboard.png)

The screenshots show the running app with example data. The interface is in English.

## Run it

Use Python 3.9 or later with Tkinter. Run `python -m tkinter` to check your installation. On Debian or Ubuntu you may need `python3-tk` and `python3-venv`.

**Windows** — Extract the release and double-click `run.bat`. It creates or updates a local virtual environment. To run the same steps in PowerShell, open the project folder and use

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

**macOS and Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

1. Create a test app in [Applications](https://pwfauth.com/applications). Copy the app secret from **App settings**.
2. Click **Set app secret for this run**. Paste the 64 hexadecimal characters into the masked prompt. Developers can also supply `PWFAUTH_SECRET` through their local environment before launch. The app writes neither value nor credentials to a settings file.
3. Choose **License key** or **Account**. Use a test key or an existing customer account for that app. A successful sign-in can link this computer to the license or account. Keep developer dashboard credentials out of the sample.

![License key sign-in](docs/login.png)

<details>
<summary>Sign in with a customer account</summary>

![Customer account sign-in](docs/account.png)

</details>

## Try these workflows

| In the app | What to check |
| --- | --- |
| Overview | Check the local expiry time or Lifetime. **Copy ID** copies the eight-digit Support ID for support. |
| Customer portal | Open [customer sign-in](https://pwfauth.com/customer) in a browser to manage devices or find downloads. The app passes no credentials in the link. |
| Add-ons | Redeem a test add-on key, then change its access from the dashboard. The list updates on the heartbeat or when you click **Refresh**. |
| Protected files | Enter the exact resource name from **App settings → Files**. The SDK calls `get_resource()` and checks SHA-256 before the save dialog opens. The file is never executed. |
| Diagnostics | Copy a summary of versions, sign-in method, interval, add-on count and status. It leaves out keys, account details, device and session IDs. |

![Active add-ons and redemption](docs/addons.png)

<details>
<summary>Protected files, diagnostics and device transfers</summary>

![Request a protected file by name](docs/files.png)
![Fields included in the diagnostic summary](docs/diagnostics.png)

When a license key is bound elsewhere, **Move this license to this PC** asks for confirmation before `reset_hardware_id()`. A move removes **every device** on that key. The developer’s self-service settings and cooldown apply. If approval is required, request a transfer through the portal.

![Move confirmation entry point](docs/move-license.png)

</details>

## How it works

- [session.py](session.py) calls `login()` or `account_login()`, checks for a usable session and starts the SDK heartbeat. Key sign-ins also increment the example variable `sample_opens`. This counter can miss simultaneous updates.
- [app.py](app.py) keeps network calls off the Tk thread. A queue delivers session and add-on events. Sign-out, window close and revocation discard stale results. [ui.py](ui.py) contains the shared Tk widgets.
- [requirements.txt](requirements.txt) pins the SDK wheel by SHA-256. The SDK verifies signed V2 replies and limits reply sizes. It ends the session after repeated unanswered checks. A `CLIENT_TOO_OLD` refusal means the user needs a newer build.

Keep the app secret out of Git and screenshots. Anyone who controls a desktop app can inspect its local configuration. Enforce access to paid operations on your server.

## Tests

With the virtual environment activated, run `python -m unittest discover -s tests -v`. The tests use Tk and simulated API responses without a production account. For headless Linux, use `xvfb-run -a python -m unittest discover -s tests -v`.

[Customer portal walkthrough](https://youtu.be/9el-Mx-jdGo) · [More tutorials](https://www.youtube.com/@pwfauth) · [MIT license](LICENSE)
