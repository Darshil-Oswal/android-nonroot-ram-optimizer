const state = {
  serial: null,
  csrfToken: "",
  packages: [],
  selected: new Set(),
  preset: "balanced",
  busy: false,
};

const els = {
  deviceSelect: document.getElementById("deviceSelect"),
  connBadge: document.getElementById("connBadge"),
  devModel: document.getElementById("devModel"),
  devOs: document.getElementById("devOs"),
  freeRam: document.getElementById("freeRam"),
  freeRamMeta: document.getElementById("freeRamMeta"),
  swapUsed: document.getElementById("swapUsed"),
  swapMeta: document.getElementById("swapMeta"),
  freezerState: document.getElementById("freezerState"),
  dnsState: document.getElementById("dnsState"),
  deltaBanner: document.getElementById("deltaBanner"),
  deltaText: document.getElementById("deltaText"),
  pkgBody: document.getElementById("pkgBody"),
  searchBox: document.getElementById("searchBox"),
  tierFilter: document.getElementById("tierFilter"),
  selectAll: document.getElementById("selectAll"),
  logBox: document.getElementById("logBox"),
  snapshotList: document.getElementById("snapshotList"),
  dlShizuku: document.getElementById("dlShizuku"),
  dlPs1: document.getElementById("dlPs1"),
  refreshBtn: document.getElementById("refreshBtn"),
  rebootBtn: document.getElementById("rebootBtn"),
  runSelectedBtn: document.getElementById("runSelectedBtn"),
  runPresetBtn: document.getElementById("runPresetBtn"),
  optAssist: document.getElementById("optAssist"),
};

function appendLog(line) {
  const lines = els.logBox.textContent.split("\n");
  lines.push(line);
  if (lines.length > 400) {
    lines.splice(0, lines.length - 400);
  }
  els.logBox.textContent = lines.join("\n");
  els.logBox.scrollTop = els.logBox.scrollHeight;
}

function setBusy(busy) {
  state.busy = busy;
  els.runSelectedBtn.disabled = busy;
  els.runPresetBtn.disabled = busy;
  els.rebootBtn.disabled = busy;
  els.refreshBtn.disabled = busy;
  document.querySelectorAll(".restore-btn").forEach((b) => {
    b.disabled = busy;
  });
}

function makeBadge(text, cls) {
  const span = document.createElement("span");
  span.className = `badge ${cls}`;
  span.textContent = text;
  return span;
}

function tierBadgeEl(tier) {
  if (tier === "SAFE") return makeBadge("SAFE", "badge-ok");
  if (tier === "OEM_LOCKED_CHOKE_ONLY") return makeBadge("OEM_LOCKED", "badge-info");
  return makeBadge("CAUTION", "badge-warn");
}

function stateBadgeEl(s) {
  if (s === "enabled") return makeBadge("Enabled", "badge-warn");
  if (s === "disabled") return makeBadge("Disabled", "badge-ok");
  if (s === "uninstalled") return makeBadge("Removed", "badge-ok");
  return makeBadge("Not on ROM", "badge-info");
}

function syncPresetSelection(preset) {
  state.preset = preset;
  state.selected.clear();
  for (const p of state.packages) {
    if ((p.presets || []).includes(preset) && !p.blacklisted) {
      state.selected.add(p.package_name);
    }
  }
  document.querySelectorAll(".preset-pill").forEach((el) => el.classList.remove("active"));
  const checkedRadio = document.querySelector(`input[name="preset"][value="${preset}"]`);
  if (checkedRadio) {
    checkedRadio.checked = true;
    checkedRadio.closest(".preset-pill")?.classList.add("active");
  }
  els.optAssist.checked = preset === "aggressive_4gb";
  els.dlShizuku.href = `/api/export/shizuku?preset=${encodeURIComponent(preset)}&format=sh`;
  els.dlPs1.href = `/api/export/shizuku?preset=${encodeURIComponent(preset)}&format=ps1`;
}

function visiblePackages() {
  const q = els.searchBox.value.trim().toLowerCase();
  const tier = els.tierFilter.value;
  return state.packages.filter((p) => {
    if (tier !== "ALL" && p.safety_tier !== tier) return false;
    if (q && !p.package_name.toLowerCase().includes(q) && !(p.label || "").toLowerCase().includes(q)) {
      return false;
    }
    return true;
  });
}

function syncSelectAllCheckbox(rows) {
  if (!rows.length) {
    els.selectAll.checked = false;
    els.selectAll.indeterminate = false;
    return;
  }
  const checkedCount = rows.filter((p) => state.selected.has(p.package_name)).length;
  els.selectAll.checked = checkedCount === rows.length;
  els.selectAll.indeterminate = checkedCount > 0 && checkedCount < rows.length;
}

