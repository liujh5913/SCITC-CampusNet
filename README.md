<!-- SCITC Campus Network Assistant · liujh5913/SCITC-CampusNet -->

**简体中文** | [繁體中文](README-TW.md) | [English](README-EN.md)

<div align="center">

# SCITC 校园网助手

一个常驻系统托盘、掉线秒级重连的校园网自动认证工具。

[![Stars](https://img.shields.io/github/stars/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=eac54f&logo=github)](https://github.com/liujh5913/SCITC-CampusNet)
[![Issues](https://img.shields.io/github/issues/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=1F883D&logo=github)](https://github.com/liujh5913/SCITC-CampusNet/issues)
[![License](https://img.shields.io/github/license/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=blue)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat&labelColor=444444&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?style=flat&labelColor=444444&logo=windows11&logoColor=white)](#-支持平台)

[提交问题](https://github.com/liujh5913/SCITC-CampusNet/issues/new) · [查看更新](https://github.com/liujh5913/SCITC-CampusNet/commits)

</div>

> [!IMPORTANT]
> 首次运行前需要先准备好 `config.json`：源码运行请把 `config.example.json` 复制为 `config.json`；exe 首次启动会在同目录自动生成模板，填好账号密码后重启即可。
> 程序只在本机读写配置与日志，不会向任何服务器上传你的凭据。

本项目基于 [GaoCi9008/SCITC-CMCC](https://github.com/GaoCi9008/SCITC-CMCC)（MIT License）修改，在原版「60 秒轮询 + 掉线就登」的基础上，补齐了检测及时性、常驻运行和日志可读性。认证协议的抓包分析由原仓库作者 告辞 完成；更早的灵感来自 [xiaoxiaoguai-yyds](https://github.com/xiaoxiaoguai-yyds) 学长的 [SCITC-xiaoyuanwifi](https://github.com/xiaoxiaoguai-yyds/SCITC-xiaoyuanwifi) 项目。

## ✨ 功能特性

| 能力 | 说明 |
|---|---|
| 🖥️ 托盘常驻 | 无控制台窗口，关不掉；右键可手动检测、打开日志、退出 |
| 🔌 自动读 MAC | 直接读取当前网卡实际 MAC，开启「随机硬件地址」也能正确识别 |
| ⚡ 秒级发现掉线 | 5~10 秒随机心跳 + Windows 网络事件 + 60 秒常规巡检，三重唤醒 |
| 🧠 状态机判定 | 「在线」= 在校园网且外网通，离开校园网自动转红色待机，回校自动登录 |
| 🔁 主备账号切换 | 主账号提示「在线超过最大数」时自动切备用账号，只切一次 |
| 🪵 日志可读 | 每条日志带标签，写明原因；历史日志归档到 `logs/`，按天保留 |
| 🔔 原生通知 | 掉线、切换账号、登录成功、登录失败、手动检测结果均有 Windows 通知 |
| 🔒 单实例保护 | 命名互斥量防止重复启动，避免两个实例互相抢登录 |

## 🔄 相对原版的改动

原版能跑通认证，但把「检测」和「运行」做得很粗。下面是逐项对照：

| 方面 | 原版 | 现在 |
|---|---|---|
| 掉线检测 | 固定 60 秒轮询 | 系统事件 + 5~10 秒随机心跳 + 60 秒巡检，谁先发现用谁 |
| 在线判定 | 抓百度首页查关键词（页面含「登录」会误判） | 访问 204 探测地址，用状态码二分，零歧义 |
| MAC 地址 | 手动填写，换网卡/随机 MAC 就要改配置 | 自动读取当前网卡，随机 MAC 也能对上 Portal |
| 账号 | 单账号，超限后只能干等 | 主账号超限自动切备用账号，每轮只切一次 |
| 运行形态 | 前台终端，误关就停 | 托盘常驻、无窗口、单实例锁 |
| 离开校园网 | 直接退出进程 | 转红色待机，回到校园网自动登录 |
| 抗抖动 | 一次失败就重登 | 认证服务器 3 次探测 + 状态二次确认 |
| 日志 | 启动时删除，只有一行结论 | 分标签、写原因、归档到 `logs/`、保留可配天数 |
| 通知 | 无 | 掉线 / 切换账号 / 登录成功 / 登录失败 / 手动检测均有通知 |
| 网络环境 | 跟随系统代理 | 强制直连，避免代理导致探测结果失真 |
| 配置 | 写死在源码里 | 外置 `config.json`，源码不含任何凭据 |

## 💻 支持平台

| 系统 | 支持情况 | 说明 |
|---|---|---|
| Windows 11 / Windows 10 | ✅ 完整支持 | 依赖 `netsh`、NCSI 与系统托盘 |
| Windows 8.1 | ⚠️ 有限支持 | 无 NCSI 连接性提示，仅靠接口变化与定时巡检 |
| Linux / macOS | ❌ 不支持 | 代码依赖 Windows API 与 `netsh` |

环境要求：Python 3.8 及以上，依赖见 [`requirements.txt`](requirements.txt)。

## 🚀 快速开始

### 方式一：下载 exe（推荐，无需安装 Python）

1. 打开 [Releases](https://github.com/liujh5913/SCITC-CampusNet/releases/latest)，下载 `校园网.exe`
2. 放到一个固定目录（例如 `D:\CampusNet\`），双击运行
3. 首次运行会在同目录生成 `config.json`，填好账号密码后重新启动
4. 图标会出现在任务栏右下角的 `^` 溢出区

> [!NOTE]
> exe 由 PyInstaller 打包，未做代码签名，SmartScreen 或部分杀毒软件可能提示「未知发布者」。源码完全公开，介意的话可以改用下面的源码运行方式。

### 方式二：源码运行

```powershell
git clone https://github.com/liujh5913/SCITC-CampusNet.git
cd SCITC-CampusNet

pip install -r requirements.txt

# 生成你自己的配置（该文件已被 .gitignore 忽略，不会被提交）
Copy-Item config.example.json config.json
notepad config.json
```

填好 `user_id` / `passwd` 后运行：

```powershell
pythonw 校园网.py
```

`pythonw` 不弹控制台窗口，程序只在右下角托盘的溢出区（`^`）里显示一个图标：

| 图标 | 含义 |
|---|---|
| ⚪ 灰色 | 正在启动 / 首次检测中 |
| 🟢 绿色 | 在校园网且在线 |
| 🟠 橙色 | 检测到掉线，正在登录 |
| 🔴 红色 | 不在校园网，待机中（回到校园网会自动登录） |

> [!TIP]
> 把托盘图标从 `^` 溢出区拖到任务栏，以后就能一直看到它。
> 想开机自启：`Win + R` 输入 `shell:startup`，在打开的文件夹里新建指向 `pythonw.exe "D:\路径\校园网.py"` 的快捷方式即可。

## ⚙️ 配置说明

所有配置都在 `config.json`，修改后重启生效。

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `user_id` / `passwd` | — | 校园网账号密码（必填） |
| `backup_user_id` / `backup_passwd` | 空 | 备用账号，留空则不启用切换 |
| `auth_host` / `auth_path` | `10.2.1.27` / `/api/portal/webauth` | 认证服务器与接口 |
| `wlanacname` | `SCITC-BRAS-ME60` | 认证参数，需与学校一致 |
| `mac` | 空 | 留空自动读取当前网卡 MAC；填了则强制使用 |
| `campus_ssid` | 空 | 校园网 WiFi 名称，留空不校验 |
| `timeout` / `probe_timeout` | `8` / `5` | 登录超时 / 外网探测超时（秒） |
| `retry_times` / `retry_interval` | `3` / `5` | 单次登录的重试次数与间隔 |
| `online_check_interval` | `60` | 常规巡检间隔（秒） |
| `fast_probe_min` / `fast_probe_max` | `5` / `10` | 快速哨兵的随机间隔（秒），`min` 设 0 可关闭 |
| `offline_check_base` / `offline_check_max` | `2` / `8` | 掉线后的指数退避区间（秒） |
| `internet_check_url` | 鸿蒙 204 地址 | 返回 204 视为在线，302/200 视为被认证页拦截 |
| `log_file` / `log_keep_days` | `campus_login.log` / `7` | 当前日志文件名 / 历史日志保留天数 |

> [!CAUTION]
> `config.json` 里是明文账号密码，请勿提交到 git、截图或分享。仓库已通过 [`.gitignore`](.gitignore) 屏蔽该文件。

## 🔍 工作原理

三个独立的「闹钟」负责叫醒主循环，但都不直接做决定：

```text
① 快速哨兵   每 5~10 秒静默探测 204
② 系统事件   Windows NCSI / 网卡接口变化
③ 常规巡检   每 60 秒兜底
            ↓ 任一触发
        权威判定（主循环）
            ↓
   外网 204 通过？
   ├─ 是 → 再确认是否在校园网（TCP 探测认证服务器）
   │       ├─ 在 → 在线（绿）
   │       └─ 不在（如连了家里的 WiFi）→ 待机（红）
   └─ 否 → 在校园网？
           ├─ 在 → 掉线，重新登录（连续 3 次确认，抗抖动）
           └─ 不在 → 连续 3 轮确认后转待机
```

几个刻意的设计：

- **哨兵只负责「推一把」**，失败后由主循环用 204 复检 + 认证服务器探测双重确认，不会因为一次超时就猛刷登录。
- **在线到待机要连续两次确认**，避免切 AP、SSID 读取抖动被误判成「离开 → 恢复」。
- **登录前才读取 MAC**，因为 Windows 的随机硬件地址是按 WiFi 记忆的，换网络后会变。
- **主备切换只对「设备超限」类错误触发**，且只切一次，防止两个账号互相挤下线。

## 🪵 日志

- 最新日志固定写在项目根目录的 `campus_login.log`
- 每次启动会把上一份日志归档到 `logs/campus_login_日期_时间.log`
- 超过 `log_keep_days` 天的归档自动清理

日志格式为 `[时间] [标签] 说明`，标签含义会在每次启动时打印一遍，例如：

```text
[2026-12-04 22:04:38] [判定] 收到唤醒信号（系统事件 / 心跳失败 / 手动触发）→ 立即复查
[2026-12-04 22:04:38] [判定] 探测认证服务器 10.2.1.27:80 第 1/3 次 → 不通（[WinError 10051] ...）
[2026-12-04 22:04:40] [判定] 探测认证服务器 10.2.1.27:80 第 3/3 次 → 通（说明人还在校园网内）
[2026-12-04 22:04:41] [登录] 认证服务器返回 success → 登录成功
```

## ❓ 常见问题

<details>
<summary>托盘里找不到图标</summary>

Windows 默认把新程序的图标折叠进任务栏的 `^` 溢出区。点开它找到「校园网助手」，拖到任务栏即可常驻。

</details>

<details>
<summary>运行了两次，出现两个图标</summary>

程序带单实例锁，正常情况下第二个实例会写一行日志后自动退出。如果已经存在两个，请从托盘菜单退出后重新启动。

</details>

<details>
<summary>收不到 Windows 通知</summary>

检查「设置 → 系统 → 通知」是否关闭了本程序，以及是否开启了专注助手 / 勿扰模式。日志里的 `[通知]` 行可以确认通知确实已发出。

</details>

<details>
<summary>一直提示「宽带账号在线超过最大数」</summary>

说明账号已在其他设备登录。若配置了备用账号，程序会自动切换；否则请到校园网自助服务页面解绑不用的设备。

</details>

<details>
<summary>一直显示「掉线」，但网络其实是通的</summary>

多半是探测地址被拦截或失效。`internet_check_url` 可以换成其它厂商的同类端点，例如：

- 小米：`http://connect.rom.miui.com/generate_204`
- Google：`http://gstatic.com/generate_204`
- Cloudflare：`http://cp.cloudflare.com/generate_204`

它们都遵循「返回 204 = 外网可达」的约定，换一个仍可正常工作。

</details>

<details>
<summary>学校换了认证服务器或接口</summary>

重新抓包，更新 `config.json` 中的 `auth_host`、`auth_path`、`wlanacname` 等参数。认证参数通常为：

```text
wlanacname=SCITC-BRAS-ME60
wlanuserip=你的本机IP
mac=你的MAC地址
userId=你的账号
passwd=你的密码
loginMode=password
recordTerminalMac=Y
browserFingerprint=随机32位十六进制字符串
```

</details>

## 🔒 许可证

本项目基于 [MIT License](LICENSE) 开源，原作者版权声明保留在 `LICENSE` 中。

```text
Copyright (c) 2026 告辞
Copyright (c) 2026 HomoOS (modifications)
```

## 🙏 致谢

- [xiaoxiaoguai-yyds](https://github.com/xiaoxiaoguai-yyds)：更早的 [SCITC-xiaoyuanwifi](https://github.com/xiaoxiaoguai-yyds/SCITC-xiaoyuanwifi) 项目，为本项目提供了最初的灵感
- [GaoCi9008/SCITC-CMCC](https://github.com/GaoCi9008/SCITC-CMCC)：原版脚本，认证协议的抓包分析由作者 告辞 完成

## ⚠️ 免责声明

本工具仅供学习与交流使用，请遵守学校的网络管理规定。使用本工具造成的任何后果（包括但不限于账号被限制、网络中断等）由使用者自行承担。请勿用于商业用途或非法目的。

## 🌟 统计数据

[![Star History Chart](https://api.star-history.com/svg?repos=liujh5913/SCITC-CampusNet&type=Date)](https://www.star-history.com/#liujh5913/SCITC-CampusNet&Date)
