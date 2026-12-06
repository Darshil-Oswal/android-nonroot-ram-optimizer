# ADB Safety & Zero-Bootloop Rules

1. **Zero Root / Zero `/system` Modification:** Every command must run strictly under standard `adb` (`uid=2000` / `shell`) or exported Shizuku scripts. Never attempt `su`, `/system` remounts, or hardcoded `service call package <N>` binder transaction indices.
2. **Hard Blacklist Enforcement:** Never uninstall, disable, or suspend any package in `registry/critical_blacklist.json`. Backend validation must reject any request targeting a blacklisted package.
3. **Dynamic Launcher Guard:** Always detect the active default launcher via `cmd shortcut get-default-launcher` (e.g., `com.android.launcher3` on OriginOS 6 vs. `com.bbk.launcher2` on Funtouch OS) and treat it as immutable.
4. **UPI, Banking, Govt ID & Messaging Whitelist:** Never apply `RUN_ANY_IN_BACKGROUND ignore` or `restricted` standby buckets to UPI apps (`GPay`, `PhonePe`, `Paytm`, `BHIM`, `CRED`), banking apps, DigiLocker/mAadhaar, 2FA authenticators, WhatsApp/messaging, or work apps (`Teams`, `Outlook`).
5. **Preserve Play Integrity & FCM:** Never restrict `com.google.android.gms`, `com.google.android.gsf`, or `com.android.vending`, and never disable Phenotype sync globally (`set_sync_disabled_for_tests persistent`).
6. **Snapshot Before Mutate:** Always write a timestamped JSON snapshot in `snapshots/` before applying any package, `appops`, or settings mutation.
7. **Sanitized Errors:** Never expose raw Java `SecurityException` stack traces to users. Catch OEM restrictions cleanly and escalate through the 3-tier fallback engine.