function renderPackages() {
  const rows = visiblePackages();
  els.pkgBody.replaceChildren();

  for (const p of rows) {
    const tr = document.createElement("tr");

    const tdChk = document.createElement("td");
    const chk = document.createElement("input");
    chk.type = "checkbox";
    chk.className = "pkg-chk";
    chk.checked = state.selected.has(p.package_name);
    chk.disabled = Boolean(p.blacklisted);
    chk.addEventListener("change", () => {
      if (chk.checked) state.selected.add(p.package_name);
      else state.selected.delete(p.package_name);
      syncSelectAllCheckbox(visiblePackages());
    });
    tdChk.appendChild(chk);

    const tdPkg = document.createElement("td");
    const strong = document.createElement("strong");
    strong.textContent = p.label || p.package_name;
    tdPkg.appendChild(strong);
    if (p.typical_ram_mb != null) {
      tdPkg.appendChild(document.createTextNode(` (${p.typical_ram_mb} MB)`));
    }
    tdPkg.appendChild(document.createElement("br"));
    const code = document.createElement("code");
    code.textContent = p.package_name;
    tdPkg.appendChild(code);

    const tdTier = document.createElement("td");
    tdTier.appendChild(tierBadgeEl(p.safety_tier));

    const tdState = document.createElement("td");
    tdState.appendChild(stateBadgeEl(p.device_state));

    const tdNotes = document.createElement("td");
    tdNotes.className = "muted";
    tdNotes.textContent = p.known_side_effects || "";

    tr.append(tdChk, tdPkg, tdTier, tdState, tdNotes);
    els.pkgBody.appendChild(tr);
  }
  syncSelectAllCheckbox(rows);
}

function renderSnapshots(snaps) {
  els.snapshotList.replaceChildren();
  if (!snaps || snaps.length === 0) {
    const empty = document.createElement("span");
    empty.className = "muted";
    empty.textContent = "No snapshots saved yet.";
    els.snapshotList.appendChild(empty);
    return;
  }

  for (const s of snaps) {
    const item = document.createElement("div");
    item.className = "snap-item";

    const info = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = s.label || "snapshot";
    const sub = document.createElement("div");
    sub.className = "muted";
    sub.textContent = s.filename;
    info.append(title, sub);

    const btn = document.createElement("button");
    btn.className = "btn btn-secondary restore-btn";
    btn.textContent = "Restore";
    btn.disabled = state.busy;
    btn.addEventListener("click", () => rollback(s.filename));

    item.append(info, btn);
    els.snapshotList.appendChild(item);
  }
}

function renderDeviceSelector(devices) {
  els.deviceSelect.replaceChildren();
  if (!devices || devices.length <= 1) {
    els.deviceSelect.classList.add("hidden");
    return;
  }
  for (const d of devices) {
    const opt = document.createElement("option");
    opt.value = d.serial;
    opt.textContent = `${d.model || "Device"} (${d.serial})`;
    if (d.serial === state.serial) opt.selected = true;
    els.deviceSelect.appendChild(opt);
  }
  els.deviceSelect.classList.remove("hidden");
}

function clearDisconnectedUI(msg) {
  state.serial = null;
  state.packages = [];
  state.selected.clear();
  els.connBadge.className = "badge badge-danger";
  els.connBadge.textContent = "No ADB Device";
  els.devModel.textContent = "Disconnected";
  els.devOs.textContent = msg || "Enable USB Debugging and connect device";
  els.freeRam.textContent = "—";
  els.freeRamMeta.textContent = "—";
  els.swapUsed.textContent = "—";
  els.swapMeta.textContent = "—";
  els.freezerState.textContent = "—";
  els.dnsState.textContent = "—";
  renderDeviceSelector([]);
  renderPackages();
}

async function postJson(url, payload) {
  const res = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": state.csrfToken,
    },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `HTTP ${res.status}`);
  }
  return data;
}

async function fetchState() {
  try {
    const query = state.serial ? `?serial=${encodeURIComponent(state.serial)}` : "";
    const res = await fetch(`/api/state${query}`);
    const data = await res.json();
    if (data.csrf_token) state.csrfToken = data.csrf_token;

    if (!data.connected) {
      clearDisconnectedUI(data.error);
      return;
    }

    const p = data.profile || {};
    const d = data.diagnostics || {};
    const firstLoad = state.packages.length === 0;
    state.serial = p.serial;
    state.packages = data.packages || [];

    if (firstLoad) {
      syncPresetSelection(state.preset);
    }
    renderDeviceSelector(data.devices || []);

    els.connBadge.className = "badge badge-ok";
    els.connBadge.textContent = `Connected: ${p.serial}`;
    els.devModel.textContent = `${p.brand || "Vivo/iQOO"} ${p.model || ""}`.trim();
    els.devOs.textContent = `Android ${p.android_version || "?"} • ${p.os_display || "OS"} • Launcher: ${p.active_launcher || "?"}`;

    els.freeRam.textContent = d.free_ram_mb != null ? `${d.free_ram_mb} MB` : "—";
    els.freeRamMeta.textContent = `Active PSS: ${d.used_pss_mb ?? "—"} MB • Linux free: ${d.linux_free_mb ?? "—"} MB`;
    els.swapUsed.textContent = d.swap_total_mb != null ? `${d.swap_used_mb} / ${d.swap_total_mb} MB` : "—";
    els.swapMeta.textContent = `ZRAM phys: ${d.zram_physical_mb ?? "—"} MB`;
    els.freezerState.textContent = d.use_freezer ? "Freezer: ON" : "Freezer: OFF";
    els.dnsState.textContent = `DNS: ${p.private_dns_specifier || p.private_dns_mode || "default"}`;

    renderPackages();
    renderSnapshots(data.snapshots);
  } catch (err) {
    appendLog(`[ERROR] Failed to query backend: ${err.message}`);
  }
}

