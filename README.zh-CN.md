<p align="center"><a href="README.md">English</a> · <b>简体中文</b> · <a href="README.tr.md">Türkçe</a> · <a href="README.ar.md">العربية</a></p>
<p align="center">视频教程：<a href="https://www.youtube.com/@pwfauth">youtube.com/@pwfauth</a></p>

# PWF Auth Python 桌面示例

本版本使用 `pwfauth` **1.5.0**。requirements 文件会从 PyPI 安装 wheel 包，并通过版本号和 SHA-256 锁定。1.3.0 之前的版本无法与当前服务器通信（服务器改用新密钥为回复签名），请更新旧的副本

这是一个英文界面的 Tkinter 桌面客户端，基于官方的 [`pwfauth` Python 包](https://pypi.org/project/pwfauth/)（1.5.0 版）。该应用可以：

- 使用许可证密钥登录；
- 通过后台心跳保持会话；
- 在服务器结束会话时退出登录；
- 在信息面板中显示完整的登录响应；
- 在服务器上为该密钥保存一个值（用户变量）

![登录后的信息面板](docs/dashboard.png)

## 功能演示

- **使用许可证密钥登录。** `login()` 会把密钥绑定到这台电脑。随后信息面板会显示：
  - 密钥的状态、类型、到期时间和剩余时间；
  - 密钥的销售者；
  - 回复中的全部字段
- **远程停用（kill switch）。** 登录后会运行 `start_heartbeat()`。当你在后台封禁、暂停或重置该密钥，或者密钥到期时，包会调用 `on_session_ended`，应用随即返回登录页面并显示原因
  - 该回调运行在心跳线程上。由于 Tkinter 只能在它自己的线程中使用，应用会通过队列把回调交给 Tkinter 线程处理
  - 修改电脑时钟也无法绕过。包会自动校正错误的时钟，如果服务器持续拒绝该时钟，会话就会结束
- **将许可证转移到新电脑。** 当密钥已绑定到另一台电脑时，登录页面会提供 **Move this license to this PC** 选项。它会调用 `reset_hardware_id()`，然后重新登录。两次转移之间需等待开发者设置的冷却时间（默认 12 小时）

  ![Move this license to this PC](docs/move-license.png)

- **用户变量。** 登录后，应用读取 `sample_opens`，加一后通过 `get_variable()` / `set_variable()` 保存，在标题下方显示 “Opened N times with this key”，并在详情表中列出该密钥的全部变量（`get_variables()`）。在后台打开该密钥（**Licences → 该密钥 → Variables**）：可以看到这个计数，你在那里修改的值就是应用下次读取的值。变量会随密钥一起转移到新电脑
- **清晰的错误提示。** 出现以下情况时，应用会显示通俗易懂的提示：
  - 没有网络连接；
  - 服务器拒绝了应用密钥（app secret），返回 HTTP 401；
  - 回复声称成功却未加密，说明它并非来自许可证服务器（而是来自代理、hosts 文件中的条目或伪造的服务器）；
  - `app.py` 中的应用密钥仍是占位符
- **干净地退出登录。** 点击 **Sign Out** 或关闭窗口，都会立即在服务器上结束会话

## 环境要求

- Windows 10 或更高版本
- Python 3.9 或更高版本，需包含 Tkinter（python.org 安装程序已自带）

## 配置

在 `app.py` 顶部附近填入 64 个字符的应用密钥：

```python
APP_SECRET = "YOUR_64_CHARACTER_APP_SECRET"
```

请在分发前完成配置，切勿提交真实的密钥。服务端地址固定为 `https://pwfauth.com`，通过环境变量进行的覆盖会被忽略

## 运行

双击 `run.bat`。首次运行会创建 `.venv` 并安装该包。也可以运行：

```powershell
.\.venv\Scripts\python.exe app.py
```

要从旧版示例升级？`run.bat` 会把已有的 `.venv` 更新到 `requirements.txt` 指定的版本，因此 `pwfauth` 1.5.0 会替换旧版本。不使用 `run.bat` 时：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

网络操作在 Tkinter 线程之外执行，因此在等待服务器响应时窗口不会卡住
