import os
import sys
import json
import re
import socket
import subprocess
import hashlib
import uuid
import ctypes
import threading
from datetime import datetime
import time
import random

import requests


# ==================== 配置 ====================
# 账号等敏感信息外置在同目录的 config.json（不存在时首次运行会自动生成）。
# 想改账号/间隔，直接编辑 config.json 并重启即可，不需要改动本文件。
if getattr(sys, "frozen", False):
    # PyInstaller 打包后 __file__ 指向临时解压目录，配置和日志必须放在 exe 同级目录
    SCRIPT_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.json")
# 注意：config.json 里是明文账号密码，请不要提交到 git，也不要随意分享。


def _say(msg):
    """无控制台（pythonw）模式下 print 会失败，这里做一层保护"""
    try:
        print(msg)
    except Exception:
        pass


DEFAULT_CONFIG = {
    # 认证服务器
    "auth_host": "10.2.1.27",
    "auth_path": "/api/portal/webauth",

    # 校园网账号密码（请填在 config.json 里，不要写进本文件）
    "user_id": "",
    "passwd": "",

    # 备用账号密码（主账号提示"在线超过最大数"时自动切换，留空则不启用）
    "backup_user_id": "",
    "backup_passwd": "",

    # 认证参数
    "wlanacname": "SCITC-BRAS-ME60",

    # 本机 MAC 地址（留空则自动读取当前 WLAN 连接的实际 MAC，
    # 开启随机硬件地址时即为 Portal 看到的随机 MAC）
    "mac": "",

    # 校园网 WiFi 名称（可选，留空则不校验）
    "campus_ssid": "",

    # 登录请求超时（秒）
    "timeout": 8,

    # 外网探测超时（秒）：比登录超时短，保证掉线能被快速发现
    "probe_timeout": 5,

    # 失败重试
    "retry_times": 3,
    "retry_interval": 5,

    # 在线时的常规巡检间隔（秒）：兜底 + 日志心跳
    "online_check_interval": 60,

    # 快速哨兵探测间隔（秒）：在线时在 [min, max] 之间随机取值做一次轻量
    # 204 探测，像 QQ 心跳一样在数秒内察觉掉线，同时避免固定节奏
    # 把 min 设为 0 可关闭哨兵，只依赖系统事件 + 60 秒轮询
    "fast_probe_min": 5,
    "fast_probe_max": 10,

    # 掉线后的快速复查间隔：指数退避 base*2^n，封顶 max（秒）
    "offline_check_base": 2,
    "offline_check_max": 8,

    # 外网探测地址（鸿蒙 captive portal 探测地址，返回 204 即在线）
    "internet_check_url": "http://connectivitycheck.platform.hicloud.com/generate_204",

    # 日志文件与归档保留天数
    "log_file": "campus_login.log",
    "log_keep_days": 7,
}


def load_config():
    """读取 config.json 并覆盖默认值；文件不存在时自动生成一份模板"""
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            if isinstance(user_cfg, dict):
                for k, v in user_cfg.items():
                    if k in DEFAULT_CONFIG:
                        cfg[k] = v
            else:
                _say("[配置] config.json 格式不对（顶层应为对象），已忽略")
        except Exception as e:
            _say(f"[配置] 读取 config.json 失败，将使用默认值：{e}")
    else:
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)
            _say(f"[配置] 已生成配置模板：{CONFIG_PATH}")
        except Exception as e:
            _say(f"[配置] 生成 config.json 失败：{e}")
    return cfg


CONFIG = load_config()
LOG_PATH = os.path.join(SCRIPT_DIR, CONFIG["log_file"])
# 历史日志统一放在 logs/ 子目录，项目根目录只留当前正在写的日志
ARCHIVE_DIR = os.path.join(SCRIPT_DIR, "logs")

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

# 探测与登录都必须直连：显式关闭系统代理（trust_env=False），
# 否则这台机器挂过代理时，204 探测会走代理，结果不再反映真实网络
HTTP = requests.Session()
HTTP.trust_env = False
# =============================================================


# 日志标签：每条日志都带一个标签，启动时会打印一遍图例，方便对照阅读
LOG_TAGS = {
    "启动": "程序启动、配置加载与运行节奏",
    "配置": "配置文件读取与校验",
    "系统": "Windows 网络事件监听状态",
    "哨兵": "5~10 秒一次的快速心跳（成功不写日志，失败才留痕）",
    "探测": "访问外网探测地址的结果（204=在线，302/200=被认证页拦截）",
    "判定": "根据探测结果得出的结论（在线 / 掉线 / 不在校园网）",
    "登录": "向认证服务器提交登录的请求与结果",
    "通知": "弹出的 Windows 通知内容",
    "状态": "托盘菜单或图标状态变化",
    "待机": "不在校园网时的待命状态",
    "异常": "需要关注的问题（多数情况下程序会自动恢复）",
    "退出": "程序结束",
}


