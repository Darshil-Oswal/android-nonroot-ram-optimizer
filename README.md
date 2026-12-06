# Vivo & iQOO Non-Root Performance Optimizer

**Fix Android lag, RAM starvation, ZRAM swap thrashing, and background app kills on 4GB–6GB RAM smartphones—with zero root, zero bootloader unlock, and 100% working UPI, Banking, & Google Play Integrity.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20pip%20%2F%20Zero%20Node-2ea44f)](#path-1-local-web-dashboard-easiest--pc--usb-or-wireless-adb)
[![Android 14–16](https://img.shields.io/badge/Android-14%20%E2%80%93%2016%20(Non--Root)-3DDC84?logo=android&logoColor=white)](#how-the-3-tier-oem-fallback-engine-works)
[![Play Integrity & UPI Safe](https://img.shields.io/badge/Banking%20%26%20UPI-100%25%20Preserved-0A7EA4)](#safety--banking-guarantee)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Built & Field-Tested for:** **Vivo & iQOO** (`OriginOS 6` & `Funtouch OS 14 / 15 / 16`), with a 3-tier non-root engine designed for **4GB–6GB RAM Android devices** across OEMs (**Xiaomi / Redmi / POCO HyperOS**, **Realme UI / ColorOS**, **OnePlus OxygenOS**, **Samsung One UI**, **Motorola Hello UI**).
>
> **Honest Scope:** The pre-built package database ([`registry/oem_vivo_iqoo.json`](registry/oem_vivo_iqoo.json) — 73 packages) is **verified for Vivo & iQOO**. The 3-tier ADB/AppOps architecture, Cached Apps Freezer, and UI/DNS tuning work across Android 14–16, and OEM registries for HyperOS, ColorOS, One UI, and Motorola are community-ready via [`CONTRIBUTING.md`](CONTRIBUTING.md) and our [Device Report Template](.github/ISSUE_TEMPLATE/device-report.md).

---

## TL;DR — What This Fixes in 2 Minutes

- **Stops UI freezes & home-screen reloads** caused by OEM pre-install bloat and ZRAM swap saturation on 4GB–6GB RAM phones.
- **Neutralizes OEM-locked bloatware** (`DELETE_FAILED_USER_RESTRICTED` packages like Vivo AppStore, Push Service, CardStore, Cloud, and LogSystem) using a **3-tier ADB/AppOps fallback** without crashing system services.
- **Enables Android's kernel Cached Apps Freezer** (`use_freezer=true`) so background apps freeze cleanly at 0% CPU instead of getting cold-killed every time you switch apps.
- **Keeps WhatsApp, UPI, & Banking warm and working** — automatically protects GPay, PhonePe, Paytm, BHIM, CRED, DigiLocker, mAadhaar, banking apps, and 2FA authenticators.
- **1-Click Full Rollback** — automatically saves a timestamped JSON snapshot in `snapshots/` before changing a single package or setting.

---

## Verified Real-World Benchmarks (`iQOO Z9x 5G` — 4GB RAM)

All measurements below were captured live over ADB on an **iQOO Z9x 5G (`I2219`, 4GB RAM / 3,466 MB usable physical RAM, Android 16, OriginOS 6)** with 50 GB free storage (confirming the lag was 100% RAM/ZRAM saturation):

| Metric | Before Optimization | After Optimization | Real-World Impact |
| :--- | :--- | :--- | :--- |
| **Official Android Free RAM** | ~69 MB Linux free | **~1,039 MB Free RAM** *(~872 MB verified baseline snapshot)* | Stops constant launcher & keyboard reloads |
| **ZRAM / Swap Pressure** | **1,613 MB / 2,047 MB (79%)** | **1,129 MB / 2,047 MB (55%)** *(997 MB / 49% mid-run)* | **-484 MB** swap thrashing reduced |
| **Cached Apps Freezer (`use_freezer`)** | `null` (disabled) | **`true` (active)** | Cached apps pause cleanly without CPU drain |
| **Meta / Facebook Stubs** | **287 MB RSS** *(even without FB installed)* | **0 MB (Removed)** | Reclaims nearly 300 MB immediately |
| **DeviceAsWebcam + Vivo Weather** | **144 MB RSS** | **0 MB (Removed)** | Removes idle background daemons |
| **Origin Island (`:island`)** | **68–117 MB RSS** | **0 MB** *(toggled OFF in Settings)* | Eliminates SystemUI plugin RAM spikes |
| **WhatsApp RAM Retention** | 52 MB *(constantly crushed)* | **115.8 MB – 144 MB** *(warm in RAM)* | Instant app switching with zero reload delay |
| **Bloatware & Telemetry Neutralized** | 0 | **44+ packages** *(73-package Vivo/iQOO registry)* | `USER_RESTRICTED` OEM services starved via Tier 3 |

---

## Choose Your Path (3 Ways to Run)

### Path 1: Local Web Dashboard *(Easiest — PC + USB or Wireless ADB)*

**Requirements:** **Python 3.10+** and **Android Platform Tools (`adb`)**. Zero `pip install`, zero `npm install`.

1. **Enable USB Debugging on your phone:**
   - Open **Settings → About phone → Software information** → tap **Build number 7 times**.
   - Open **Settings → System → Developer options** → turn **USB debugging** **ON**.
2. **Connect your phone to your PC** via USB cable and tap **Allow USB debugging** (check *Always allow from this computer*).
3. **Launch the Dashboard:**
   - **Windows:** Double-click [`Launch_Dashboard.bat`](Launch_Dashboard.bat) (automatically checks Python 3.10+ and `adb` in `PATH` or `platform-tools/`).
   - **macOS / Linux:** Run:
     ```bash
     chmod +x launch.sh && ./launch.sh
     ```
   - **Any OS (manual):** Run `python start.py` (or `python3 start.py`).
4. Your browser opens **`http://127.0.0.1:8765`**.
5. Pick a preset:
   - **Safe Light** — Removes only zero-risk bloat & telemetry.
   - **Balanced (Recommended)** — Removes safe OEM bloat + applies Tier-3 chokes to locked Vivo services + limits non-critical 3rd-party background drain + enables Cached Apps Freezer & DoT Private DNS.
   - **Aggressive 4GB** — Everything in *Balanced* plus disables Google App (`~539 MB` across 3 processes) and Android System Intelligence (best for 4GB devices if you don't use "Hey Google" voice match).
6. Click **Run Preset (1-Click / OTA Re-Apply)** and **reboot your phone once** when complete.

---

### Path 2: Phone-Only via Shizuku + aShell *(No PC Needed)*

Prefer optimizing directly on your phone without a computer?

1. Install **Shizuku** (from Play Store or official GitHub) and **aShell** (or Termux + `rish`).
2. On your phone: **Settings → System → Developer options → Enable Wireless debugging**.
3. Open **Shizuku → Pairing → Pair** → enter the 6-digit pairing code from the Wireless debugging notification → tap **Start** in Shizuku.
4. Open **aShell** and grant Shizuku permission when prompted.
5. Copy and run the pre-built script for your device:
   - **Recommended:** [`scripts/vivo_iqoo_shizuku_balanced.sh`](scripts/vivo_iqoo_shizuku_balanced.sh)
   - **4GB Aggressive:** [`scripts/vivo_iqoo_shizuku_aggressive_4gb.sh`](scripts/vivo_iqoo_shizuku_aggressive_4gb.sh)
   *(You can also generate a custom `.sh` anytime from the Web Dashboard using **Export Shizuku .sh**.)*
6. **Reboot your phone once** after the script finishes.

---

### Path 3: Windows PowerShell 1-Liner *(Direct CLI)*

If you have `adb` connected and want to run the Balanced preset directly without opening the web dashboard:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\vivo_iqoo_adb_optimizer.ps1
```

Reboot your phone once when it prints `Done! Reboot recommended.`

---

## Safety & Banking Guarantee

This tool is built to never brick your phone and never break financial or identity apps:

1. **Zero Root / Zero `/system` Modification:** Every operation runs strictly under standard ADB (`uid=2000` shell) or Shizuku. No root, no bootloader unlock, no `/system` edits.
2. **Play Integrity Preserved:** Never restricts or uninstalls `com.google.android.gms`, `com.google.android.gsf`, `com.android.vending`, or Phenotype sync.
3. **UPI, Banking, Govt ID & Messaging Always Whitelisted:** [`registry/critical_blacklist.json`](registry/critical_blacklist.json) hard-protects GPay, PhonePe, Paytm, BHIM, CRED, Indian/global banking apps, DigiLocker, mAadhaar, WhatsApp, Discord, Telegram, Signal, Teams, Outlook, and 2FA authenticators from any background restriction.
4. **Hard Blacklist + Dynamic Active Launcher Guard:** Critical Vivo/iQOO daemons (`com.vivo.sps`, `com.vivo.daemonService`, `com.vivo.pem`, `com.vivo.abe`, `com.vivo.vivo3rdalgoservice`, `com.vivo.aiengine`, biometrics) and your live default launcher (`cmd shortcut get-default-launcher`, e.g., `com.android.launcher3` or `com.bbk.launcher2`) are rejected at the backend if targeted.
5. **Safe to Turn Developer Options OFF Afterward:** Many banking apps (e.g., YONO, corporate MDMs, or UPI apps) complain if Developer Options is left enabled. Once optimization finishes and you reboot, **you can turn Developer Options OFF completely**. All uninstalled/disabled packages, Tier-3 AppOps chokes, Cached Apps Freezer, and Private DNS **persist across reboots** *(only the `0.5x` animation scale resets to `1.0x`)*.

---

## 4-Step In-Phone Checklist (Manual Toggles ADB Cannot Flip)

After running the optimizer and rebooting, flip these 4 toggles directly in your phone's Settings for maximum smoothness:

1. **Extended RAM / RAM Expansion → OFF**
   *Settings → RAM & storage space → Extended RAM* — stops slow UFS flash swap thrashing on 4GB–6GB models.
2. **Origin Island / Dynamic Capsule → OFF**
   *Settings → Origin Island* — prevents ~68–144 MB SystemUI plugin RAM spikes.
3. **Gallery AI Search & Jovi Smart Suggestions → OFF**
   Keeps `com.vivo.aiengine` and `com.vivo.gallery.aiservice` quiet in the background without touching core packages.
4. **Private DNS**
   Automatically configured to `dns.adguard-dns.com` (and auto-reverted to `opportunistic` if your current Wi-Fi/carrier blocks DNS-over-TLS port 853). You can verify it under *Settings → Network & internet → Private DNS*.

---

## How the 3-Tier OEM Fallback Engine Works

Modern OEM skins (OriginOS 6, Funtouch OS 14–16, HyperOS, ColorOS) block `pm uninstall` on pre-installed store, push, and telemetry apps. Instead of failing with raw Java `SecurityException` errors, [`backend/optimizer.py`](backend/optimizer.py) automatically escalates across 3 non-root tiers:

- **Tier 1 (`pm uninstall -k --user 0 <pkg>`):** Cleanly removes safe bloatware, Meta stubs, and telemetry (`com.facebook.*`, `com.vivo.networkimprove`, `com.vivo.hybrid`, `com.vivo.share`, `com.vivo.browser`, `com.android.bbklog`, etc.) for User 0.
- **Tier 2 (`pm disable-user --user 0` + `pm suspend --user 0`):** Automatically catches `DELETE_FAILED_INTERNAL_ERROR` packages like `com.vivo.magazine` (48 MB Lockscreen Magazine), `com.vivo.timerwidget`, `com.google.android.as`, and `com.google.android.googlequicksearchbox`.
- **Tier 3 (`cmd appops set ... ignore` + `pm set-app-links-allowed false` + `am set-standby-bucket restricted` + `am force-stop`):** Starves `DELETE_FAILED_USER_RESTRICTED` packages (`com.vivo.appstore`, `com.iqoo.website`, `com.vivo.pushservice`, `com.bbk.iqoo.logsystem`, `com.vivo.cardstore`, `com.bbk.cloud`, `com.vivo.weather.provider`, `com.vivo.upnpserver`, `com.vivo.floatingball`) using `ignore` (never `deny`, preventing crash-restart loops).

---

## Troubleshooting FAQ

<details>
<summary><strong><code>adb devices</code> shows nothing / Dashboard says "No device connected"</strong></summary>

1. Make sure **USB debugging** is enabled under **Developer options**.
2. Change the USB connection mode on your phone notification shade from *Charging only* to **File Transfer (MTP)** or **PTP**.
3. Try another USB cable (many charging-only cables lack data wires) or plug directly into a motherboard/laptop USB port instead of a hub.
4. On Vivo/iQOO, toggle **Developer options → Disable adb authorization timeout** ON if it keeps disconnecting.

</details>

<details>
<summary><strong><code>adb devices</code> shows <code>unauthorized</code></strong></summary>

Unlock your phone screen and look for the **"Allow USB debugging?"** popup. Check *"Always allow from this computer"* and tap **Allow**. If the popup didn't appear, toggle USB debugging OFF and back ON, then click **Refresh** in the dashboard.

</details>

<details>
<summary><strong>I see <code>DELETE_FAILED_USER_RESTRICTED</code> or <code>SecurityException</code> in logs</strong></summary>

That is normal on Android 14–16 OEM ROMs! The optimizer catches these automatically and escalates the package to **Tier 2** (`disable-user` + `suspend`) or **Tier 3** (`appops ignore` + `restricted` standby bucket + app-link block + `force-stop`).

</details>

<details>
<summary><strong>What happens after a Vivo / iQOO system OTA update?</strong></summary>

Major OS updates sometimes re-enable a few pre-installed OEM stubs or reset `device_config` flags. Simply reconnect and click **Run Preset (1-Click / OTA Re-Apply)** (or re-run your Shizuku script) to restore your clean state in seconds.

</details>

<details>
<summary><strong>How do I undo changes (1-Click Rollback)?</strong></summary>

Every run saves a timestamped snapshot inside `snapshots/`. Open the Web Dashboard (`http://127.0.0.1:8765`), find your snapshot under **Snapshots & 1-Click Rollback**, and click **Restore**. It automatically runs `cmd package install-existing <pkg>`, `pm unsuspend`/`pm enable`, `cmd appops reset <pkg>`, restores `app-links`, and reverts tracked settings.

</details>

---

## Expanding to Xiaomi, Realme, Samsung, Motorola & Other OEMs

While `registry/oem_vivo_iqoo.json` currently targets **Vivo & iQOO** (`73` verified packages), the engine is modular and ready for community OEM registries (`Xiaomi / Redmi / POCO HyperOS`, `Realme UI`, `Oppo ColorOS`, `OnePlus OxygenOS`, `Samsung One UI`, `Motorola Hello UI`).

- Want your phone supported? Open a **[Device & OEM Bloatware Report](.github/ISSUE_TEMPLATE/device-report.md)** with your `pm list packages -s` and `dumpsys meminfo` output.
- Want to add a package or OEM registry PR? Read [`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE).

---

<details>
<summary><strong>Maintainer Reference: Suggested GitHub Repository Name, Description & Topics</strong></summary>

- **Repository Name:** `android-nonroot-ram-optimizer` *(or `vivo-iqoo-nonroot-optimizer`)*
- **GitHub Description:**
  `Non-root ADB & Shizuku performance optimizer for 4GB–6GB RAM Vivo & iQOO phones (OriginOS 6, Funtouch OS 14–16). Fixes lag, ZRAM swap thrashing & app kills with 3-tier fallback, 1-click rollback, and 100% working Play Integrity & UPI.`
- **GitHub Topics (18):**
  `android` `adb` `shizuku` `debloater` `vivo` `iqoo` `originos` `funtouchos` `non-root` `ram-optimizer` `zram` `android-performance` `bloatware-remover` `play-integrity` `4gb-ram` `python` `hyperos` `oneui`

</details>
