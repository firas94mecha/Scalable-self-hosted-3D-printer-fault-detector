// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

"use strict";

// Poll the read-only APIs. ROS access remains entirely on the Flask server.
const POLL_INTERVAL_MS = 5000;
const CAMERA_FRESH_MS = 15000; // Matches the server freshness threshold.
const FAULT_NAMES = ["spaghetti", "runout", "tangle", "stuck"];
const monitors = new Map();
let csrfToken = null;
let polling = false;
let timer = null;
let signedOut = false;
let runtimeGeneration = null;
let runtimeState = null;

const byId = (id) => document.getElementById(id);
const urlForMonitor = (id, suffix) => `/api/v1/monitors/${encodeURIComponent(id)}/${suffix}`;

async function requestJSON(url, options = {}) {
  const response = await fetch(url, {
    credentials: "same-origin",
    cache: "no-store",
    ...options,
  });
  if (response.status === 401) {
    signedOut = true;
    window.location.assign("/login");
    throw new Error("Session expired");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(data?.error || data?.status || data?.message || `HTTP ${response.status}`);
  }
  return data;
}

function putText(root, selector, text) {
  const element = root.querySelector(selector);
  if (element) element.textContent = text;
}

function setBadge(root, selector, label, tone = "unknown") {
  const element = root.querySelector(selector);
  if (!element) return;
  element.dataset.tone = tone;
  const content = element.querySelector("span");
  if (content) content.textContent = label;
  else element.textContent = label;
}

function showFeedback(state, text, kind = "info") {
  const element = state.element.querySelector(".action-feedback");
  element.textContent = text;
  element.dataset.kind = kind;
}