def log(msg, tag="运行"):
    """写入日志并打印，格式统一为 [时间] [标签] 说明"""
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] [{tag}] {msg}"
    try:
        print(line)
    except Exception:
        pass  # pythonw（无控制台）模式下 print 会抛异常
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception as e:
        _say(f"写入日志失败: {e}")


def rotate_log():
    """把上一次的日志归档到 logs/，并清理超过保留天数的旧归档。
    根目录只保留当前正在写的日志，历史文件全部收进 logs/ 子目录。"""
    base, ext = os.path.splitext(LOG_PATH)
    ext = ext or ".log"
    prefix = os.path.basename(base) + "_"

    try:
        os.makedirs(ARCHIVE_DIR, exist_ok=True)
    except Exception as e:
        _say(f"[启动] 创建日志目录失败：{e}")
        return

    # 把旧版本散落在根目录的归档一并搬进 logs/
    for name in os.listdir(SCRIPT_DIR):
        if name.startswith(prefix) and name.endswith(ext):
            try:
                os.replace(
                    os.path.join(SCRIPT_DIR, name),
                    os.path.join(ARCHIVE_DIR, name),
                )
            except Exception:
                pass

    if os.path.exists(LOG_PATH):
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        archive = os.path.join(ARCHIVE_DIR, f"{prefix}{stamp}{ext}")
        n = 1
        while os.path.exists(archive):
            archive = os.path.join(ARCHIVE_DIR, f"{prefix}{stamp}_{n}{ext}")
            n += 1
        try:
            os.replace(LOG_PATH, archive)
        except Exception as e:
            _say(f"[启动] 日志归档失败：{e}")
            return

    keep_days = CONFIG.get("log_keep_days", 7)
    cutoff = time.time() - keep_days * 86400
    for name in os.listdir(ARCHIVE_DIR):
        if name.startswith(prefix) and name.endswith(ext):
            p = os.path.join(ARCHIVE_DIR, name)
            try:
                if os.path.getmtime(p) < cutoff:
                    os.remove(p)
            except Exception:
                pass


def normalize_mac(mac):
    """
    将 MAC 地址标准化为小写冒号分隔格式。
    支持输入：aa:bb:cc:dd:ee:ff、AA-BB-CC-DD-EE-FF、aabbccddeeff 等。
    返回标准化后的字符串，若格式无效则返回 None。
    """
    cleaned = re.sub(r'[^0-9a-fA-F]', '', mac)
    if len(cleaned) != 12:
        return None
    return ':'.join(cleaned[i:i+2] for i in range(0, 12, 2)).lower()


