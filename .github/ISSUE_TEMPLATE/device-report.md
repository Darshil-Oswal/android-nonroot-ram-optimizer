---
name: Device & OEM Bloatware Report
about: Submit `pm list packages` and `dumpsys meminfo` diagnostics for Vivo, iQOO, Xiaomi/HyperOS, Realme/ColorOS, Samsung/OneUI, or Motorola devices.
title: "[Device Report] <Brand> <Model> (<RAM>GB, <OS/Android Version>)"
labels: ["device-report", "oem-registry"]
---

## Device Details
- **Brand / OEM:** <!-- e.g., Vivo, iQOO, Xiaomi, Redmi, POCO, Realme, Oppo, OnePlus, Samsung, Motorola -->
- **Model Name & Number:** <!-- e.g., iQOO Z9x 5G (I2219) / Redmi Note 13 / Galaxy A15 -->
- **Physical RAM:** <!-- e.g., 4GB / 6GB / 8GB -->
- **Android Version & OS Skin:** <!-- e.g., Android 16 / OriginOS 6, Funtouch OS 15, HyperOS 2, ColorOS 15, One UI 7, Hello UI -->
- **Active Default Launcher:**
  ```text
  # Output of: adb shell cmd shortcut get-default-launcher
  ```

> **Privacy Reminder:** Before pasting outputs below, feel free to redact your device serial number or any personal app names you prefer not to share.

---

## Memory & Swap Snapshot
Run these commands over ADB (or inside Shizuku/aShell without the `adb shell` prefix) and paste the output:

```bash
adb shell free -m
adb shell dumpsys meminfo | head -n 65
```

<details>
<summary>Paste free -m and dumpsys meminfo output here</summary>

```text
# Paste output here
```

</details>

---

## System & Pre-Installed Packages
Run:

```bash
adb shell pm list packages -s
```

<details>
<summary>Paste pm list packages -s output here</summary>

```text
# Paste output here
```

</details>

---

## Suspected RAM-Hog or OEM-Locked Packages (`USER_RESTRICTED` / `INTERNAL_ERROR`)
List any OEM bloatware, telemetry daemons, or lockscreen/widget services you tested or want analyzed:

| Package Name | Observed RAM (MB) | `pm uninstall -k --user 0` Result | Notes / Side Effects |
| :--- | :--- | :--- | :--- |
| `com.example.oemapp` | `e.g. 95 MB` | `Success` / `DELETE_FAILED_USER_RESTRICTED` / `Not tested` | `e.g. Safe to remove / Needed for settings` |

---

## Safety Confirmation
- [ ] I did **not** test or request removal of critical system UI, biometrics, Play Services (`com.google.android.gms` / `com.android.vending`), active default launcher, or banking/UPI apps.