function formatSeconds(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return "Unknown age";
  const seconds = Math.max(0, Math.floor(value));
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ${seconds % 60}s ago`;
  return `${Math.floor(seconds / 3600)}h ago`;
}

function anyActive(record) {
  return FAULT_NAMES.some((key) => record?.[key] === true);
}

function activeCount(record) {
  return FAULT_NAMES.filter((key) => record?.[key] === true).length;
}

function completeSignals(record) {
  return !!record && FAULT_NAMES.every(key => typeof record[key] === "boolean");
}

function updateSignals(state, group, record, acknowledged = false, inactive = false) {
  for (const element of state.element.querySelectorAll(`[data-group="${group}"] .signal`)) {
    const key = element.dataset.key;
    const active = record?.[key];
    const status = typeof active !== "boolean" ? "unknown" :
      active ? (acknowledged ? "acknowledged" : "active") : "clear";
    element.dataset.state = status;
    putText(element, ".signal-value", inactive ? "Not monitoring" :
      ({unknown:"Unknown", active:"Active", acknowledged:"Acknowledged", clear:group === "alarms" ? "Inactive" : "Clear"})[status]);
  }
}

function renderMonitoring(state) {
  const result = state.live.monitoring;
  const warning = state.element.querySelector('[data-role="control-warning"]');
  if (warning) {
    const active = !result.error && result.data?.active === true;
    const degraded = active && !printerControlVerified(state);
    const monitorOnly = active && !state.hasController;
    const simulated = active && state.backend === "mock";
    warning.hidden = !(degraded || monitorOnly || simulated);
    const paused = !state.live.printer.error && state.live.printer.data?.known === true &&
      state.live.printer.data.connection_status === "connected" && state.live.printer.data.status === "paused";
    warning.textContent = degraded ? (paused ? "Printer reports Paused. Automatic printer control is currently unverified or restricted. Check the printer manually before resuming; never leave it unattended." : "Automatic printer control is unavailable or unverified. Check the printer manually; never leave it unattended.") :
      simulated ? "Simulated printer control only. No physical printer is protected by this controller." :
      monitorOnly ? "Monitoring only. No automatic printer pause or resume is configured." : "";
  }
  if (result.error) {
    setBadge(state.element, '[data-role="monitoring-status"]', "Unavailable", "error");
    return;
  }

  const data = result.data;
  if (!data || typeof data.active !== "boolean") {
    setBadge(state.element, '[data-role="monitoring-status"]', "Unknown", "unknown");
    return;
  }

  const controlUnavailable = data.active && !printerControlVerified(state);
  setBadge(
    state.element,
    '[data-role="monitoring-status"]',
    controlUnavailable ? "MONITORING ACTIVE · CONTROL UNVERIFIED" :
      data.active ? (state.backend === "mock" ? "MONITORING ACTIVE · SIMULATED" : !state.hasController ? "MONITORING ACTIVE · MONITOR ONLY" : "MONITORING ACTIVE") : "MONITORING STOPPED",
    data.active && !controlUnavailable ? "ok" : "warn"
  );
}

function renderDevice(state) {
  const result = state.live.device;
  if (!state.deviceId) {
    setBadge(state.element, '[data-role="device-status"]', "No device mapped", "unknown");
    return;
  }
  if (result.error) {
    setBadge(state.element, '[data-role="device-status"]', "Status unavailable", "error");
    return;
  }
  const data = result.data;
  if (!data || data.known !== true) {
    setBadge(state.element, '[data-role="device-status"]', "Device status unknown", "unknown");
    return;
  }
  const values = {
    receiving: ["Device connected", "ok"],
    polling: ["Device connected", "ok"],
    stale: ["Device disconnected", "warn"],
    never_seen: ["Not yet connected", "unknown"],
  };
  const [label, tone] = values[data.status] || [data.status || "Unknown", "unknown"];
  setBadge(state.element, '[data-role="device-status"]', label, tone);
}

// Do not display a clear stuck signal if this session lacks verified protection.
function stuckProtectionView(monitoring, faults) {
  if (faults?.stuck === true) return {label:"Fault active", tone:"error", signal:"active", note:"Stuck fault detected. Check the printer before resetting or resuming."};
  if (monitoring.error || typeof monitoring.data?.active !== "boolean") return {label:"Unavailable", tone:"unknown", signal:"unknown", note:"Stuck protection status could not be verified."};
  if (!monitoring.data.active) return {label:"Disabled", tone:"muted", signal:"unknown", note:"Start monitoring to enable filament detection."};
  const p = monitoring.data.stuck_detection;
  if (!p || !["WAITING_FOR_EXTRUSION", "ARMED"].includes(p.state)) return {label:"Unavailable", tone:"warn", signal:"unknown", note:"Waiting for verified protection status for this monitoring session."};
  const waiting = p.state === "WAITING_FOR_EXTRUSION";
  const warning = waiting && p.preparation_timeout_reached === true;
  if (p.telemetry_available !== true) {
    const reason = ({pulse_counter_unavailable:"Update ESP32 firmware to enable stuck detection.", stale_telemetry:"Filament telemetry is stale.", invalid_pulse_measurement:"Filament pulse measurement is invalid.", waiting_for_telemetry:"Waiting for fresh filament telemetry."})[p.reason] || "Fresh filament pulse data is unavailable.";
    return {label:warning ? "Initial movement not detected" : "Unavailable", tone:"warn", signal:"unknown", note:reason + (warning ? " Preparation timeout exceeded; stuck detection is not armed. Check extrusion." : " Stuck protection is unavailable.")};
  }
  if (waiting) return {label:warning ? "Initial movement not detected" : "Waiting for extrusion", tone:"warn", signal:"unknown", note:warning ? "Preparation timeout exceeded. Stuck detection is not armed. Check printer preparation and extrusion." : "Stuck detection will arm after new filament movement is observed."};
  return {label:"Armed", tone:"ok", signal:"clear", note:"Filament stall and printer movement are checked using the configured motion timeout."};
}

function renderStuckProtection(state, faults) {
  const view = stuckProtectionView(state.live.monitoring, faults);
  setBadge(state.element, '[data-role="stuck-protection"]', view.label, view.tone);
  putText(state.element, '[data-role="stuck-protection-note"]', view.note);
  // Preserve actual faults and unknown fault-query results. Never infer clear from arming alone.
  if (faults?.stuck === false && state.live.monitoring.data?.active === true && view.signal !== "clear") {
    const signal = state.element.querySelector('[data-group="faults"] [data-key="stuck"]');
    if (signal) { signal.dataset.state = "unknown"; putText(signal, ".signal-value", view.label); }
  }
  return view;
}

function renderFaults(state) {
  const result = state.live.faults;
  if (result.error) {
    setBadge(state.element, '[data-role="fault-summary"]', "Unavailable", "error");
    updateSignals(state, "faults", null);
    renderStuckProtection(state, null);
    return;
  }
  const data = result.data?.faults;
  if (!data || !FAULT_NAMES.every(key => typeof data[key] === "boolean")) {
    setBadge(state.element, '[data-role="fault-summary"]', "Unavailable", "error");
    updateSignals(state, "faults", null); renderStuckProtection(state, null); return;
  }
  const count = activeCount(data);
  if (!count && state.live.monitoring.data?.active !== true) {
    setBadge(state.element, '[data-role="fault-summary"]', state.live.monitoring.data?.active === false && !state.live.monitoring.error ? "Monitoring inactive" : "Session unknown", "muted");
    updateSignals(state, "faults", null, false, state.live.monitoring.data?.active === false && !state.live.monitoring.error);
    renderStuckProtection(state, data); return;
  }
  updateSignals(state, "faults", data);
  const protection = renderStuckProtection(state, data);
  const limited = protection.signal !== "clear";
  setBadge(state.element, '[data-role="fault-summary"]', count ? `${count} ACTIVE` : limited ? "LIMITED PROTECTION" : "CLEAR", count ? "error" : limited ? "warn" : "ok");
}

function renderAlarms(state) {
  const result = state.live.alarms;
  if (result.error) {
    setBadge(state.element, '[data-role="alarm-summary"]', "Unavailable", "error");
    updateSignals(state, "alarms", null);
    return;
  }
  const data = result.data;
  if (data?.known !== true || !completeSignals(data.alarms) || typeof data.acknowledged !== "boolean") {
    setBadge(state.element, '[data-role="alarm-summary"]', "Unavailable", "unknown");
    updateSignals(state, "alarms", null);
    return;
  }
  updateSignals(state, "alarms", data.alarms, data.acknowledged);
  if (!anyActive(data.alarms)) setBadge(state.element, '[data-role="alarm-summary"]', "No active alarms", "muted");
  else if (data.acknowledged) setBadge(state.element, '[data-role="alarm-summary"]', "Acknowledged", "warn");
  else setBadge(state.element, '[data-role="alarm-summary"]', "Action needed", "warn");
}

function renderPrinter(state) {
  if (!state.hasController) {
    setBadge(state.element, '[data-role="printer-badge"]', state.printerId ? "Control disabled" : "Monitor only", "muted");
    putText(state.element, '[data-role="printer-operation"]', "Not applicable");
    putText(state.element, '[data-role="printer-connection"]', "Not applicable");
    putText(state.element, '[data-role="printer-message"]', state.printerId
      ? "No printer controller is configured for this association."
      : "Camera and fault detection remain available without a printer controller.");
    return;
  }
  const result = state.live.printer;
  if (result.error) {
    const timedOut = /timed out|timeout/i.test(result.error);
    const last = state.lastPrinterObservation;
    const history = last && performance.now() - last.at < 15000
      ? ` Last reported: ${last.operation} (${formatSeconds((performance.now() - last.at) / 1000)}); not current.` : "";
    setBadge(state.element, '[data-role="printer-badge"]', timedOut ? "Status not responding" : "Unavailable", timedOut ? "warn" : "error");
    putText(state.element, '[data-role="printer-operation"]', "Unknown");
    putText(state.element, '[data-role="printer-connection"]', "Unverified");
    putText(state.element, '[data-role="printer-message"]', (timedOut ? (anyActive(state.live.faults.data?.faults) ? "Waiting for printer status; pause is not yet verified by this update. " : "Waiting for a fresh printer status response. ") : "") + result.error + history);
    return;
  }
  const data = result.data;
  const connected = data?.connection_status === "connected";
  const simulated = state.backend === "mock";
  const connection = {connected: "Connected", connecting: "Connecting", disconnected: "Disconnected"}[data?.connection_status] || "Unknown";
  const operation = {idle:"Idle", printing:"Printing", paused:"Paused", finished:"Finished", unknown:"Unknown", error:"Error"}[data?.status] || "Unknown";
  if (connected && data?.known === true && operation !== "Unknown") {
    state.lastPrinterObservation = {operation, at: performance.now()};
  } else {
    state.lastPrinterObservation = null;
  }
  putText(state.element, '[data-role="printer-operation"]', connected && data?.known === true ? operation : "Unknown");
  putText(state.element, '[data-role="printer-connection"]', simulated ? `Simulated · ${connection}` : connection);
  putText(state.element, '[data-role="printer-message"]', (simulated ? "Mock controller — no physical printer control. " : "") + (data?.message || ""));
  const warning = /protection unavailable|cannot be verified|not ready|not confirmed|interrupted/i.test(data?.message || "");
  setBadge(state.element, '[data-role="printer-badge"]',
    simulated ? "Simulated" : !data ? "State unknown" : !connected ? connection :
      warning ? (data.known === true && data.status === "paused" ? "Paused · control restricted" : "Check protection") : data.known === true ? "Control available" : "State unknown",
    simulated ? "muted" : connected && data?.known === true && !warning ? "ok" : "warn");
}

function clearImage(state, title, detail) {
  clearTimeout(state.cameraExpiry);
  state.cameraExpiry = null;
  if (state.imageURL) {
    URL.revokeObjectURL(state.imageURL);
    state.imageURL = null;
  }
  state.imageKey = null;
  state.displayedCamera = null;
  state.cameraDeadline = 0;
  const image = state.element.querySelector(".camera-image");
  image.hidden = true;
  image.removeAttribute("src");
  const placeholder = state.element.querySelector(".camera-placeholder");
  placeholder.hidden = false;
  putText(placeholder, ".camera-placeholder-title", title);
  putText(placeholder, ".camera-placeholder-text", detail);
}

function renderCamera(state) {
  const result = state.live.camera;
  const monitoring = state.live.monitoring;
  if (monitoring.error || typeof monitoring.data?.active !== "boolean") {
    setBadge(state.element, '[data-role="camera-status"]', "Monitoring unavailable", "warn");
    clearImage(state, "Monitoring status unavailable", "Check backend status and device connectivity.");
    putText(state.element, '[data-role="frame-id"]', "Frame —");
    putText(state.element, '[data-role="frame-age"]', "Feed not verified");
    return;
  }
  if (monitoring.data.active === false) {
    setBadge(state.element, '[data-role="camera-status"]', "Monitoring inactive", "muted");
    clearImage(state, "Monitoring has not started", "Start monitoring to receive camera frames.");
    putText(state.element, '[data-role="frame-id"]', "Frame —");
    putText(state.element, '[data-role="frame-age"]', "No active feed");
    return;
  }
  if (result.error) {
    setBadge(state.element, '[data-role="camera-status"]', "Unavailable", "error");
    clearImage(state, "Camera unavailable", result.error);
    putText(state.element, '[data-role="frame-id"]', "Frame —");
    putText(state.element, '[data-role="frame-age"]', "Unable to check image age");
    return;
  }
  const data = result.data;
  if (!data || !["fresh", "stale", "never_seen"].includes(data.status) ||
      (data.status === "fresh" && (!Number.isFinite(data.age_seconds) || data.age_seconds < 0))) {
    setBadge(state.element, '[data-role="camera-status"]', "Feed unknown", "unknown");
    clearImage(state, "Camera status unknown", "No verified image metadata is available.");
    putText(state.element, '[data-role="frame-id"]', "Frame —");
    putText(state.element, '[data-role="frame-age"]', "Age unknown");
    return;
  }
  const displayed = state.imageURL && state.displayedCamera ? state.displayedCamera : data;
  putText(state.element, '[data-role="frame-id"]', displayed.frame_id == null ? "Frame —" : `Frame ${displayed.frame_id}`);
  putText(state.element, '[data-role="frame-age"]', displayed.age_seconds == null ? "No recent frame" : formatSeconds(state.imageURL && Number.isFinite(state.cameraDeadline) ? Math.max(0, (CAMERA_FRESH_MS - state.cameraDeadline + performance.now()) / 1000) : displayed.age_seconds));
  if (data.status === "fresh") {
    if (state.imageURL && (!Number.isFinite(state.cameraDeadline) || performance.now() >= state.cameraDeadline)) {
      expireCamera(state);
    } else if (state.imageError) {
      setBadge(state.element, '[data-role="camera-status"]', "Image unavailable", "warn");
    } else if (!state.imageURL) {
      if (state.cameraPending) {
        setBadge(state.element, '[data-role="camera-status"]', "Loading image", "unknown");
        clearImage(state, "Loading camera", "Retrieving the latest JPEG…");
      } else {
        expireCamera(state);
      }
    } else {
      setBadge(state.element, '[data-role="camera-status"]', "Live frame", "ok");
      state.element.querySelector(".camera-image").hidden = false;
      state.element.querySelector(".camera-placeholder").hidden = true;
      clearTimeout(state.cameraExpiry);
      state.cameraExpiry = setTimeout(() => expireCamera(state), Math.max(0, state.cameraDeadline - performance.now()));
    }
  } else if (data.status === "stale") {
    state.imageError = null;
    setBadge(state.element, '[data-role="camera-status"]', "STALE", "warn");
    clearImage(state, "Camera feed stale", "The last JPEG is too old to display as live.");
  } else {
    state.imageError = null;
    setBadge(state.element, '[data-role="camera-status"]', "NO FRAME", "unknown");
    clearImage(state, "Awaiting image", "No JPEG received for this device yet.");
  }
}

function expireCamera(state) {
  state.cameraDeadline = 0;
  setBadge(state.element, '[data-role="camera-status"]', "Stale", "warn");
  clearImage(state, "Camera feed stale", "No verified fresh frame within the last 15 seconds.");
  putText(state.element, '[data-role="frame-age"]', "Freshness window expired");
  if (monitors.get(state.id) === state) updateSummary();
}

function printerControlVerified(state) {
  const result = state.live.printer;
  const data = result.data;
  return !state.hasController || (!result.error && data?.connection_status === "connected" &&
    data.known === true && !/not ready|protection unavailable|cannot be verified/i.test(data.message || ""));
}

function confirmUnverifiedControl(state) {
  return confirm(`Printer control is unavailable or unverified for ${state.deviceId || state.id}.\n\nFault detection and configured notifications remain available, but automatic pause and resume cannot be relied on. Check the physical printer manually and never leave it unattended.\n\nStart monitoring without verified printer control?`);
}

function renderControls(state) {
  const alarms = state.live.alarms.data;
  const faults = state.live.faults.data?.faults;
  const printer = state.live.printer.data;
  const ackButton = state.element.querySelector('[data-action="acknowledge"]');
  const resetButton = state.element.querySelector('[data-action="reset"]');
  const resumeButton = state.element.querySelector('[data-action="resume"]');
  const startButton = state.element.querySelector('[data-action="start"]');
  const endButton = state.element.querySelector('[data-action="end"]');
  const monitoring = state.live.monitoring;
  const device = state.live.device;
  const known = !monitoring.error && typeof monitoring.data?.active === "boolean";
  // Monitoring permission is not evidence that an ESP32 is actually online.
  // The server reports "polling" when authenticated heartbeats arrive without frames.
  const deviceOnline = state.deviceId !== null &&
    !device.error &&
    device.data?.known === true &&
    ["receiving", "polling"].includes(device.data.status);
  const printerOnline = printerControlVerified(state);
  startButton.disabled = state.busy || !known || monitoring.data.active || !deviceOnline;
  endButton.disabled = state.busy || !known || !monitoring.data.active;
  startButton.title = !known ? "Monitoring status unavailable" :
    monitoring.data.active ? "Monitoring is already active" :
    !deviceOnline ? "Waiting for an ESP32 heartbeat" :
    !printerOnline ? "Start monitoring with a printer control warning" : "Start monitoring";
  ackButton.disabled = state.busy || !(alarms?.known && anyActive(alarms.alarms) && !alarms.acknowledged);
  resetButton.disabled = state.busy || !anyActive(faults);
  resumeButton.hidden = !state.hasController;
  const printerActions = state.element.querySelector(".fd-printer-actions");
  if (printerActions) printerActions.hidden = !state.hasController;
  resumeButton.disabled = state.busy || !state.hasController || !printer?.known || printer.status !== "paused" || printer.connection_status !== "connected" || state.live.printer.error != null;
}

function renderMonitor(state) {
  renderMonitoring(state);
  renderDevice(state);
  renderFaults(state);
  renderAlarms(state);
  renderPrinter(state);
  renderCamera(state);
  renderControls(state);
}

async function readArea(state, key, url) {
  try {
    state.live[key] = { data: await requestJSON(url, {headers:{"X-ROS-Generation":state.generation}}), error: null };
  } catch (error) {
    state.live[key] = { data: null, error: error.message };
  }
}

async function fetchImage(state, key, meta, deadline) {
  let candidateURL = null;
  try {
    const response = await fetch(urlForMonitor(state.id, "image"), {
      credentials: "same-origin", cache: "no-store", headers:{"X-ROS-Generation":state.generation},
    });
    if (response.status === 401) {
      signedOut = true;
      window.location.assign("/login");
      throw new Error("Session expired");
    }
    if (response.status === 204) throw new Error("Frame expired");
    if (!response.ok) throw new Error(`Image request returned HTTP ${response.status}`);
    if (!(response.headers.get("Content-Type") || "").includes("image/jpeg")) {
      throw new Error("Camera endpoint did not return a JPEG");
    }
    const blob = await response.blob();
    if (blob.size === 0) throw new Error("Empty JPEG response");
    if (monitors.get(state.id) !== state || signedOut) return;
    candidateURL = URL.createObjectURL(blob);
    // Decode off-screen. Do not clear, hide or extend the deadline of the old image.
    const candidate = new Image();
    candidate.src = candidateURL;
    await candidate.decode();
    if (monitors.get(state.id) !== state || signedOut) return;
    if (performance.now() >= deadline) {
      expireCamera(state);
      return;
    }
    const monitoring = state.live.monitoring;
    if (monitoring.error || monitoring.data?.active !== true) return;
    const previousURL = state.imageURL;
    const image = state.element.querySelector(".camera-image");
    candidate.className = image.className;
    candidate.alt = image.alt;
    candidate.hidden = false;
    image.replaceWith(candidate);
    state.imageURL = candidateURL;
    candidateURL = null; // ownership transferred to displayed frame
    state.imageKey = key;
    state.displayedCamera = meta;
    state.cameraDeadline = deadline;
    state.imageError = null;
    if (previousURL) URL.revokeObjectURL(previousURL);
    // Start the new expiry timer immediately, not after unrelated ROS reads.
    renderCamera(state);
  } catch (error) {
    if (monitors.get(state.id) !== state) return;
    state.imageError = error.message;
    clearImage(state, "Image unavailable", error.message);
    setBadge(state.element, '[data-role="camera-status"]', "Unavailable", "error");
  } finally {
    if (candidateURL) URL.revokeObjectURL(candidateURL);
  }
}

async function refreshCamera(state) {
  const requestedAt = performance.now();
  await readArea(state, "camera", urlForMonitor(state.id, "image/metadata"));
  if (monitors.get(state.id) !== state) return;
  const meta = state.live.camera.data;
  if (meta?.status === "fresh" && Number.isFinite(meta.age_seconds) && meta.age_seconds >= 0) {
    const deadline = requestedAt + CAMERA_FRESH_MS - meta.age_seconds * 1000;
    const key = `${meta.received_at}:${meta.frame_id}`;
    if (state.imageKey !== key || !state.imageURL) {
      if (performance.now() >= deadline) { expireCamera(state); return; }
      state.cameraPending = true;
      state.imageError = null;
      if (!state.imageURL) {
        setBadge(state.element, '[data-role="camera-status"]', "Loading image", "unknown");
        clearImage(state, "Loading camera", "Retrieving the latest JPEG…");
      }
      try { await fetchImage(state, key, meta, deadline); }
      finally { state.cameraPending = false; }
    } else {
      state.cameraDeadline = Math.min(state.cameraDeadline, deadline);
      renderCamera(state);
    }
  } else {
    renderCamera(state);
  }
}

async function refreshMonitor(state) {
  if (state.refreshing) await state.refreshing;
  if (monitors.get(state.id) !== state) return;
  // Waiters may have resumed together; join a newly started refresh if present.
  if (state.refreshing) return state.refreshing;
  state.refreshing = readMonitor(state);
  try { await state.refreshing; } finally { state.refreshing = null; }
}

async function readMonitor(state) {
  const work = [
    (async () => {
      await readArea(state, "monitoring", urlForMonitor(state.id, "monitoring/status"));
      if (monitors.get(state.id) !== state) return;
      if (state.live.monitoring.error || state.live.monitoring.data?.active !== true) {
        renderCamera(state);
      } else {
        await refreshCamera(state);
      }
    })(),
    readArea(state, "faults", urlForMonitor(state.id, "faults")),
    readArea(state, "alarms", urlForMonitor(state.id, "alarms")),
  ];
  if (state.deviceId) {
    work.push(readArea(state, "device", `/api/v1/devices/${encodeURIComponent(state.deviceId)}/status`));
  }
  if (state.hasController) {
    work.push(readArea(state, "printer", urlForMonitor(state.id, "printer/status")));
  }
  await Promise.all(work);
  if (monitors.get(state.id) === state) renderMonitor(state);
}

function updateSummary() {
  const all = [...monitors.values()];
  byId("metric-monitors").textContent = runtimeGeneration ? String(all.length) : runtimeState === "stopped" ? "0" : "—";
  const count = (values) => {
    if (!runtimeGeneration) return "—";
    const known = values.filter(value => value !== null);
    const total = known.reduce((sum, value) => sum + value, 0);
    return known.length === values.length ? String(total) : total ? `≥${total}` : "—";
  };
  byId("metric-cameras").textContent = count(all.map(state => {
    const monitoring = state.live.monitoring;
    if (monitoring.error || typeof monitoring.data?.active !== "boolean") return null;
    if (!monitoring.data.active) return 0;
    const camera = state.live.camera;
    if (camera.error || !camera.data) return null;
    if (["stale", "never_seen"].includes(camera.data.status)) return 0;
    if (camera.data.status !== "fresh" || !Number.isFinite(camera.data.age_seconds) || camera.data.age_seconds < 0 || !Number.isFinite(state.cameraDeadline)) return null;
    if (performance.now() >= state.cameraDeadline) return 0;
    return state.imageURL && !state.imageError ? 1 : null;
  }));
  byId("metric-faults").textContent = count(all.map(state => !state.live.faults.error && completeSignals(state.live.faults.data?.faults) ? activeCount(state.live.faults.data.faults) : null));
  byId("metric-alarms").textContent = count(all.map(state => {
    const alarm = state.live.alarms.data;
    return !state.live.alarms.error && alarm?.known === true && completeSignals(alarm.alarms) && typeof alarm.acknowledged === "boolean" ? Number(anyActive(alarm.alarms) && !alarm.acknowledged) : null;
  }));
}

async function refreshAll() {
  if (polling || signedOut) return;
  polling = true;
  byId("refresh-button").disabled = true;
  setBadge(document, "#poll-indicator", "Updating", "unknown");
  try {
    await syncRuntime();
    if (!runtimeGeneration) {
      updateSummary();
      const labels = {stopped:"Backend stopped",starting:"Backend starting",stopping:"Backend stopping",restarting:"Backend restarting",failed:"Backend failed",external:"External backend"};
      setBadge(document, "#poll-indicator", labels[runtimeState] || "Backend unavailable", "warn");
      byId("last-update").textContent = "Live monitoring unavailable";
      return;
    }
    await Promise.all([...monitors.values()].map(refreshMonitor));
    updateSummary();
    const updatedAt = new Date();
    byId("last-update").textContent = `Updated ${updatedAt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}`;
    const anyError = [...monitors.values()].some((state) =>
      Object.values(state.live).some((result) => result.error));
    setBadge(document, "#poll-indicator", anyError ? "Partial data" : "Live updates", anyError ? "error" : "ok");
    byId("dashboard-message").textContent = anyError
      ? "Some monitoring services are unavailable. Available data is shown below."
      : monitors.size ? "" : "No applied devices. Register a device in Configuration, then apply it from the Dashboard.";
    byId("dashboard-message").dataset.kind = anyError ? "error" : "info";
  } catch (error) {
    runtimeState = null;
    clearRuntime();
    updateSummary();
    byId("dashboard-message").textContent = error.message;
    setBadge(document, "#poll-indicator", "Unavailable", "error");
  } finally {
    polling = false;
    byId("refresh-button").disabled = false;
    clearTimeout(timer);
    if (!signedOut) timer = setTimeout(refreshAll, POLL_INTERVAL_MS);
  }
}

async function performAction(state, action) {
  if (state.busy || signedOut || state.generation !== runtimeGeneration) return;
  const id = state.id;
  const display = state.deviceId || "this device";
  if (action === "reset") {
    if (!confirm(`Reset detected faults for ${display}?\n\nThis will not fix the underlying fault or resume the printer. A persistent fault may immediately reappear.`)) return;
  } else if (action === "resume") {
    if (!state.hasController) return;
    if (!confirm(`Request printer resume for ${display} (${state.printerId})?\n\nOnly resume after checking that the printer is safe. If a fault persists, the detector may pause it again. Acceptance is not confirmation of physical motion.`)) return;
  } else if (action === "end") {
    if (!confirm(`End monitoring for ${display}?\n\nThe receiver will stop accepting new frames and request a fault reset. Active alarms will be cleared when the reset completes. This does not cancel or resume the printer.`)) return;
  }
  const endpoints = {
    start: "monitoring/start",
    end: "monitoring/end",
    acknowledge: "alarms/acknowledge",
    reset: "faults/reset",
    resume: "printer/resume",
  };
  const labels = {
    start: "Starting monitoring",
    end: "Ending monitoring",
    acknowledge: "Acknowledging alarm",
    reset: "Resetting faults",
    resume: "Requesting resume",
  };
  if (!(action in endpoints)) return;
  let allowWithoutControl = false;
  // The status endpoint is the source of truth: don't send commands while it is unavailable.
  if (action === "start") {
    if (state.live.monitoring.error || state.live.monitoring.data?.active !== false) return;
    const device = state.live.device;
    if (state.deviceId === null || device.error || device.data?.known !== true ||
        !["receiving", "polling"].includes(device.data.status)) return;
    if (!printerControlVerified(state)) {
      if (!confirmUnverifiedControl(state)) return;
      allowWithoutControl = true;
    }
  }
  if (action === "end" && (state.live.monitoring.error || state.live.monitoring.data?.active !== true)) return;
  state.busy = true;
  renderControls(state);
  showFeedback(state, `${labels[action]}…`);
  try {
    if (!csrfToken) csrfToken = (await requestJSON("/csrf-token")).csrf_token;
    const send = (confirmed) => requestJSON(urlForMonitor(id, endpoints[action]), {
      method: "POST",
      headers: { "X-CSRF-Token": csrfToken, "X-ROS-Generation": state.generation,
        ...(confirmed ? {"Content-Type": "application/json"} : {}) },
      ...(confirmed ? {body: JSON.stringify({allow_without_printer_control: true})} : {}),
    });
    let result;
    try {
      result = await send(allowWithoutControl);
    } catch (error) {
      // The receiver may know the printer is unavailable before the next UI poll.
      // Only retry the explicit rejection, never an ambiguous timeout or failure.
      if (action !== "start" || allowWithoutControl ||
          error.message !== "Printer control unavailable; confirm monitoring without printer control") throw error;
      if (signedOut || state.generation !== runtimeGeneration || !confirmUnverifiedControl(state)) return;
      allowWithoutControl = true;
      result = await send(true);
    }
    const text = result.message || result.outcome || "Request completed";
    showFeedback(state, action === "resume" ? `${text} · Check printer status for confirmation.` : text,
      action === "start" && allowWithoutControl ? "info" : "success");
  } catch (error) {
    showFeedback(state, error.message, "error");
  } finally {
    state.busy = false;
    if (monitors.get(state.id) === state) { await refreshMonitor(state); updateSummary(); }
  }
}

function createMonitor(id, monitorConfig, devices, printers) {
  const element = byId("monitor-card-template").content.firstElementChild.cloneNode(true);
  const deviceId = Object.entries(devices).find(([, value]) => value?.monitor_id === id)?.[0] || null;
  const printerId = monitorConfig?.printer_id || null;
  const backend = printerId ? (printers[printerId]?.backend || "unknown") : null;
  const hasController = !!printerId && !["none", "unknown"].includes(backend);
  const state = {
    id, element, deviceId, printerId, backend, hasController, generation: runtimeGeneration,
    live: { device: { data: null, error: null }, monitoring: { data: null, error: null }, faults: { data: null, error: null },
            alarms: { data: null, error: null }, camera: { data: null, error: null },
            printer: { data: null, error: null } },
    busy: false, imageURL: null, imageKey: null, imageError: null, cameraDeadline: 0, cameraExpiry: null, cameraPending: false, displayedCamera: null, lastPrinterObservation: null, refreshing: null,
  };
  putText(element, ".monitor-title", deviceId || "Unknown device");
  element.setAttribute("aria-label", `Monitoring device ${deviceId || "Unknown device"}`);
  putText(element, ".device-name", printerId ? `Printer: ${printerId}` : "Monitoring only · no printer associated");
  putText(element, ".backend-chip", ({marlin:"Marlin controller", mock:"Mock controller · simulated", none:"Control disabled"})[backend] || (printerId ? "Controller unknown" : "Monitor only"));
  putText(element, ".printer-label", printerId || "No printer associated");
  element.querySelector(".camera-image").alt = `Latest camera frame from ${deviceId || "device"}`;
  for (const button of element.querySelectorAll("[data-action]")) {
    button.setAttribute("aria-label", `${button.textContent.trim()} — ${deviceId || "Unknown device"}`);
    button.addEventListener("click", () => performAction(state, button.dataset.action));
  }
  monitors.set(id, state);
  return element;
}

function clearRuntime() {
  for (const state of monitors.values()) { clearTimeout(state.cameraExpiry); if (state.imageURL) URL.revokeObjectURL(state.imageURL); }
  monitors.clear(); runtimeGeneration = null;
  byId("monitor-grid").replaceChildren(); byId("monitor-count").textContent = runtimeState === "stopped" ? "0" : "—";
}
async function syncRuntime() {
  const runtime = await requestJSON("/api/v1/runtime/config");
  runtimeState = runtime.state;
  if (!runtime.config || !runtime.generation) {
    clearRuntime();
    byId("dashboard-message").textContent = `${runtime.message || "Backend not ready"}`.replace(/[.]+$/, "") + ". Use the backend controls above.";
    return;
  }
  if (runtimeGeneration === runtime.generation) return;
  clearRuntime(); runtimeGeneration = runtime.generation;
  const config = runtime.config;
  const ids = Object.keys(config.monitors).sort();
  byId("monitor-count").textContent = String(ids.length);
  for (const id of ids) byId("monitor-grid").appendChild(createMonitor(id, config.monitors[id], config.devices, config.printers));
}
async function initialize() {
  byId("refresh-button").addEventListener("click", refreshAll);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && !polling) {
      clearTimeout(timer);
      refreshAll();
    }
  });
  window.addEventListener("pagehide", () => {
    clearTimeout(timer);
    for (const state of monitors.values()) { clearTimeout(state.cameraExpiry); if (state.imageURL) URL.revokeObjectURL(state.imageURL); }
  });
  try {
    csrfToken = (await requestJSON("/csrf-token")).csrf_token;
    await refreshAll();
  } catch (error) {
    byId("dashboard-message").textContent = `Unable to load dashboard: ${error.message}`;
    byId("dashboard-message").dataset.kind = "error";
    setBadge(document, "#poll-indicator", "Unavailable", "error");
  }
}

initialize();