def get_local_ip():
    """获取通往认证服务器的本机 IP。
    用认证服务器而不是 8.8.8.8 做选路目标：双网卡（网线/热点）时，
    这样拿到的才是校园网网卡 IP，也就是 Portal 真正需要的那个。"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            # UDP connect 不发包，只让内核按到认证服务器的路由选一张网卡
            s.connect((CONFIG["auth_host"], 80))
            ip = s.getsockname()[0]
        finally:
            s.close()
        log(f"本机出口 IP = {ip}（登录请求必须带上它，Portal 靠它定位你的位置）", "登录")
        return ip
    except Exception as e:
        log(f"获取本机 IP 失败：{e}（通常说明没连上任何网络）", "异常")
        return None


def _decode_console(raw):
    """按本机 OEM 代码页解码命令行输出（中文系统为 GBK，英文系统为其它 OEM 页）"""
    try:
        cp = ctypes.windll.kernel32.GetOEMCP()
        return raw.decode(f"cp{cp}", errors="ignore")
    except Exception:
        return raw.decode("gbk", errors="ignore")


def get_wifi_ssid():
    """获取当前 WiFi 名称（按系统 OEM 代码页解码，中文 SSID 不会乱码）"""
    try:
        raw = subprocess.check_output(
            ["netsh", "wlan", "show", "interfaces"],
            creationflags=CREATE_NO_WINDOW,
        )
        text = _decode_console(raw)
        for line in text.splitlines():
            if "SSID" in line and "BSSID" not in line:
                # 与 get_current_mac 保持一致：半角/全角冒号都兼容
                parts = re.split(r"[:：]", line, maxsplit=1)
                return parts[1].strip() if len(parts) > 1 else None
    except Exception:
        pass
    return None


def get_current_mac():
    """读取当前已连接 WLAN 的实际 MAC（随机硬件地址模式下即为随机 MAC）"""
    try:
        raw = subprocess.check_output(
            ["netsh", "wlan", "show", "interfaces"],
            creationflags=CREATE_NO_WINDOW,
        )
        text = _decode_console(raw)
        # 优先按字段名（中英文系统）取物理地址；取不到再退回"第一个 MAC"兜底
        addr = re.search(
            r'(?:物理地址|Physical Address)\s*[:：]\s*'
            r'((?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2})',
            text,
        )
        if addr:
            raw_mac = addr.group(1)
        else:
            generic = re.search(r'(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}', text)
            raw_mac = generic.group(0) if generic else None
        if raw_mac:
            mac = normalize_mac(raw_mac)
            log(f"当前网卡 MAC = {mac}（Portal 用它识别设备；开了随机 MAC 时这就是随机值）", "登录")
            return mac
    except Exception as e:
        log(f"读取网卡 MAC 失败：{e}（将退回使用 config.json 里的 mac）", "异常")
    return None


def is_campus_network():
    """判断是否在校园网：多次探测认证服务器，避免瞬时抖动误判"""
    reachable = False
    last_err = None
    for attempt in range(1, 4):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(2)
            s.connect((CONFIG["auth_host"], 80))
            s.close()
            reachable = True
            log(f"探测认证服务器 {CONFIG['auth_host']}:80 第 {attempt}/3 次 → 通（说明人还在校园网内）", "判定")
            break
        except Exception as e:
            last_err = e
            log(f"探测认证服务器 {CONFIG['auth_host']}:80 第 {attempt}/3 次 → 不通（{e}）", "判定")
            if attempt < 3:
                time.sleep(1)

    if not reachable:
        log("认证服务器 3 次都不通 → 判定当前不在校园网（已离开，或没连校园 WiFi）", "判定")
        return False

    if CONFIG["campus_ssid"]:
        ssid = get_wifi_ssid()
        log(f"WiFi 名称校验：当前 {ssid!r}，要求 {CONFIG['campus_ssid']!r}", "判定")
        if ssid != CONFIG["campus_ssid"]:
            return False

    return True


def is_internet_ok(quiet=False):
    """用鸿蒙 204 探测地址检测外网：204=在线，302/200=被 Portal 劫持"""
    try:
        r = HTTP.get(
            CONFIG["internet_check_url"],
            timeout=CONFIG.get("probe_timeout", 5),
            allow_redirects=False,
        )
        ok = r.status_code == 204
        if not quiet:
            if ok:
                log("外网探测：HTTP 204 → 在线（流量直达外网，认证有效）", "探测")
            elif r.status_code in (301, 302, 303, 307, 308):
                log(f"外网探测：HTTP {r.status_code} → 掉线（流量被重定向到认证页，需要重新登录）", "探测")
            else:
                log(f"外网探测：HTTP {r.status_code} → 未认证（认证页返回了网页而不是 204）", "探测")
        return ok
    except Exception as e:
        if not quiet:
            log(f"外网探测：请求失败 → 离线（{e}）", "探测")
        return False


def make_browser_fingerprint():
    return hashlib.md5(str(uuid.uuid4()).encode()).hexdigest()


def validate_config():
    errors = []
    placeholders = {"", "账号", "密码", "你的账号", "你的密码"}
    if str(CONFIG.get("user_id", "")).strip() in placeholders:
        errors.append("请填写校园网账号（user_id）")
    if str(CONFIG.get("passwd", "")).strip() in placeholders:
        errors.append("请填写校园网密码（passwd）")

    mac_input = str(CONFIG.get("mac", "")).strip()
    if mac_input:
        normalized = normalize_mac(mac_input)
        if not normalized:
            errors.append("MAC 地址格式错误，应为 12 位十六进制字符，可带 : 或 - 分隔")
        else:
            CONFIG["mac"] = normalized  # 自动标准化

    if errors:
        for e in errors:
            log(f"配置有问题：{e} → 请编辑 config.json 后重新启动", "配置")
        return False
    return True


def do_login(local_ip, mac, user_id, passwd):
    """执行一次登录，返回 (是否成功, 失败原因)"""
    url = f"http://{CONFIG['auth_host']}{CONFIG['auth_path']}"

    data = {
        "wlanacname": CONFIG["wlanacname"],
        "wlanuserip": local_ip,
        "mac": mac,
        "userId": user_id,
        "passwd": passwd,
        "loginMode": "password",
        "recordTerminalMac": "Y",
        "browserFingerprint": make_browser_fingerprint(),
    }

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (PC; OpenHmony 7.0) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/144.0.0.0 Safari/537.36 ArkWeb/7.0.0.107 HuaweiBrowser/6.11.2.300"
        ),
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": f"http://{CONFIG['auth_host']}",
        "Referer": (
            f"http://{CONFIG['auth_host']}/portal/webauth"
            f"?wlanuserip={local_ip}"
            f"&wlanacname={CONFIG['wlanacname']}"
            f"&nasip=10.2.1.13"
            f"&mac={mac}"
            f"&userlocation=ethtrunk/30:1003.1035"
        ),
    }

    log(f"提交登录：账号 {user_id} / IP {local_ip} / MAC {mac}", "登录")
    try:
        response = HTTP.post(
            url,
            data=data,
            headers=headers,
            timeout=CONFIG["timeout"],
        )
        response.raise_for_status()
        log(f"认证服务器回包 HTTP {response.status_code}（200 只代表请求被受理，成功与否看返回内容）", "登录")
    except requests.RequestException as e:
        log(f"登录请求发送失败：{e}（认证服务器不可达）", "异常")
        return False, str(e)

    try:
        result = response.json()
    except Exception:
        log(f"返回内容不是 JSON（可能被劫持或接口已变更）：{response.text[:200]}", "异常")
        return False, "返回不是 JSON"

    if not isinstance(result, dict):
        log(f"返回的 JSON 结构异常（期望对象）：{result}", "异常")
        return False, "返回结构异常"

    if result.get("success") is True and result.get("code") == 200:
        redirect_url = (result.get("result") or {}).get("redirect")
        if redirect_url:
            full_url = f"http://{CONFIG['auth_host']}{redirect_url}"
            log(f"模拟浏览器落地跳转（仅为兼容认证页统计）：{full_url}", "登录")
            try:
                HTTP.get(full_url, timeout=5)
            except Exception as e:
                log(f"落地跳转失败，但不影响登录结果：{e}", "登录")
        log("认证服务器返回 success → 登录成功", "登录")
        return True, ""
    else:
        msg = result.get("message") or "未知错误"
        log(f"认证服务器拒绝登录：{msg}｜原始返回：{result}", "登录")
        return False, msg


def try_login():
    """尝试登录一次（带重试）"""
    local_ip = get_local_ip()
    if not local_ip:
        log("拿不到本机 IP，本次登录放弃", "异常")
        return False

    # 每次登录前都重新读取，随机硬件地址可能在重连后变化
    mac = get_current_mac() or CONFIG["mac"]
    if not mac:
        log("确定不了 MAC 地址 → 请在 config.json 的 mac 里手动填写", "配置")
        return False

    account = {"user_id": CONFIG["user_id"], "passwd": CONFIG["passwd"]}
    switched = False
    for i in range(1, CONFIG["retry_times"] + 1):
        log(f"第 {i}/{CONFIG['retry_times']} 次登录尝试，使用账号 {account['user_id']}", "登录")
        ok, msg = do_login(local_ip, mac, account["user_id"], account["passwd"])
        if ok:
            role = "备用账号" if account["user_id"] == CONFIG.get("backup_user_id") else "主账号"
            notify(f"{role} {account['user_id']} 登录成功，网络已恢复", "校园网助手 · 已恢复")
            return True
        if (
            not switched
            # 服务器文案可能变化，这里用关键词列表兜底（强耦合点，接口改版需同步）
            and any(k in msg for k in ("超过最大", "已达上限", "超出上限"))
            and CONFIG.get("backup_user_id")
            and account["user_id"] != CONFIG["backup_user_id"]
        ):
            switched = True
            log(f"主账号提示设备超限 → 自动切换备用账号 {CONFIG['backup_user_id']}（只切一次）", "登录")
            notify(
                f"主账号设备超限，已切换备用账号 {CONFIG['backup_user_id']}",
                "校园网助手 · 切换账号",
            )
            account = {
                "user_id": CONFIG["backup_user_id"],
                "passwd": CONFIG["backup_passwd"],
            }
        if i < CONFIG["retry_times"]:
            time.sleep(CONFIG["retry_interval"])

    log(f"{CONFIG['retry_times']} 次尝试全部失败（IP {local_ip}｜MAC {mac}），稍后会自动重试", "登录")
    notify(
        f"连续 {CONFIG['retry_times']} 次登录失败，将自动继续重试",
        "校园网助手 · 登录失败",
        cooldown=300,
    )
    return False


# 系统网络事件监听（Windows）：网络状态变化时立即唤醒检测循环
net_event = threading.Event()
_NET_KEEPALIVE = []


def _make_listener():
    """注册系统级网络变化回调，返回监听方式描述（失败返回 None）"""
    if os.name != "nt":
        return None

    try:
        iphlpapi = ctypes.WinDLL("Iphlpapi.dll")
    except OSError as e:
        log(f"加载 Iphlpapi 失败：{e}", "异常")
        return None

    last_notify = [0.0]

    def wake():
        now = time.time()
        if now - last_notify[0] >= 3:
            last_notify[0] = now
            net_event.set()

    try:
        hint_cb = ctypes.WINFUNCTYPE(
            None, ctypes.c_void_p, ctypes.c_int, ctypes.c_int
        )(lambda ctx, level, cost: wake())
        handle = ctypes.c_void_p()
        # initialNotification=False：不在注册时立刻回调，避免启动时多一次无意义唤醒
        ret = iphlpapi.NotifyNetworkConnectivityHintChange(
            hint_cb, None, False, ctypes.byref(handle)
        )
        if ret == 0:
            _NET_KEEPALIVE.append((hint_cb, handle))
            return "NCSI 连接性提示（Windows 网络感知，含 Portal 踢下线）"
        log(f"连接性提示监听注册返回 {ret} → 降级为接口级监听", "系统")
    except Exception as e:
        log(f"连接性提示监听不可用：{e} → 降级为接口级监听", "系统")

    try:
        iface_cb = ctypes.WINFUNCTYPE(
            None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int
        )(lambda ctx, row, change_type: wake())
        handle = ctypes.c_void_p()
        ret = iphlpapi.NotifyIpInterfaceChange(
            0, iface_cb, None, False, ctypes.byref(handle)
        )
        if ret == 0:
            _NET_KEEPALIVE.append((iface_cb, handle))
            return "IP 接口变化事件（WiFi 连接/断开/漫游/唤醒）"
        log(f"接口级监听注册返回 {ret}", "系统")
    except Exception as e:
        log(f"接口级监听不可用：{e}", "系统")

    return None


# ==================== 托盘（前端） ====================
# 托盘组件为可选依赖：未安装时自动回退控制台模式
# 安装: pip install pystray pillow

STATE = {"key": "startup", "detail": ""}
_tray_icon = None
icon_ready = threading.Event()
stop_event = threading.Event()
manual_event = threading.Event()

STATUS_TEXT = {
    "startup": "启动中",
    "online": "在线",
    "authing": "掉线·登录中",
    "no_campus": "不在校园网",
    "config_error": "配置错误",
}

ICON_COLORS = {
    "startup": (158, 158, 158, 255),      # 灰
    "online": (76, 175, 80, 255),         # 绿
    "authing": (255, 152, 0, 255),        # 橙
    "no_campus": (244, 67, 54, 255),      # 红
    "config_error": (183, 28, 28, 255),   # 深红
}

_ICON_CACHE = {}


def get_icon_image(key):
    """生成/缓存各状态对应的托盘图标（状态色圆形指示灯）"""
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([4, 4, 60, 60], fill=ICON_COLORS[key])
    d.ellipse([26, 26, 38, 38], fill=(255, 255, 255, 235))
    _ICON_CACHE[key] = img
    return img


def update_status(key, detail):
    """更新托盘状态：图标颜色 + 悬停提示 + 菜单文字"""
    STATE["key"] = key
    STATE["detail"] = detail
    icon = _tray_icon
    if icon and icon_ready.is_set():
        try:
            icon.icon = get_icon_image(key)
            icon.title = f"校园网助手 - {STATUS_TEXT[key]}（{detail}）"
            icon.update_menu()
        except Exception:
            pass


_LAST_NOTIFY = {}


def notify(msg, title="校园网助手", cooldown=0):
    """Windows 通知。cooldown>0 时同一标题在冷却期内只弹一次，避免刷屏"""
    if cooldown:
        now = time.time()
        if now - _LAST_NOTIFY.get(title, 0) < cooldown:
            return
        _LAST_NOTIFY[title] = now
    log(f"弹出通知：{msg}", "通知")
    icon = _tray_icon
    if icon and icon_ready.is_set():
        try:
            icon.notify(msg, title)
        except Exception as e:
            log(f"通知发送失败：{e}", "异常")


def on_manual(icon=None, item=None):
    log("托盘菜单：手动触发检测与登录", "状态")
    manual_event.set()
    net_event.set()


def on_open_log(icon=None, item=None):
    try:
        os.startfile(LOG_PATH)
    except Exception as e:
        log(f"打开日志失败：{e}", "异常")


def on_exit(icon, item):
    log("托盘菜单：退出程序", "状态")
    stop_event.set()
    net_event.set()
    icon.stop()


def build_menu():
    from pystray import Menu, MenuItem as TrayItem
    return Menu(
        TrayItem(
            lambda item: f"状态: {STATUS_TEXT[STATE['key']]}（{STATE['detail']}）",
            None,
            enabled=False,
        ),
        Menu.SEPARATOR,
        TrayItem("立即检测并登录", on_manual),
        TrayItem("打开日志", on_open_log),
        Menu.SEPARATOR,
        TrayItem("退出", on_exit),
    )


def run_tray():
    """托盘模式入口：监控循环跑后台线程，主线程跑托盘消息循环"""
    global _tray_icon
    from pystray import Icon

    icon = Icon(
        "campus_net",
        get_icon_image("startup"),
        "校园网助手",
        menu=build_menu(),
    )
    _tray_icon = icon

    threading.Thread(
        target=monitor_loop, args=(False,), daemon=True, name="monitor"
    ).start()

    # 关键：传入自定义 setup 后 pystray 不再自动显示图标，
    # 必须在此显式设置 visible=True（否则图标永远不出现且无任何报错）
    def _setup(ic):
        ic.visible = True
        icon_ready.set()
        # 监控线程可能抢在图标就绪前就完成了首次探测，那次 update_status 会被
        # icon_ready 拦掉。这里补一次同步，避免图标一直停在灰色"启动中"
        update_status(STATE["key"], STATE["detail"] or "正在检测网络…")

    try:
        icon.run(setup=_setup)
    except Exception as e:
        log(f"托盘循环异常退出：{e}", "异常")


# ==================== 监控循环（后端） ====================

# 主循环当前是否处于在线状态（供快速哨兵判断是否需要心跳）
LOOP_STATE = {"online": True}


def sentinel_loop():
    """快速哨兵：在线时按 [min,max] 秒的随机间隔做一次静默 204 探测。
    这是 QQ 式心跳——一旦失败立即唤醒主循环做权威判定与登录。
    在线时的成功探测不写日志，只在失败时留痕，避免刷屏。"""
    lo = CONFIG.get("fast_probe_min", 0)
    hi = max(CONFIG.get("fast_probe_max", 0), lo)
    if lo <= 0:
        return
    while not stop_event.is_set():
        if not LOOP_STATE["online"]:
            stop_event.wait(1)
            continue
        if is_internet_ok(quiet=True):
            stop_event.wait(random.uniform(lo, hi))
        else:
            log("心跳探测失败 → 立即叫醒主循环做权威复查（可能真掉线，也可能只是一次超时）", "哨兵")
            net_event.set()
            stop_event.wait(random.uniform(lo, hi))


def monitor_loop(exit_when_left=True):
    """核心监控循环。控制台模式离开校园网即退出；托盘模式转待机常驻"""
    # 上一次的日志改名归档并清理过期归档（不再直接删除，便于回溯历史）
    rotate_log()

    mode = "控制台" if exit_when_left else "托盘"
    log("=" * 60, "启动")
    log(f"校园网助手启动（{mode}模式）", "启动")
    log(f"配置文件：{CONFIG_PATH}", "启动")
    log(f"历史日志：{ARCHIVE_DIR}（保留 {CONFIG.get('log_keep_days', 7)} 天）", "启动")
    log(
        f"主账号 {CONFIG['user_id'] or '未填写'}｜备用账号 {CONFIG.get('backup_user_id') or '未设置'}",
        "启动",
    )
    log(f"本机 MAC：{CONFIG.get('mac') or '自动读取当前网卡'}", "启动")
    log(
        f"运行节奏：快速哨兵 {CONFIG['fast_probe_min']}~{CONFIG['fast_probe_max']} 秒随机"
        f"｜常规巡检 {CONFIG['online_check_interval']} 秒"
        f"｜掉线退避 {CONFIG['offline_check_base']}~{CONFIG['offline_check_max']} 秒",
        "启动",
    )
    log(f"外网探测地址：{CONFIG['internet_check_url']}", "启动")
    log("日志格式：[时间] [标签] 说明。标签含义：", "启动")
    for t, desc in LOG_TAGS.items():
        log(f"    {t} = {desc}", "启动")
    log("=" * 60, "启动")

    if not validate_config():
        update_status("config_error", "配置错误，请查看日志")
        return

    listener = _make_listener()
    if listener:
        log(f"已订阅系统网络事件：{listener}（网络一变就立刻叫醒检测）", "系统")
    else:
        log("系统网络事件不可用 → 只能靠快速哨兵和定时巡检发现掉线", "系统")

    start_in_campus = is_campus_network()
    if not start_in_campus:
        if exit_when_left:
            log("启动时不在校园网 → 控制台模式直接退出", "退出")
            return
        log("启动时不在校园网 → 进入待机，连回校园网后会自动登录", "待机")
        update_status("no_campus", "等待连接校园网")

    if CONFIG.get("fast_probe_min", 0) > 0:
        threading.Thread(target=sentinel_loop, daemon=True, name="sentinel").start()
        log(
            f"快速哨兵已启动：每 {CONFIG['fast_probe_min']}~{CONFIG['fast_probe_max']} 秒随机"
            f"做一次静默探测（成功不写日志，失败才留痕）",
            "哨兵",
        )

    interval = CONFIG["online_check_interval"]
    # 只有启动时确认在校园网，才认为"此前在线"；否则待机首轮会被误判成掉线
    was_online = start_in_campus
    # 只有启动时确认在校园网，才允许哨兵立刻开始心跳；
    # 待机状态必须保持 False，否则哨兵会每几秒空探一次并反复叫醒主循环
    LOOP_STATE["online"] = start_in_campus
    campus_fail_streak = 0
    # 启动时已知不在校园网，则起步就按"已连续确认 1 次"计，首轮即可转待机
    not_campus_streak = 0 if start_in_campus else 1
    # 已在待机时不再重复打印"转入待机"，避免每隔 3 分钟刷一次相同结论
    standby = not start_in_campus
    manual_pending = False  # 手动检测的"复检后再回执"标志
    first_round = True  # 首轮不发送"状态跃变"类通知，避免启动瞬间误报
    while not stop_event.is_set():
        try:
            manual = manual_event.is_set()
            if manual:
                manual_event.clear()
                log("托盘菜单触发了手动检测", "状态")
            # 手动检测若落在"复检"分支，把最终回执顺延到下一轮给出
            manual_from_event = manual
            if manual_pending:
                manual = True
                manual_pending = False

            # 无论是否手动触发，都必须先探测再判断，绝不能凭"手动"就认定掉线
            if is_internet_ok():
                if is_campus_network():
                    # 真正的"在线" = 仍在校园网内 且 外网已通
                    interval = CONFIG["online_check_interval"]
                    not_campus_streak = 0
                    standby = False
                    if not was_online and not first_round:
                        log("复查确认：网络已自行恢复在线，无需登录", "判定")
                        notify("网络已自行恢复在线", "校园网助手 · 已恢复", cooldown=60)
                    was_online = True
                    LOOP_STATE["online"] = True
                    campus_fail_streak = 0
                    if manual:
                        log("手动检测结果：在校园网且已在线，无需登录", "状态")
                        notify("检测结果：在校园网，网络正常", "校园网助手 · 检测结果")
                    update_status("online", f"检测正常 {datetime.now():%H:%M:%S}")
                else:
                    # 外网能通、认证服务器却不可达 → 可能已离开校园网。
                    # 连续两次确认才转待机，避免切 AP/SSID 读取抖动被误判成"离开→恢复"
                    not_campus_streak += 1
                    if not_campus_streak < 2:
                        interval = CONFIG["offline_check_base"]
                        log(f"外网通但认证服务器暂不可达（第 {not_campus_streak}/2 次）→ 维持在线，稍后复检", "判定")
                        if manual:
                            notify("检测结果：认证服务器暂不可达，正在复检", "校园网助手 · 检测结果")
                        if manual_from_event:
                            manual_pending = True
                    else:
                        not_campus_streak = 0
                        if exit_when_left:
                            log("外网可用但不在校园网 → 控制台模式退出", "退出")
                            return
                        if not standby:
                            log("外网可用但已不在校园网 → 转入待机", "待机")
                            update_status("no_campus", "不在校园网，待机中")
                            standby = True
                        if manual:
                            log("手动检测结果：不在校园网，无需登录", "状态")
                            notify("检测结果：外网可用，但不在校园网", "校园网助手 · 检测结果")
                        was_online = False
                        LOOP_STATE["online"] = False
                        campus_fail_streak = 0
                        # 复检时 interval 可能被压到 2 秒，这里必须恢复常规节奏
                        interval = CONFIG["online_check_interval"]
            else:
                not_campus_streak = 0
                if was_online:
                    if first_round:
                        # 开机时 Portal 会话通常已失效，这不是"掉线"，只是还没登录
                        log("启动时检测到未认证状态 → 直接尝试登录", "判定")
                    else:
                        log("复查确认：确实掉线 → 开始重新登录", "判定")
                        notify("检测到掉线，正在尝试重新登录", "校园网助手 · 掉线")
                    was_online = False
                    LOOP_STATE["online"] = False
                    interval = CONFIG["offline_check_base"]
                if is_campus_network():
                    update_status("authing", "正在登录…")
                    campus_fail_streak = 0
                    if try_login():
                        was_online = True
                        LOOP_STATE["online"] = True
                        interval = CONFIG["online_check_interval"]
                        standby = False
                        update_status("online", "登录成功")
                    else:
                        update_status("authing", "登录未成功，稍后自动重试")
                        log("本轮登录没有成功，按退避节奏稍后再试", "登录")
                        if manual:
                            notify("检测结果：仍在校园网，但登录未成功", "校园网助手 · 检测结果")
                else:
                    campus_fail_streak += 1
                    if not standby:
                        log(f"认证服务器不可达（第 {campus_fail_streak}/3 轮）→ 可能已离开校园网", "判定")
                    if manual:
                        notify("检测结果：不在校园网，无法登录", "校园网助手 · 检测结果")
                    if campus_fail_streak >= 3:
                        campus_fail_streak = 0
                        if exit_when_left:
                            log("连续 3 轮确认认证服务器不可达 → 判定已离开校园网，退出", "退出")
                            return
                        if not standby:
                            log("连续 3 轮确认不可达 → 判定不在校园网，转入待机", "待机")
                            update_status("no_campus", "不在校园网，待机中")
                            standby = True
                        LOOP_STATE["online"] = False
                        interval = CONFIG["online_check_interval"]
        except Exception as e:
            log(f"主循环出现异常：{e}（已自动恢复，继续运行）", "异常")

        first_round = False

        if stop_event.is_set():
            break

        # 等待下一次检测：要么到点，要么系统事件/快速哨兵/手动触发立即唤醒
        if net_event.wait(timeout=interval):
            net_event.clear()
            log("收到唤醒信号（系统事件 / 心跳失败 / 手动触发）→ 立即复查", "判定")
        # 掉线期间指数退避快速复查（2s→4s→8s 封顶），恢复在线后回到常规间隔
        if not was_online and interval < CONFIG["offline_check_max"]:
            interval = min(interval * 2, CONFIG["offline_check_max"])

    log("监控循环已停止", "退出")


_MUTEX_HANDLE = None


def acquire_single_instance():
    """用 Windows 命名互斥量保证同时只有一个实例在跑。
    进程退出（包括崩溃）时系统会自动释放，不会残留死锁。"""
    global _MUTEX_HANDLE
    if os.name != "nt":
        return True
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CreateMutexW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_bool,
            ctypes.c_wchar_p,
        ]
        handle = kernel32.CreateMutexW(None, False, "Local\\SCITC_CampusNet_KeepAlive")
        if not handle:
            return True  # 创建失败就不阻断启动
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            return False
        _MUTEX_HANDLE = handle
        return True
    except Exception:
        return True


if __name__ == "__main__":
    if not acquire_single_instance():
        log(
            "检测到已经有一个校园网助手在运行 → 本次启动自动退出"
            "（避免两个实例互相抢登录）",
            "启动",
        )
        raise SystemExit(0)

    try:
        import pystray  # noqa: F401
        import PIL  # noqa: F401
        run_tray()
    except ImportError as e:
        log(
            f"托盘组件未安装（{e}）→ 回退到控制台模式；安装命令：pip install pystray pillow",
            "启动",
        )
        monitor_loop()
