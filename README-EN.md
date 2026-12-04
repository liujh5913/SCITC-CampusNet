<!-- SCITC Campus Network Assistant · liujh5913/SCITC-CampusNet -->

[简体中文](README.md) | [繁體中文](README-TW.md) | **English**

<div align="center">

# SCITC Campus Network Assistant

A tray-resident auto-login tool for the campus portal, reconnecting within seconds.

[![Stars](https://img.shields.io/github/stars/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=eac54f&logo=github)](https://github.com/liujh5913/SCITC-CampusNet)
[![Issues](https://img.shields.io/github/issues/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=1F883D&logo=github)](https://github.com/liujh5913/SCITC-CampusNet/issues)
[![License](https://img.shields.io/github/license/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=blue)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat&labelColor=444444&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?style=flat&labelColor=444444&logo=windows11&logoColor=white)](#-supported-platforms)

[Report an issue](https://github.com/liujh5913/SCITC-CampusNet/issues/new) · [Commits](https://github.com/liujh5913/SCITC-CampusNet/commits)

</div>

> [!IMPORTANT]
> You need a `config.json` before the first run: when running from source, copy `config.example.json` to `config.json`; the exe generates a template next to itself on first launch — fill in your credentials and restart.
> The program reads and writes configuration and logs locally only. Your credentials are never uploaded anywhere.

This project is a modified version of [GaoCi9008/SCITC-CMCC](https://github.com/GaoCi9008/SCITC-CMCC) (MIT License). The original only polled every 60 seconds and logged in whenever a probe failed; this version focuses on detection latency, long-running stability, and readable logs. The packet-capture analysis of the authentication protocol was done by the original author 告辞; the earlier inspiration came from [xiaoxiaoguai-yyds](https://github.com/xiaoxiaoguai-yyds)'s [SCITC-xiaoyuanwifi](https://github.com/xiaoxiaoguai-yyds/SCITC-xiaoyuanwifi) project.

## ✨ Features

| Capability | Description |
|---|---|
| 🖥️ Tray resident | No console window, hard to close by accident; right-click to test, open logs, or quit |
| 🔌 Automatic MAC | Reads the MAC actually used by the current adapter, so randomized MAC addresses work too |
| ⚡ Fast failure detection | Random 5–10 s heartbeat + Windows network events + 60 s periodic check |
| 🧠 State machine | "Online" means on campus **and** internet reachable; leaving campus switches to standby, returning logs in automatically |
| 🔁 Primary/backup account | Switches to the backup account on "too many online devices", once per round |
| 🪵 Readable logs | Tagged lines that explain the reason; archives in `logs/`, pruned by age |
| 🔔 Native notifications | Disconnect, account switch, login success, login failure, and manual test results |
| 🔒 Single instance | Named mutex prevents duplicate launches and login races |

## 🔄 Changes From the Original

The original could authenticate, but detection and runtime behavior were rough. Item by item:

| Area | Original | Now |
|---|---|---|
| Failure detection | Fixed 60 s polling | System events + 5–10 s random heartbeat + 60 s fallback, whichever fires first |
| Online check | Scraped Baidu homepage for keywords (the page contains "登录", causing false positives) | HTTP 204 probe endpoint, status-code based, unambiguous |
| MAC address | Filled in manually; breaks on adapter or randomized MAC changes | Read from the current adapter automatically |
| Accounts | Single account; had to wait when the device limit was hit | Auto-switch to a backup account, at most once per round |
| Runtime | Foreground terminal, closed by accident | Tray resident, windowless, single instance |
| Leaving campus | Process exits | Standby (red), logs in again when back on campus |
| Jitter handling | One failed request triggers re-login | 3 auth-server probes + two consecutive state confirmations |
| Logs | Deleted on startup, one-line verdicts only | Tagged, reason-aware, archived in `logs/`, retention configurable |
| Notifications | None | Disconnect / switch / success / failure / manual test |
| Network environment | Follows the system proxy | Always direct, so proxy settings cannot skew the verdict |
| Configuration | Hard-coded in the source | External `config.json`; the source contains no credentials |

## 💻 Supported Platforms

| System | Support | Notes |
|---|---|---|
| Windows 11 / Windows 10 | ✅ Full | Requires `netsh`, NCSI, and the system tray |
| Windows 8.1 | ⚠️ Limited | No NCSI connectivity hints; relies on interface changes and polling |
| Linux / macOS | ❌ Unsupported | Depends on Windows APIs and `netsh` |

Requirements: Python 3.8+, dependencies listed in [`requirements.txt`](requirements.txt).

## 🚀 Quick Start

### Option 1: Download the exe (recommended, no Python needed)

1. Open [Releases](https://github.com/liujh5913/SCITC-CampusNet/releases/latest) and download `校园网.exe`
2. Put it in a permanent folder (e.g. `D:\CampusNet\`) and double-click it
3. The first run creates `config.json` next to the exe; fill in your credentials and restart it
4. The icon appears in the `^` overflow area of the taskbar

> [!NOTE]
> The exe is built with PyInstaller and is not code-signed, so SmartScreen or some antivirus tools may warn about an unknown publisher. The full source is public; use the source option below if you prefer.

### Option 2: Run from source

```powershell
git clone https://github.com/liujh5913/SCITC-CampusNet.git
cd SCITC-CampusNet

pip install -r requirements.txt

# Create your own config (ignored by .gitignore, never committed)
Copy-Item config.example.json config.json
notepad config.json
```

Fill in `user_id` / `passwd`, then run:

```powershell
pythonw 校园网.py
```

`pythonw` opens no console. The program only shows an icon in the tray overflow area (`^`):

| Icon | Meaning |
|---|---|
| ⚪ Gray | Starting / first check |
| 🟢 Green | On campus and online |
| 🟠 Orange | Disconnected, logging in |
| 🔴 Red | Not on campus, standing by (auto-login when back) |

> [!TIP]
> Drag the tray icon out of the `^` overflow area onto the taskbar to keep it visible.
> To start at login: press `Win + R`, type `shell:startup`, and create a shortcut to `pythonw.exe "D:\path\校园网.py"` in that folder.

## ⚙️ Configuration

Everything lives in `config.json`; restart to apply changes.

| Key | Default | Description |
|---|---|---|
| `user_id` / `passwd` | — | Campus account credentials (required) |
| `backup_user_id` / `backup_passwd` | empty | Backup account; switching is disabled when empty |
| `auth_host` / `auth_path` | `10.2.1.27` / `/api/portal/webauth` | Auth server and endpoint |
| `wlanacname` | `SCITC-BRAS-ME60` | Auth parameter that must match your school |
| `mac` | empty | Empty = read the current adapter; otherwise force this MAC |
| `campus_ssid` | empty | Campus Wi-Fi SSID; empty = no check |
| `timeout` / `probe_timeout` | `8` / `5` | Login timeout / probe timeout (seconds) |
| `retry_times` / `retry_interval` | `3` / `5` | Attempts per login and the delay between them |
| `online_check_interval` | `60` | Periodic check interval (seconds) |
| `fast_probe_min` / `fast_probe_max` | `5` / `10` | Random heartbeat interval (seconds); set `min` to 0 to disable |
| `offline_check_base` / `offline_check_max` | `2` / `8` | Exponential backoff range after a drop (seconds) |
| `internet_check_url` | HarmonyOS 204 endpoint | 204 = online; 302/200 = intercepted by the portal |
| `log_file` / `log_keep_days` | `campus_login.log` / `7` | Current log file / archive retention in days |

> [!CAUTION]
> `config.json` contains plaintext credentials. Never commit, screenshot, or share it. It is already covered by [`.gitignore`](.gitignore).

## 🔍 How It Works

Three independent "alarms" wake the main loop, but none of them makes the decision alone:

```text
① Fast heartbeat   silent 204 probe every 5–10 s
② System events    Windows NCSI / adapter interface changes
③ Periodic check   every 60 s as a fallback
            ↓ any of them fires
        Authoritative check (main loop)
            ↓
   External 204 reachable?
   ├─ Yes → confirm campus network (TCP probe to auth server)
   │        ├─ Yes → online (green)
   │        └─ No (e.g. home Wi-Fi) → standby (red)
   └─ No  → on campus?
            ├─ Yes → dropped, log in again (3 confirmations to absorb jitter)
            └─ No  → stand by after 3 consecutive rounds
```

Deliberate design choices:

- **The heartbeat only nudges.** After a failure the main loop re-checks with a 204 probe plus an auth-server probe, so a single timeout never triggers a login storm.
- **Online → standby needs two confirmations**, so AP roaming or a flaky SSID read is not mistaken for "left, then came back".
- **The MAC is read right before login**, because Windows randomizes it per network and it changes when you switch networks.
- **Account switching only reacts to device-limit errors**, and only once, so two accounts cannot keep kicking each other offline.

## 🪵 Logs

- The current log is always `campus_login.log` in the project root
- On each start, the previous log is archived to `logs/campus_login_<date>_<time>.log`
- Archives older than `log_keep_days` are removed automatically

Lines follow `[time] [tag] message`, and the tag legend is printed at every start. Example:

```text
[2026-12-04 22:04:38] [判定] 收到唤醒信号（系统事件 / 心跳失败 / 手动触发）→ 立即复查
[2026-12-04 22:04:38] [判定] 探测认证服务器 10.2.1.27:80 第 1/3 次 → 不通（[WinError 10051] ...）
[2026-12-04 22:04:40] [判定] 探测认证服务器 10.2.1.27:80 第 3/3 次 → 通（说明人还在校园网内）
[2026-12-04 22:04:41] [登录] 认证服务器返回 success → 登录成功
```

## ❓ FAQ

<details>
<summary>The tray icon is missing</summary>

Windows hides new tray icons in the `^` overflow area by default. Open it, find the assistant, and drag it onto the taskbar to keep it visible.

</details>

<details>
<summary>Two icons after launching twice</summary>

The program uses a single-instance mutex, so the second launch writes one log line and exits. If two instances are already running, quit from the tray menu and start again.

</details>

<details>
<summary>No Windows notifications</summary>

Check Settings → System → Notifications for this program, and make sure Focus Assist / Do Not Disturb is off. The `[通知]` line in the log confirms that a notification was emitted.

</details>

<details>
<summary>Always "宽带账号在线超过最大数" (too many online devices)</summary>

The account is already online elsewhere. If a backup account is configured, the program switches automatically; otherwise unbind unused devices on the campus self-service page.

</details>

<details>
<summary>It always says "offline" even though the network works</summary>

The probe endpoint is probably blocked or down. Point `internet_check_url` at another vendor's equivalent endpoint:

- Xiaomi: `http://connect.rom.miui.com/generate_204`
- Google: `http://gstatic.com/generate_204`
- Cloudflare: `http://cp.cloudflare.com/generate_204`

They all follow the "HTTP 204 means internet reachable" convention, so any of them works.

</details>

<details>
<summary>The school changed the auth server or endpoint</summary>

Capture the traffic again and update `auth_host`, `auth_path`, `wlanacname`, and related keys in `config.json`. Typical parameters:

```text
wlanacname=SCITC-BRAS-ME60
wlanuserip=your local IP
mac=your MAC address
userId=your account
passwd=your password
loginMode=password
recordTerminalMac=Y
browserFingerprint=random 32-char hex string
```

</details>

## 🔒 License

Released under the [MIT License](LICENSE). The original copyright notice is retained.

```text
Copyright (c) 2026 告辞
Copyright (c) 2026 HomoOS (modifications)
```

## 🙏 Acknowledgements

- [xiaoxiaoguai-yyds](https://github.com/xiaoxiaoguai-yyds): the earlier [SCITC-xiaoyuanwifi](https://github.com/xiaoxiaoguai-yyds/SCITC-xiaoyuanwifi) project, which provided the original inspiration
- [GaoCi9008/SCITC-CMCC](https://github.com/GaoCi9008/SCITC-CMCC): the original script; the packet-capture analysis was done by its author 告辞

## ⚠️ Disclaimer

This tool is for learning and personal use only. Follow your school's network policy. Any consequences of using this tool (including but not limited to account restrictions or network interruptions) are your own responsibility. Do not use it for commercial or illegal purposes.

## 🌟 Stats

[![Star History Chart](https://api.star-history.com/svg?repos=liujh5913/SCITC-CampusNet&type=Date)](https://www.star-history.com/#liujh5913/SCITC-CampusNet&Date)
