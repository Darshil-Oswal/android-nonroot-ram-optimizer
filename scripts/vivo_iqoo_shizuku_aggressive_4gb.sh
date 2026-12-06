#!/system/bin/sh
# Vivo & iQOO Non-Root Optimizer — Shizuku Script (Preset: aggressive_4gb)
# Run inside aShell (with Shizuku) or Termux + rish. No PC or root required.

echo '[1/4] Applying 3-Tier Debloat & Chokes...'

is_present() {
  pm path "$1" >/dev/null 2>&1
}

choke_pkg() {
  PKG="$1"
  MODE="$2"
  if [ "$MODE" = "light" ]; then
    cmd appops set "$PKG" RUN_ANY_IN_BACKGROUND ignore 2>/dev/null
    cmd appops set "$PKG" WAKE_LOCK ignore 2>/dev/null
    am set-standby-bucket "$PKG" restricted 2>/dev/null
    return
  fi
  cmd appops set "$PKG" RUN_IN_BACKGROUND ignore 2>/dev/null
  cmd appops set "$PKG" RUN_ANY_IN_BACKGROUND ignore 2>/dev/null
  cmd appops set "$PKG" WAKE_LOCK ignore 2>/dev/null
  cmd appops set "$PKG" SCHEDULE_EXACT_ALARM ignore 2>/dev/null
  cmd appops set "$PKG" POST_NOTIFICATION ignore 2>/dev/null
  cmd appops set "$PKG" TOAST_WINDOW ignore 2>/dev/null
  if [ "$MODE" != "no_overlay" ]; then
    cmd appops set "$PKG" SYSTEM_ALERT_WINDOW ignore 2>/dev/null
  fi
  am set-standby-bucket "$PKG" restricted 2>/dev/null
  am make-uid-idle --user 0 "$PKG" 2>/dev/null
  am force-stop "$PKG" 2>/dev/null
  cmd jobscheduler cancel "$PKG" 2>/dev/null
}

debloat_pkg() {
  PKG="$1"
  if ! is_present "$PKG"; then
    echo "[SKIP] $PKG (not installed on ROM)"
    return
  fi
  OUT=$(pm uninstall -k --user 0 "$PKG" 2>&1)
  if echo "$OUT" | grep -q "Success"; then
    echo "[UNINSTALLED] $PKG"
  else
    DOUT=$(pm disable-user --user 0 "$PKG" 2>&1)
    if echo "$DOUT" | grep -q "disabled"; then
      pm suspend --user 0 "$PKG" 2>/dev/null
      am force-stop "$PKG" 2>/dev/null
      echo "[DISABLED] $PKG"
    else
      choke_pkg "$PKG" "full"
      echo "[CHOKED] $PKG"
    fi
  fi
}

debloat_pkg "com.facebook.appmanager"
debloat_pkg "com.facebook.services"
debloat_pkg "com.facebook.system"
debloat_pkg "com.android.DeviceAsWebcam"
debloat_pkg "com.vivo.weather"
debloat_pkg "com.vivo.widgetweather"
if is_present "com.vivo.weather.provider"; then
  choke_pkg "com.vivo.weather.provider" "full"
  echo "[CHOKED] com.vivo.weather.provider"
