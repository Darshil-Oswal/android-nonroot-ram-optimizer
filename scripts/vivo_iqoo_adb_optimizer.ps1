# Vivo & iQOO Non-Root ADB Optimizer (Preset: balanced)
$ErrorActionPreference = "Continue"

$adbArgs = @()
if ($env:ANDROID_SERIAL) {
    $adbArgs = @("-s", $env:ANDROID_SERIAL)
} else {
    $connected = (& adb devices) | Select-String "\tdevice$"
    if (-not $connected) {
        Write-Error "No authorized ADB device found. Enable USB Debugging and reconnect."
        exit 1
    }
    if ($connected.Count -gt 1) {
        Write-Error "Multiple ADB devices detected. Set `$env:ANDROID_SERIAL before running."
        exit 1
    }
}

$targets = @(
    @{ pkg = "com.facebook.appmanager"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.facebook.services"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.facebook.system"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.android.DeviceAsWebcam"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.weather"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.widgetweather"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.weather.provider"; action = "tier3_choke" },
    @{ pkg = "com.vivo.browser"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.browser.overlay"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.android.bbklog"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.networkimprove"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.nps"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.nps.overlay"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.Tips"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.feedback"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.easyshare"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.share"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.share.overlay"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.game"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.desktopstickers"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.livewallpaper.plant"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.musicwidgetmix"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.musicmixcard"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.yozo.vivo.office"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.yozo.vivo.office.overlay"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.smartoffice"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.smartoffice.overlay"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.unionpay"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.bbk.cloud.overlay"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.hybrid"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.hiboard"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.globalsearch"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.wallet"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.health"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.vivokaraoke"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.countdownwidget"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.widget.cleanspeed"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.widget.gallery"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.doubletimezoneclock"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.card"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.email"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.space"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.translator"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.childrenmode"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.website"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.android.egg"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.android.bookmarkprovider"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.android.providers.partnerbookmarks"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.android.email.partnerprovider"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.google.android.feedback"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.google.mainline.telemetry"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.google.android.ondevicepersonalization.services"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.google.android.federatedcompute"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.google.android.printservice.recommendation"; action = "pm_uninstall_user_0" },
    @{ pkg = "com.vivo.magazine"; action = "tier2_disable_and_suspend" },
    @{ pkg = "com.vivo.timerwidget"; action = "tier2_disable_only" },
    @{ pkg = "com.qualcomm.qti.devicestatisticsservice"; action = "tier2_disable_only" },
    @{ pkg = "com.vivo.appstore"; action = "tier3_choke_plus_applinks" },
    @{ pkg = "com.bbk.appstore"; action = "tier3_choke_plus_applinks" },
    @{ pkg = "com.iqoo.website"; action = "tier3_choke_plus_applinks" },
    @{ pkg = "com.vivo.pushservice"; action = "tier3_choke_no_fgs_loop" },
    @{ pkg = "com.bbk.iqoo.logsystem"; action = "tier3_choke_plus_telemetry" },
    @{ pkg = "com.vivo.cardstore"; action = "tier3_choke_plus_applinks" },
    @{ pkg = "com.bbk.cloud"; action = "tier3_choke" },
    @{ pkg = "com.vivo.upnpserver"; action = "tier3_choke" },
    @{ pkg = "com.vivo.floatingball"; action = "tier3_choke" },
    @{ pkg = "com.vivo.ai.agent"; action = "tier3_choke" },
    @{ pkg = "com.vivo.gallery.aiservice"; action = "light_choke_only" }
)

function Test-PkgPresent($pkg) {
    $p = (& adb @adbArgs shell pm path $pkg 2>$null | Out-String).Trim()
    return ($p -match "^package:")
}

function Choke-Pkg($pkg, $action) {
    $ops = @("RUN_IN_BACKGROUND","RUN_ANY_IN_BACKGROUND","WAKE_LOCK","SCHEDULE_EXACT_ALARM","POST_NOTIFICATION","TOAST_WINDOW")
    if ($action -in @("tier3_choke","tier3_choke_plus_applinks")) { $ops += "SYSTEM_ALERT_WINDOW" }
    if ($action -eq "light_choke_only") { $ops = @("RUN_ANY_IN_BACKGROUND","WAKE_LOCK") }
    foreach ($op in $ops) { & adb @adbArgs shell cmd appops set $pkg $op ignore 2>$null }
    if ($action -eq "tier3_choke_plus_applinks") {
        & adb @adbArgs shell pm set-app-links-allowed --user 0 --package $pkg false 2>$null
        & adb @adbArgs shell pm set-app-links --package $pkg 0 all 2>$null
    }
    if ($action -eq "tier3_choke_plus_telemetry") {
        & adb @adbArgs shell cmd appops set $pkg GET_USAGE_STATS ignore 2>$null
        & adb @adbArgs shell cmd appops set $pkg READ_DEVICE_IDENTIFIERS ignore 2>$null
    }
    & adb @adbArgs shell am set-standby-bucket $pkg restricted 2>$null
    if ($action -ne "light_choke_only") {
        & adb @adbArgs shell am make-uid-idle --user 0 $pkg 2>$null
        & adb @adbArgs shell am force-stop $pkg 2>$null
        & adb @adbArgs shell cmd jobscheduler cancel $pkg 2>$null
    }
}

foreach ($t in $targets) {
    $p = $t.pkg; $a = $t.action
    if (-not (Test-PkgPresent $p)) {
        Write-Host "[SKIP] $p (not installed on ROM)"
        continue
    }
    if ($a -like "tier3*" -or $a -eq "light_choke_only") {
        Choke-Pkg $p $a
        Write-Host "[CHOKED] $p"
    } elseif ($a -eq "tier2_disable_only") {
        $d = (& adb @adbArgs shell pm disable-user --user 0 $p 2>&1 | Out-String)
        if ($d -match "disabled") { & adb @adbArgs shell am force-stop $p 2>$null; Write-Host "[DISABLED] $p" }
        else { Choke-Pkg $p "tier3_choke"; Write-Host "[CHOKED] $p" }
    } else {
        $u = (& adb @adbArgs shell pm uninstall -k --user 0 $p 2>&1 | Out-String)
        if ($u -match "Success") { Write-Host "[UNINSTALLED] $p" }
        else {
            $d = (& adb @adbArgs shell pm disable-user --user 0 $p 2>&1 | Out-String)
            if ($d -match "disabled") {
                & adb @adbArgs shell pm suspend --user 0 $p 2>$null
                & adb @adbArgs shell am force-stop $p 2>$null
                Write-Host "[DISABLED] $p"
            } else {
                Choke-Pkg $p "tier3_choke"
                Write-Host "[CHOKED] $p"
            }
        }
    }
}

& adb @adbArgs shell device_config put activity_manager_native_boot use_freezer true
& adb @adbArgs shell settings put global cached_apps_freezer enabled
& adb @adbArgs shell settings put global ble_scan_always_enabled 0
& adb @adbArgs shell settings put global wifi_scan_always_enabled 0
& adb @adbArgs shell settings put global send_action_app_error 0
& adb @adbArgs shell settings put global network_improve_plan 0
& adb @adbArgs shell settings put global nip_agree 0
& adb @adbArgs shell settings put global window_animation_scale 0.5
& adb @adbArgs shell settings put global transition_animation_scale 0.5
& adb @adbArgs shell settings put global animator_duration_scale 0.5
& adb @adbArgs shell pm trim-caches 128G
Write-Host "Done! Reboot recommended."
