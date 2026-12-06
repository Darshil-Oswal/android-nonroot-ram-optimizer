# Vivo / iQOO OEM Fallback & Android 14–16 Rules

1. **3-Tier Fallback Engine:**
   - **Tier 1:** `pm uninstall -k --user 0 <pkg>`
   - **Tier 2** *(on `DELETE_FAILED_INTERNAL_ERROR` / failure, e.g., `com.vivo.magazine`)*: `pm disable-user --user 0 <pkg>` + `pm suspend --user 0 <pkg>`
   - **Tier 3** *(on `DELETE_FAILED_USER_RESTRICTED` / `SecurityException`, e.g., `com.vivo.appstore`, `com.iqoo.website`, `com.vivo.pushservice`, `com.bbk.iqoo.logsystem`, `com.vivo.cardstore`, `com.bbk.cloud`, `com.vivo.weather.provider`, `com.vivo.upnpserver`, `com.vivo.floatingball`)*:
     - `cmd appops set <pkg> RUN_IN_BACKGROUND ignore`
     - `cmd appops set <pkg> RUN_ANY_IN_BACKGROUND ignore`
     - `cmd appops set <pkg> WAKE_LOCK ignore`
     - `cmd appops set <pkg> SCHEDULE_EXACT_ALARM ignore`
     - `cmd appops set <pkg> POST_NOTIFICATION ignore`
     - `cmd appops set <pkg> TOAST_WINDOW ignore`
     - `cmd appops set <pkg> SYSTEM_ALERT_WINDOW ignore` *(when applicable)*
     - `pm set-app-links-allowed --user 0 --package <pkg> false` + `pm set-app-links --package <pkg> 0 all` *(for link/store handlers)*
     - `am set-standby-bucket <pkg> restricted` + `am make-uid-idle --user 0 <pkg>` + `am force-stop <pkg>` + `cmd jobscheduler cancel <pkg>`

2. **Verified Android 14–16 Quirks:**
   - Never use `cmd appops set <pkg> BOOT_COMPLETED ignore` (not an AOSP AppOp; fails with `Unknown operation string`).
   - Always use `ignore`, never `deny`, for background/service AppOps so persistent OEM services do not crash-restart in a loop.
   - Always use `settings delete secure <key>` instead of `settings put secure <key> ""` (PowerShell strips empty string arguments).
   - Never rely on `am set-standby-bucket` alone for OEM-exempted packages—OriginOS resets exempted buckets back to `5`/`10`, so AppOps + `pm set-app-links-allowed false` + Private DNS are mandatory.
   - Always probe DNS reachability after setting Private DNS (`dns.adguard-dns.com`) and auto-revert to `opportunistic` if the network blocks DoT port 853.