fi
debloat_pkg "com.vivo.browser"
debloat_pkg "com.vivo.browser.overlay"
debloat_pkg "com.android.bbklog"
debloat_pkg "com.vivo.networkimprove"
debloat_pkg "com.vivo.nps"
debloat_pkg "com.vivo.nps.overlay"
debloat_pkg "com.vivo.Tips"
debloat_pkg "com.vivo.feedback"
debloat_pkg "com.vivo.easyshare"
debloat_pkg "com.vivo.share"
debloat_pkg "com.vivo.share.overlay"
debloat_pkg "com.vivo.game"
debloat_pkg "com.vivo.desktopstickers"
debloat_pkg "com.vivo.livewallpaper.plant"
debloat_pkg "com.vivo.musicwidgetmix"
debloat_pkg "com.vivo.musicmixcard"
debloat_pkg "com.yozo.vivo.office"
debloat_pkg "com.yozo.vivo.office.overlay"
debloat_pkg "com.vivo.smartoffice"
debloat_pkg "com.vivo.smartoffice.overlay"
debloat_pkg "com.vivo.unionpay"
debloat_pkg "com.bbk.cloud.overlay"
debloat_pkg "com.vivo.hybrid"
debloat_pkg "com.vivo.hiboard"
debloat_pkg "com.vivo.globalsearch"
debloat_pkg "com.vivo.wallet"
debloat_pkg "com.vivo.health"
debloat_pkg "com.vivo.vivokaraoke"
debloat_pkg "com.vivo.countdownwidget"
debloat_pkg "com.vivo.widget.cleanspeed"
debloat_pkg "com.vivo.widget.gallery"
debloat_pkg "com.vivo.doubletimezoneclock"
debloat_pkg "com.vivo.card"
debloat_pkg "com.vivo.email"
debloat_pkg "com.vivo.space"
debloat_pkg "com.vivo.translator"
debloat_pkg "com.vivo.childrenmode"
debloat_pkg "com.vivo.website"
debloat_pkg "com.android.egg"
debloat_pkg "com.android.bookmarkprovider"
debloat_pkg "com.android.providers.partnerbookmarks"
debloat_pkg "com.android.email.partnerprovider"
debloat_pkg "com.google.android.feedback"
debloat_pkg "com.google.mainline.telemetry"
debloat_pkg "com.google.android.ondevicepersonalization.services"
debloat_pkg "com.google.android.federatedcompute"
debloat_pkg "com.google.android.printservice.recommendation"
debloat_pkg "com.vivo.magazine"
if is_present "com.vivo.timerwidget"; then
  DOUT=$(pm disable-user --user 0 "com.vivo.timerwidget" 2>&1)
  if echo "$DOUT" | grep -q "disabled"; then
    am force-stop "com.vivo.timerwidget" 2>/dev/null
    echo "[DISABLED] com.vivo.timerwidget"
  else
    choke_pkg "com.vivo.timerwidget" "full"
    echo "[CHOKED] com.vivo.timerwidget"
  fi
fi
if is_present "com.qualcomm.qti.devicestatisticsservice"; then
  DOUT=$(pm disable-user --user 0 "com.qualcomm.qti.devicestatisticsservice" 2>&1)
  if echo "$DOUT" | grep -q "disabled"; then
    am force-stop "com.qualcomm.qti.devicestatisticsservice" 2>/dev/null
    echo "[DISABLED] com.qualcomm.qti.devicestatisticsservice"
  else
    choke_pkg "com.qualcomm.qti.devicestatisticsservice" "full"
    echo "[CHOKED] com.qualcomm.qti.devicestatisticsservice"
  fi
fi
if is_present "com.google.android.as"; then
  DOUT=$(pm disable-user --user 0 "com.google.android.as" 2>&1)
  if echo "$DOUT" | grep -q "disabled"; then
    am force-stop "com.google.android.as" 2>/dev/null
    echo "[DISABLED] com.google.android.as"
  else
    choke_pkg "com.google.android.as" "full"
    echo "[CHOKED] com.google.android.as"
  fi
fi
if is_present "com.google.android.googlequicksearchbox"; then
  DOUT=$(pm disable-user --user 0 "com.google.android.googlequicksearchbox" 2>&1)
  if echo "$DOUT" | grep -q "disabled"; then
    am force-stop "com.google.android.googlequicksearchbox" 2>/dev/null
    echo "[DISABLED] com.google.android.googlequicksearchbox"
  else
    choke_pkg "com.google.android.googlequicksearchbox" "full"
    echo "[CHOKED] com.google.android.googlequicksearchbox"
  fi
