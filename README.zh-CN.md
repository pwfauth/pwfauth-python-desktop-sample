<p align="center"><a href="README.md">English</a> · <a href="README.ar.md">العربية</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.zh-CN.md">简体中文</a></p>

# 在 Python 桌面应用中使用 PWF Auth

运行这个 Tkinter 示例，试试用许可证密钥或客户账号登录。用测试密钥登录后，在开发者控制台暂停许可证。下次心跳检查时，应用会返回登录页并说明原因。

**示例版本 1.2.0** · [Python SDK 1.9.1](https://pypi.org/project/pwfauth/1.9.1/) · [SDK 文档](https://pwfauth.com/docs/sdk-python) · [升级指南](MIGRATION.md)

![许可证剩余时间和支持编号](docs/dashboard.png)

界面为英文。截图来自使用测试数据运行的应用。

## 运行示例

需要 Python 3.9 或更高版本及 Tkinter。运行 `python -m tkinter` 检查安装情况。Debian 和 Ubuntu 用户可能还需要安装 `python3-tk` 和 `python3-venv`。

**Windows** — 解压后双击 `run.bat`，脚本会创建或更新本地虚拟环境。也可以在项目目录中打开 PowerShell，执行以下命令。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

**macOS 和 Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

1. 在[应用列表](https://pwfauth.com/applications)中创建测试应用，从 **App settings** 复制应用密钥。
2. 点击 **Set app secret for this run**，在隐藏输入内容的对话框中粘贴 64 位十六进制应用密钥。开发时也可以在启动前设置环境变量 `PWFAUTH_SECRET`。示例不会把密钥或登录凭据写入配置文件。
3. 选择 **License key** 使用测试许可证密钥，或选择 **Account** 使用该应用已有的客户账号。登录成功后，当前电脑可能会绑定到许可证或账号。请勿输入开发者控制台密码。

![许可证密钥登录](docs/login.png)

<details>
<summary>客户账号登录</summary>

![账号登录](docs/account.png)

</details>

## 功能体验

| 页面 | 操作 |
| --- | --- |
| Overview | 查看本地时区的到期时间和剩余时长。点击 **Copy ID** 复制八位支持编号。联系客服时提供编号即可，请妥善保管密钥。 |
| Customer portal | 在浏览器中打开[客户门户](https://pwfauth.com/customer)，管理设备或查找下载。链接中不含登录凭据。 |
| Add-ons | 使用测试密钥兑换附加功能。在控制台修改权限后，等待下次心跳检查或点击 **Refresh**。 |
| Protected files | 输入 **App settings → Files** 中的完整资源名称。SDK 会先校验 SHA-256，再打开保存对话框。应用不会执行文件。 |
| Diagnostics | 复制版本、登录方式、心跳间隔、附加功能数量和状态。摘要不含密钥、账号信息、设备或会话标识。 |

![附加功能列表](docs/addons.png)

<details>
<summary>受保护文件、诊断和设备迁移</summary>

![下载受保护文件](docs/files.png)
![诊断摘要](docs/diagnostics.png)

如果许可证已绑定其他设备，点击 **Move this license to this PC** 后，应用会在调用 `reset_hardware_id()` 前要求确认。迁移会解除该密钥与**所有设备**的绑定。能否自行迁移以及等待时间取决于开发者设置。需要审批时，请通过客户门户提交申请。

![迁移许可证](docs/move-license.png)

</details>

## 代码和测试

- [session.py](session.py) 负责登录并开始心跳检查。使用密钥登录会递增示例计数器 `sample_opens`。并发登录时计数可能不准确。
- [app.py](app.py) 在后台线程中处理网络请求，通过队列把事件交给 Tk，并忽略旧会话的结果。共用控件在 [ui.py](ui.py) 中。
- [requirements.txt](requirements.txt) 使用 SHA-256 锁定 SDK 安装包。SDK 验证 V2 响应签名并限制响应大小。连续多次收不到有效响应时会结束会话。`CLIENT_TOO_OLD` 表示需要更新应用。
- 请勿将应用密钥提交到 Git 或放进截图。桌面应用的本地配置可以被查看，请在服务端检查付费操作的权限。

激活虚拟环境后运行 `python -m unittest discover -s tests -v`。测试通过 Tk 和模拟 API 响应运行，无需生产账号。无显示器的 Linux 环境可运行 `xvfb-run -a python -m unittest discover -s tests -v`。

[客户门户视频](https://youtu.be/9el-Mx-jdGo) · [更多教程](https://www.youtube.com/@pwfauth) · [MIT 许可证](LICENSE)
