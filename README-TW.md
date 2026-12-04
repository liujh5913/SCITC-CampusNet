<!-- SCITC 校園網路助手 · liujh5913/SCITC-CampusNet -->

[简体中文](README.md) | **繁體中文** | [English](README-EN.md)

<div align="center">

# SCITC 校園網路助手

一個常駐系統匣、斷線秒級重連的校園網路自動認證工具。

[![Stars](https://img.shields.io/github/stars/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=eac54f&logo=github)](https://github.com/liujh5913/SCITC-CampusNet)
[![Issues](https://img.shields.io/github/issues/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=1F883D&logo=github)](https://github.com/liujh5913/SCITC-CampusNet/issues)
[![License](https://img.shields.io/github/license/liujh5913/SCITC-CampusNet?style=flat&labelColor=444444&color=blue)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat&labelColor=444444&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?style=flat&labelColor=444444&logo=windows11&logoColor=white)](#-支援平台)

[提交問題](https://github.com/liujh5913/SCITC-CampusNet/issues/new) · [查看更新](https://github.com/liujh5913/SCITC-CampusNet/commits)

</div>

> [!IMPORTANT]
> 首次執行前需要先準備好 `config.json`：原始碼執行請把 `config.example.json` 複製為 `config.json`；exe 首次啟動會在相同目錄自動產生範本，填好帳號密碼後重新啟動即可。
> 程式只在本機讀寫設定與日誌，不會向任何伺服器上傳你的憑證。

本專案基於 [GaoCi9008/SCITC-CMCC](https://github.com/GaoCi9008/SCITC-CMCC)（MIT License）修改，在原版「60 秒輪詢 + 斷線就登入」的基礎上，補齊了偵測及時性、常駐執行和日誌可讀性。認證協定的抓包分析由原倉庫作者 告辞 完成；更早的靈感來自 [xiaoxiaoguai-yyds](https://github.com/xiaoxiaoguai-yyds) 學長的 [SCITC-xiaoyuanwifi](https://github.com/xiaoxiaoguai-yyds/SCITC-xiaoyuanwifi) 專案。

## ✨ 功能特色

| 能力 | 說明 |
|---|---|
| 🖥️ 系統匣常駐 | 無主控台視窗，關不掉；右鍵可手動偵測、開啟日誌、結束程式 |
| 🔌 自動讀取 MAC | 直接讀取目前網路卡實際 MAC，開啟「隨機硬體位址」也能正確識別 |
| ⚡ 秒級發現斷線 | 5~10 秒隨機心跳 + Windows 網路事件 + 60 秒常規巡檢，三重喚醒 |
| 🧠 狀態機判定 | 「線上」= 在校園網路且外網暢通，離開校園網路自動轉紅色待機，回校自動登入 |
| 🔁 主備帳號切換 | 主帳號提示「線上超過最大數」時自動切換備用帳號，只切一次 |
| 🪵 日誌可讀 | 每條日誌帶標籤，寫明原因；歷史日誌封存到 `logs/`，按天保留 |
| 🔔 原生通知 | 斷線、切換帳號、登入成功、登入失敗、手動偵測結果均有 Windows 通知 |
| 🔒 單一實例保護 | 命名互斥量防止重複啟動，避免兩個實例互相搶登入 |

## 🔄 相對原版的改動

原版能跑通認證，但把「偵測」和「執行」做得很粗。下面是逐項對照：

| 方面 | 原版 | 現在 |
|---|---|---|
| 斷線偵測 | 固定 60 秒輪詢 | 系統事件 + 5~10 秒隨機心跳 + 60 秒巡檢，誰先發現用誰 |
| 線上判定 | 抓百度首頁查關鍵字（頁面含「登入」會誤判） | 存取 204 偵測位址，用狀態碼二分，零歧義 |
| MAC 位址 | 手動填寫，換網路卡／隨機 MAC 就要改設定 | 自動讀取目前網路卡，隨機 MAC 也能對上 Portal |
| 帳號 | 單帳號，超限後只能空等 | 主帳號超限自動切換備用帳號，每輪只切一次 |
| 執行形態 | 前景終端機，誤關就停 | 系統匣常駐、無視窗、單一實例鎖 |
| 離開校園網路 | 直接結束行程 | 轉紅色待機，回到校園網路自動登入 |
| 抗抖動 | 一次失敗就重登 | 認證伺服器 3 次偵測 + 狀態二次確認 |
| 日誌 | 啟動時刪除，只有一行結論 | 分標籤、寫原因、封存到 `logs/`、保留可設天數 |
| 通知 | 無 | 斷線／切換帳號／登入成功／登入失敗／手動偵測均有通知 |
| 網路環境 | 跟隨系統代理 | 強制直連，避免代理導致偵測結果失真 |
| 設定 | 寫死在原始碼裡 | 外置 `config.json`，原始碼不含任何憑證 |

## 💻 支援平台

| 系統 | 支援情況 | 說明 |
|---|---|---|
| Windows 11 / Windows 10 | ✅ 完整支援 | 依賴 `netsh`、NCSI 與系統匣 |
| Windows 8.1 | ⚠️ 有限支援 | 無 NCSI 連線性提示，僅靠介面變化與定時巡檢 |
| Linux / macOS | ❌ 不支援 | 程式依賴 Windows API 與 `netsh` |

環境需求：Python 3.8 以上，依賴見 [`requirements.txt`](requirements.txt)。

## 🚀 快速開始

### 方式一：下載 exe（推薦，無需安裝 Python）

1. 開啟 [Releases](https://github.com/liujh5913/SCITC-CampusNet/releases/latest)，下載 `校园网.exe`
2. 放到一個固定目錄（例如 `D:\CampusNet\`），雙擊執行
3. 首次執行會在相同目錄產生 `config.json`，填好帳號密碼後重新啟動
4. 圖示會出現在工作列右下角的 `^` 溢出區

> [!NOTE]
> exe 由 PyInstaller 打包，未做程式碼簽章，SmartScreen 或部分防毒軟體可能提示「未知發行者」。原始碼完全公開，介意者可改用下方的原始碼執行方式。

### 方式二：原始碼執行

```powershell
git clone https://github.com/liujh5913/SCITC-CampusNet.git
cd SCITC-CampusNet

pip install -r requirements.txt

# 產生你自己的設定（該檔案已被 .gitignore 忽略，不會被提交）
Copy-Item config.example.json config.json
notepad config.json
```

填好 `user_id` / `passwd` 後執行：

```powershell
pythonw 校园网.py
```

`pythonw` 不彈主控台視窗，程式只在右下角系統匣的溢出區（`^`）裡顯示一個圖示：

| 圖示 | 含義 |
|---|---|
| ⚪ 灰色 | 正在啟動／首次偵測中 |
| 🟢 綠色 | 在校園網路且線上 |
| 🟠 橙色 | 偵測到斷線，正在登入 |
| 🔴 紅色 | 不在校園網路，待機中（回到校園網路會自動登入） |

> [!TIP]
> 把系統匣圖示從 `^` 溢出區拖到工作列，以後就能一直看到它。
> 想開機自啟：`Win + R` 輸入 `shell:startup`，在開啟的資料夾裡新建指向 `pythonw.exe "D:\路徑\校园网.py"` 的捷徑即可。

## ⚙️ 設定說明

所有設定都在 `config.json`，修改後重新啟動生效。

| 設定項 | 預設值 | 說明 |
|---|---|---|
| `user_id` / `passwd` | — | 校園網路帳號密碼（必填） |
| `backup_user_id` / `backup_passwd` | 空 | 備用帳號，留空則不啟用切換 |
| `auth_host` / `auth_path` | `10.2.1.27` / `/api/portal/webauth` | 認證伺服器與介面 |
| `wlanacname` | `SCITC-BRAS-ME60` | 認證參數，需與學校一致 |
| `mac` | 空 | 留空自動讀取目前網路卡 MAC；填了則強制使用 |
| `campus_ssid` | 空 | 校園網路 WiFi 名稱，留空不檢查 |
| `timeout` / `probe_timeout` | `8` / `5` | 登入逾時／外網偵測逾時（秒） |
| `retry_times` / `retry_interval` | `3` / `5` | 單次登入的重試次數與間隔 |
| `online_check_interval` | `60` | 常規巡檢間隔（秒） |
| `fast_probe_min` / `fast_probe_max` | `5` / `10` | 快速哨兵的隨機間隔（秒），`min` 設 0 可關閉 |
| `offline_check_base` / `offline_check_max` | `2` / `8` | 斷線後的指數退避區間（秒） |
| `internet_check_url` | 鴻蒙 204 位址 | 回傳 204 視為線上，302/200 視為被認證頁攔截 |
| `log_file` / `log_keep_days` | `campus_login.log` / `7` | 目前日誌檔名／歷史日誌保留天數 |

> [!CAUTION]
> `config.json` 裡是明文帳號密碼，請勿提交到 git、截圖或分享。倉庫已透過 [`.gitignore`](.gitignore) 屏蔽該檔案。

## 🔍 運作原理

三個獨立的「鬧鐘」負責叫醒主迴圈，但都不直接做決定：

```text
① 快速哨兵   每 5~10 秒靜默偵測 204
② 系統事件   Windows NCSI / 網路卡介面變化
③ 常規巡檢   每 60 秒兜底
            ↓ 任一觸發
        權威判定（主迴圈）
            ↓
   外網 204 通過？
   ├─ 是 → 再確認是否在校園網路（TCP 偵測認證伺服器）
   │       ├─ 在 → 線上（綠）
   │       └─ 不在（如連了家裡的 WiFi）→ 待機（紅）
   └─ 否 → 在校園網路？
           ├─ 在 → 斷線，重新登入（連續 3 次確認，抗抖動）
           └─ 不在 → 連續 3 輪確認後轉待機
```

幾個刻意的設計：

- **哨兵只負責「推一把」**，失敗後由主迴圈用 204 複檢 + 認證伺服器偵測雙重確認，不會因為一次逾時就猛刷登入。
- **線上到待機要連續兩次確認**，避免切換 AP、SSID 讀取抖動被誤判成「離開 → 恢復」。
- **登入前才讀取 MAC**，因為 Windows 的隨機硬體位址是按 WiFi 記憶的，換網路後會變。
- **主備切換只對「裝置超限」類錯誤觸發**，且只切一次，防止兩個帳號互相擠下線。

## 🪵 日誌

- 最新日誌固定寫在專案根目錄的 `campus_login.log`
- 每次啟動會把上一份日誌封存到 `logs/campus_login_日期_時間.log`
- 超過 `log_keep_days` 天的封存檔自動清理

日誌格式為 `[時間] [標籤] 說明`，標籤含義會在每次啟動時列印一遍，例如：

```text
[2026-12-04 22:04:38] [判定] 收到喚醒訊號（系統事件 / 心跳失敗 / 手動觸發）→ 立即複查
[2026-12-04 22:04:38] [判定] 偵測認證伺服器 10.2.1.27:80 第 1/3 次 → 不通（[WinError 10051] ...）
[2026-12-04 22:04:40] [判定] 偵測認證伺服器 10.2.1.27:80 第 3/3 次 → 通（說明人還在校園網路內）
[2026-12-04 22:04:41] [登入] 認證伺服器回傳 success → 登入成功
```

## ❓ 常見問題

<details>
<summary>系統匣裡找不到圖示</summary>

Windows 預設把新程式的圖示摺疊進工作列的 `^` 溢出區。點開它找到「SCITC 校園網路助手」，拖到工作列即可常駐。

</details>

<details>
<summary>執行了兩次，出現兩個圖示</summary>

程式帶單一實例鎖，正常情況下第二個實例會寫一行日誌後自動結束。如果已經存在兩個，請從系統匣選單結束後重新啟動。

</details>

<details>
<summary>收不到 Windows 通知</summary>

檢查「設定 → 系統 → 通知」是否關閉了本程式，以及是否開啟了專注輔助／勿擾模式。日誌裡的 `[通知]` 行可以確認通知確實已發出。

</details>

<details>
<summary>一直提示「寬頻帳號線上超過最大數」</summary>

說明帳號已在其他裝置登入。若設定了備用帳號，程式會自動切換；否則請到校園網路自助服務頁面解綁不用的裝置。

</details>

<details>
<summary>一直顯示「斷線」，但網路其實是通的</summary>

多半是偵測位址被攔截或失效。`internet_check_url` 可以換成其它廠商的同類端點，例如：

- 小米：`http://connect.rom.miui.com/generate_204`
- Google：`http://gstatic.com/generate_204`
- Cloudflare：`http://cp.cloudflare.com/generate_204`

它們都遵循「回傳 204 = 外網可達」的約定，換一個仍可正常運作。

</details>

<details>
<summary>學校換了認證伺服器或介面</summary>

重新抓包，更新 `config.json` 中的 `auth_host`、`auth_path`、`wlanacname` 等參數。認證參數通常為：

```text
wlanacname=SCITC-BRAS-ME60
wlanuserip=你的本機IP
mac=你的MAC位址
userId=你的帳號
passwd=你的密碼
loginMode=password
recordTerminalMac=Y
browserFingerprint=隨機32位十六進位字串
```

</details>

## 🔒 授權條款

本專案基於 [MIT License](LICENSE) 開源，原作者版權聲明保留在 `LICENSE` 中。

```text
Copyright (c) 2026 告辞
Copyright (c) 2026 HomoOS (modifications)
```

## 🙏 致謝

- [xiaoxiaoguai-yyds](https://github.com/xiaoxiaoguai-yyds)：更早的 [SCITC-xiaoyuanwifi](https://github.com/xiaoxiaoguai-yyds/SCITC-xiaoyuanwifi) 專案，為本專案提供了最初的靈感
- [GaoCi9008/SCITC-CMCC](https://github.com/GaoCi9008/SCITC-CMCC)：原版腳本，認證協定的抓包分析由作者 告辞 完成

## ⚠️ 免責聲明

本工具僅供學習與交流使用，請遵守學校的網路管理規定。使用本工具造成的任何後果（包括但不限於帳號被限制、網路中斷等）由使用者自行承擔。請勿用於商業用途或非法目的。

## 🌟 統計資料

[![Star History Chart](https://api.star-history.com/svg?repos=liujh5913/SCITC-CampusNet&type=Date)](https://www.star-history.com/#liujh5913/SCITC-CampusNet&Date)