fi
if is_present "com.google.android.projection.gearhead"; then
  DOUT=$(pm disable-user --user 0 "com.google.android.projection.gearhead" 2>&1)
  if echo "$DOUT" | grep -q "disabled"; then
    am force-stop "com.google.android.projection.gearhead" 2>/dev/null
    echo "[DISABLED] com.google.android.projection.gearhead"
  else
    choke_pkg "com.google.android.projection.gearhead" "full"
    echo "[CHOKED] com.google.android.projection.gearhead"
  fi
fi
if is_present "com.vivo.appstore"; then
  choke_pkg "com.vivo.appstore" "full"
  pm set-app-links-allowed --user 0 --package "com.vivo.appstore" false 2>/dev/null
  pm set-app-links --package "com.vivo.appstore" 0 all 2>/dev/null
  echo "[CHOKED] com.vivo.appstore"
fi
if is_present "com.bbk.appstore"; then
  choke_pkg "com.bbk.appstore" "full"
  pm set-app-links-allowed --user 0 --package "com.bbk.appstore" false 2>/dev/null
  pm set-app-links --package "com.bbk.appstore" 0 all 2>/dev/null
  echo "[CHOKED] com.bbk.appstore"
fi
if is_present "com.iqoo.website"; then
  choke_pkg "com.iqoo.website" "full"
  pm set-app-links-allowed --user 0 --package "com.iqoo.website" false 2>/dev/null
  pm set-app-links --package "com.iqoo.website" 0 all 2>/dev/null
  echo "[CHOKED] com.iqoo.website"
fi
if is_present "com.vivo.pushservice"; then
  choke_pkg "com.vivo.pushservice" "no_overlay"
  echo "[CHOKED] com.vivo.pushservice"
fi
if is_present "com.bbk.iqoo.logsystem"; then
  choke_pkg "com.bbk.iqoo.logsystem" "full"
  cmd appops set "com.bbk.iqoo.logsystem" GET_USAGE_STATS ignore 2>/dev/null
  cmd appops set "com.bbk.iqoo.logsystem" READ_DEVICE_IDENTIFIERS ignore 2>/dev/null
  echo "[CHOKED] com.bbk.iqoo.logsystem"
fi
if is_present "com.vivo.cardstore"; then
  choke_pkg "com.vivo.cardstore" "full"
  pm set-app-links-allowed --user 0 --package "com.vivo.cardstore" false 2>/dev/null
  pm set-app-links --package "com.vivo.cardstore" 0 all 2>/dev/null
  echo "[CHOKED] com.vivo.cardstore"
fi
if is_present "com.bbk.cloud"; then
  choke_pkg "com.bbk.cloud" "full"
  echo "[CHOKED] com.bbk.cloud"
fi
if is_present "com.vivo.upnpserver"; then
  choke_pkg "com.vivo.upnpserver" "full"
  echo "[CHOKED] com.vivo.upnpserver"
fi
if is_present "com.vivo.floatingball"; then
  choke_pkg "com.vivo.floatingball" "full"
  echo "[CHOKED] com.vivo.floatingball"
fi
if is_present "com.vivo.ai.agent"; then
  choke_pkg "com.vivo.ai.agent" "full"
  echo "[CHOKED] com.vivo.ai.agent"
fi
is_present "com.vivo.gallery.aiservice" && choke_pkg "com.vivo.gallery.aiservice" "light" && echo "[LIGHT_CHOKED] com.vivo.gallery.aiservice"

echo '[2/4] Applying Cached Apps Freezer & OS Tweaks...'
device_config put activity_manager_native_boot use_freezer true
settings put global cached_apps_freezer enabled
settings put global ble_scan_always_enabled 0
settings put global wifi_scan_always_enabled 0
settings put global send_action_app_error 0
settings put global network_improve_plan 0
settings put global nip_agree 0
settings put global window_animation_scale 0.5
settings put global transition_animation_scale 0.5
settings put global animator_duration_scale 0.5
settings delete secure assistant 2>/dev/null
settings delete secure voice_interaction_service 2>/dev/null

echo '[3/4] Trimming App Caches...'
pm trim-caches 128G 2>/dev/null

echo '[4/4] Done! Reboot your phone and ensure Extended RAM + Origin Island are OFF in Settings.'