async function runOptimization(usePresetOnly) {
  if (state.busy) return;
  const payload = {
    serial: state.serial,
    preset: state.preset,
    choke_third_party: document.getElementById("opt3p").checked,
    enable_private_dns: document.getElementById("optDns").checked,
    clear_assistant: els.optAssist.checked,
    trim_caches: document.getElementById("optTrim").checked,
  };
  if (!usePresetOnly) {
    payload.selected_packages = Array.from(state.selected);
    if (payload.selected_packages.length === 0) {
      appendLog("[WARN] Select at least one package or use Run Preset.");
      return;
    }
  }

  setBusy(true);
  appendLog(`[START] Running ${usePresetOnly ? state.preset : `${payload.selected_packages.length} selected`}...`);
  try {
    const out = await postJson("/api/optimize", payload);
    if (out.before && out.after) {
      const df = ((out.after.free_ram_mb ?? 0) - (out.before.free_ram_mb ?? 0)).toFixed(1);
      const ds = ((out.after.swap_used_mb ?? 0) - (out.before.swap_used_mb ?? 0)).toFixed(0);
      els.deltaText.textContent =
        `Free RAM ${df >= 0 ? "+" : ""}${df} MB | Swap ${ds >= 0 ? "+" : ""}${ds} MB | ` +
        `3rd-Party Choked: ${out.third_party_choked_count ?? 0} | DNS: ${out.os_result?.private_dns || "unchanged"}`;
      els.deltaBanner.classList.remove("hidden");
    }
    await fetchState();
  } catch (err) {
    appendLog(`[ERROR] Optimization failed: ${err.message}`);
  } finally {
    setBusy(false);
  }
}

async function rollback(filename) {
  if (state.busy) return;
  if (!window.confirm(`Restore phone state from ${filename}?`)) return;
  setBusy(true);
  appendLog(`[ROLLBACK] Restoring ${filename}...`);
  try {
    await postJson("/api/rollback", { serial: state.serial, filename });
    await fetchState();
  } catch (err) {
    appendLog(`[ERROR] Rollback failed: ${err.message}`);
  } finally {
    setBusy(false);
  }
}

document.querySelectorAll('input[name="preset"]').forEach((r) => {
  r.addEventListener("change", (e) => {
    syncPresetSelection(e.target.value);
    renderPackages();
  });
});

els.deviceSelect.addEventListener("change", () => {
  state.serial = els.deviceSelect.value || null;
  fetchState();
});
els.searchBox.addEventListener("input", renderPackages);
els.tierFilter.addEventListener("change", renderPackages);
els.selectAll.addEventListener("change", (e) => {
  for (const p of visiblePackages()) {
    if (p.blacklisted) continue;
    if (e.target.checked) state.selected.add(p.package_name);
    else state.selected.delete(p.package_name);
  }
  renderPackages();
});
els.refreshBtn.addEventListener("click", fetchState);
els.runSelectedBtn.addEventListener("click", () => runOptimization(false));
els.runPresetBtn.addEventListener("click", () => runOptimization(true));
els.rebootBtn.addEventListener("click", async () => {
  if (state.busy) return;
  if (!window.confirm("Reboot the connected phone now?")) return;
  setBusy(true);
  try {
    await postJson("/api/reboot", { serial: state.serial });
    appendLog("[REBOOT] Phone is rebooting. Wait ~30s and click Refresh.");
  } catch (err) {
    appendLog(`[ERROR] Reboot failed: ${err.message}`);
  } finally {
    setBusy(false);
  }
});

const evtSource = new EventSource("/api/events");
evtSource.onmessage = (e) => appendLog(e.data);
evtSource.onerror = () => appendLog("[INFO] Log stream reconnecting...");

const initialChecked = document.querySelector('input[name="preset"]:checked');
syncPresetSelection(initialChecked ? initialChecked.value : "balanced");
fetchState();
