"use strict";

// This UI edits the saved schema-v2 YAML through the existing authenticated API.
// Changes are not applied to running ROS 2 nodes until restart.

let currentConfig = null;
let csrfToken = null;
let telegramConfigured = false;
let credentialBusy = false;
let credentialStatus = null;
let removalBusy = false;

const $ = (id) => document.getElementById(id);

function message(id, text, kind = "info") {
  const element = $(id);
  element.textContent = text;
  element.dataset.kind = kind;
}

async function api(path, options = {}) {
  const headers = { ...options.headers };
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    headers["X-CSRF-Token"] = csrfToken;
  }

  const response = await fetch(path, {
    ...options,
    headers,
    credentials: "same-origin",
  });

  if (response.status === 401) {
    window.location.assign("/login");
    throw new Error("Session expired. Please sign in again.");
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.message || data.error || data.status || `Request failed (HTTP ${response.status})`);
  }
  return data;
}

function fillSelect(selectId, items, { blankOption = null, defaultFirst = true, labels = {} } = {}) {
  const select = $(selectId);
  const previousValue = select.value;
  select.replaceChildren();

  if (blankOption !== null) {
    select.add(new Option(blankOption, ""));
  }

  for (const name of [...items].sort()) {
    select.add(new Option(labels[name] || name, name));
  }

  if ([...select.options].some((option) => option.value === previousValue)) {
    select.value = previousValue;
  } else if (defaultFirst && items.length > 0) {
    select.value = [...items].sort()[0];
  } else if (blankOption !== null) {
    select.value = "";
  }
}

function deviceLabel(monitorId) {
  return Object.entries(currentConfig?.devices ?? {}).find(([, value]) => value.monitor_id === monitorId)?.[0] || "Unknown device";
}
function selectedMonitor(selectId) {
  const monitorId = $(selectId).value;
  return currentConfig?.monitors?.[monitorId] ?? null;
}

function showAssociation() {
  const monitor = selectedMonitor("association-monitor");
  $("association-printer").value = monitor?.printer_id ?? "";
}

function showAlarms() {
  const alarms = selectedMonitor("alarms-monitor")?.alarms;
  $("alarm-telegram").checked = Boolean(alarms?.telegram);
  $("alarm-buzzer").checked = Boolean(alarms?.buzzer);
  $("alarm-pc").checked = Boolean(alarms?.pc);
}

function showDetection() {
  const detection = selectedMonitor("detection-monitor")?.detection;
  $("spaghetti-confidence").value = detection?.spaghetti?.critical_spaghetti_confidence ?? "";
  $("spaghetti-buffer").value = detection?.spaghetti?.spaghetti_frame_buffer_size ?? "";
  $("spaghetti-count").value = detection?.spaghetti?.critical_spaghetti_count ?? "";
  $("filament-timeout").value = detection?.filament?.filament_motion_timeout_ms ?? "";
}

function renderConfig() {
  const monitorIds = Object.keys(currentConfig.monitors);
  const printerIds = Object.keys(currentConfig.printers);
  fillSelect("remove-device-select", Object.keys(currentConfig.devices));
  fillSelect("remove-printer-select", printerIds);
  const oldSecurityDevice = $("security-device").value;
  fillSelect("security-device", Object.keys(currentConfig.devices));
  if ($("security-device").value !== oldSecurityDevice) hideCredentialToken();

  const deviceLabels = Object.fromEntries(monitorIds.map(id => [id, deviceLabel(id)]));
  for (const id of ["association-monitor", "alarms-monitor", "detection-monitor"]) {
    fillSelect(id, monitorIds, {labels: deviceLabels});
  }
  fillSelect("association-printer", printerIds, {
    blankOption: "No printer — monitoring only",
    defaultFirst: false,
  });

  for (const formId of ["association-form", "alarms-form", "detection-form"]) {
    $(formId).querySelector("button[type=submit]").disabled = monitorIds.length === 0;
  }

  showAssociation();
  showAlarms();
  showDetection();
  renderRemovalDetails();
  message("page-message", `${Object.keys(currentConfig.devices).length} device(s), ${printerIds.length} printer(s) configured.`);
}

async function refreshConfig() {
  const result = await api("/api/v1/config");
  currentConfig = result.config;
  window.dispatchEvent(new Event("fd-config-saved"));
  renderConfig();
  await refreshCredentialStatus();
}

// Load status without receiving the bot token or chat ID.
async function refreshTelegramStatus() {
  try {
    const result = await api("/api/v1/telegram/credentials");
    telegramConfigured = result.configured === true;

    message(
      "telegram-status",
      telegramConfigured
        ? "Telegram credentials are configured."
        : "Telegram credentials are not configured.",
      telegramConfigured ? "success" : "info"
    );
  } catch (error) {
    telegramConfigured = false;
    message("telegram-status", `Cannot check Telegram credentials: ${error.message}`, "error");
  }

  $("telegram-test-button").disabled = !telegramConfigured;
}

// Empty fields mean: keep the currently saved credential.
async function saveTelegramCredentials(event) {
  event.preventDefault();

  const saveButton = $("telegram-save-button");
  const testButton = $("telegram-test-button");
  const tokenInput = $("telegram-bot-token");
  const chatInput = $("telegram-chat-id");

  saveButton.disabled = true;
  testButton.disabled = true;
  message("telegram-message", "Saving credentials…");

  try {
    const result = await api("/api/v1/telegram/credentials", {
      method: "PATCH",
      body: JSON.stringify({
        bot_token: tokenInput.value,
        chat_id: chatInput.value,
      }),
    });

    // Clear submitted credentials after a successful save.
    tokenInput.value = "";
    chatInput.value = "";
    await refreshTelegramStatus();
    window.dispatchEvent(new Event("fd-config-saved"));

    const detail = result.status === "unchanged"
      ? "No credential changes needed."
      : "Telegram credentials saved successfully.";
    const restart = result.restart_required
      ? " Apply saved settings from the Dashboard if Telegram notifications are enabled."
      : "";
    message("telegram-message", detail + restart, "success");
  } catch (error) {
    message("telegram-message", error.message, "error");
  } finally {
    saveButton.disabled = false;
    testButton.disabled = !telegramConfigured;
  }
}

// Do not create another TelegramAlarm: this endpoint sends one direct test message.
async function sendTelegramTest() {
  const testButton = $("telegram-test-button");
  const saveButton = $("telegram-save-button");
  testButton.disabled = true;
  saveButton.disabled = true;
  message("telegram-message", "Sending test notification…");

  try {
    // The existing api() helper attaches CSRF for requests that include a body.
    const result = await api("/api/v1/telegram/test", {
      method: "POST",
      body: JSON.stringify({}),
    });
    message("telegram-message", result.message || "Telegram accepted the test notification.", "success");
  } catch (error) {
    message("telegram-message", error.message, "error");
  } finally {
    testButton.disabled = !telegramConfigured;
    saveButton.disabled = false;
  }
}

async function sendForm(form, feedbackId, path, method, body, description) {
  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  message(feedbackId, "Saving…");

  try {
    const result = await api(path, {
      method,
      body: JSON.stringify(body),
    });
    await refreshConfig();
    const detail = result.status === "unchanged" ? "No changes needed." : `${description} saved.`;
    const restart = result.restart_required ? " Apply saved settings from the Dashboard." : "";
    message(feedbackId, detail + restart, "success");
    return true;
  } catch (error) {
    message(feedbackId, error.message, "error");
    return false;
  } finally {
    // A zero-monitor form remains disabled even after a request has completed.
    const needsMonitor = ["association-form", "alarms-form", "detection-form"].includes(form.id);
    button.disabled = needsMonitor && Object.keys(currentConfig?.monitors ?? {}).length === 0;
  }
}

// Device credential management uses the existing admin session and CSRF token.
// We never store device tokens in localStorage, sessionStorage, or a cookie.
function hideCredentialToken() {
  $("credential-new-token").value = "";
  $("credential-reveal").hidden = true;
  message("credential-copy-message", "");
}

function renderCredentialStatus() {
  const deviceId = $("security-device").value;
  const configured = credentialStatus?.configured === true;
  const revoked = credentialStatus?.revoked === true;
  $("credential-issue").disabled = credentialBusy || !deviceId || configured;
  $("credential-rotate").disabled = credentialBusy || !deviceId || !configured;
  $("credential-revoke").disabled = credentialBusy || !deviceId || !configured || revoked;
  if (!deviceId) {
    message("credential-status", "Register a device to manage credentials.");
  } else if (!credentialStatus) {
    message("credential-status", "Credential status unavailable.", "error");
  } else if (!configured) {
    message("credential-status", `${deviceId}: no credential issued yet.`);
  } else if (revoked) {
    message("credential-status", `${deviceId}: credential revoked — frames are rejected.`, "error");
  } else {
    message("credential-status", `${deviceId}: credential active.`, "success");
  }
}

async function refreshCredentialStatus() {
  const deviceId = $("security-device").value;
  credentialStatus = null;
  if (!deviceId) {
    renderCredentialStatus();
    return;
  }
  try {
    const result = await api(`/api/v1/devices/${encodeURIComponent(deviceId)}/credentials`);
    // Ignore responses for a device that is no longer selected.
    if ($("security-device").value !== deviceId) return;
    credentialStatus = result;
  } catch (error) {
    if ($("security-device").value !== deviceId) return;
    message("credential-message", error.message, "error");
  }
  renderCredentialStatus();
}

async function changeDeviceCredential(action) {
  const deviceId = $("security-device").value;
  if (!deviceId || credentialBusy) return;
  const id = encodeURIComponent(deviceId);
  if (action === "rotate" && !window.confirm(
    `Rotate ${deviceId}'s credential? Its current token stops working immediately, until you provision the replacement.`
  )) return;
  if (action === "revoke" && !window.confirm(
    `Revoke ${deviceId}'s credential? This immediately blocks frames from that ESP32-CAM.`
  )) return;

  const suffix = action === "issue" ? "" : `/${action}`;
  credentialBusy = true;
  hideCredentialToken();
  renderCredentialStatus();
  message("credential-message", `${action === "issue" ? "Issuing" : action === "rotate" ? "Rotating" : "Revoking"} credential…`);
  try {
    const result = await api(`/api/v1/devices/${id}/credentials${suffix}`, {
      method: "POST", body: JSON.stringify({}),
    });
    if (result.token) {
      // A secret exists in DOM only while the one-time reveal panel is open.
      // Never log it or persist it to browser storage.
      $("credential-new-token").value = result.token;
      $("credential-reveal").hidden = false;
      message("credential-message", `Token ${action === "issue" ? "issued" : "rotated"}. Copy and provision it now.`, "success");
    } else {
      message("credential-message", `Credential ${result.status}.`, "success");
    }
    if ($("security-device").value === deviceId) {
      credentialStatus = { configured: result.configured, revoked: result.revoked };
    } else {
      // Device changed while request was in flight: do not show a secret for
      // the wrong device; administrator must rotate it to recover.
      hideCredentialToken();
      await refreshCredentialStatus();
    }
  } catch (error) {
    message("credential-message", error.message, "error");
    await refreshCredentialStatus();
  } finally {
    credentialBusy = false;
    renderCredentialStatus();
  }
}

async function copyDeviceCredential() {
  const input = $("credential-new-token");
  if (!input.value) return;
  try {
    await navigator.clipboard.writeText(input.value);
    message("credential-copy-message", "Token copied. Provision it over serial and clear the clipboard afterward.", "success");
  } catch {
    input.focus();
    input.select();
    message("credential-copy-message", "Clipboard permission denied: copy the selected token manually.", "error");
  }
}

// Device/printer removal: only modifies saved configuration via the authenticated API.
function printerAssociations(printerId) {
  return Object.entries(currentConfig?.monitors ?? {})
    .filter(([, monitor]) => monitor.printer_id === printerId)
    .map(([monitorId]) => monitorId);
}

function renderRemovalDetails() {
  if (!currentConfig) return;

  const deviceId = $("remove-device-select").value;
  const device = currentConfig.devices[deviceId];
  const monitorId = device?.monitor_id;
  const printerId = currentConfig.monitors[monitorId]?.printer_id;

  if (device) {
    message(
      "remove-device-details",
      `Device: ${deviceId}\nAssociated printer: ${printerId || "None"}\n` +
      "Monitoring settings will be removed and the credential revoked. Any printer definition stays registered."
    );
  } else {
    message("remove-device-details", "No registered device selected.");
  }
  $("remove-device-button").disabled = removalBusy || !device;

  const selectedPrinter = $("remove-printer-select").value;
  const printerExists = Object.hasOwn(currentConfig.printers, selectedPrinter);
  const associations = printerExists ? printerAssociations(selectedPrinter) : [];

  if (!printerExists) {
    message("remove-printer-details", "No printer definition selected.");
  } else if (associations.length) {
    message(
      "remove-printer-details",
      `Associated device(s): ${associations.map(deviceLabel).join(", ")}\n` +
      "Detach the printer before removing its definition.",
      "error"
    );
  } else {
    message(
      "remove-printer-details",
      `${selectedPrinter} is not associated with any monitor. It can be removed.`
    );
  }

  $("detach-printer-button").disabled = removalBusy || associations.length !== 1;
  $("remove-printer-button").disabled = removalBusy || !printerExists || associations.length !== 0;
}

async function performEquipmentRemoval(action) {
  if (removalBusy || !currentConfig) return;

  const deviceId = $("remove-device-select").value;
  const printerId = $("remove-printer-select").value;
  let endpoint;
  let method;
  let body = {};
  let confirmation;
  let description;

  if (action === "device") {
    const device = currentConfig.devices[deviceId];
    if (!device) return;

    endpoint = `/api/v1/devices/${encodeURIComponent(deviceId)}`;
    method = "DELETE";
    description = `Device ${deviceId} and its monitoring settings removed.`;
    confirmation =
      `Remove device ${deviceId} and its monitoring settings?\n\n` +
      "Its credential will be revoked. The physical printer definition will be kept.\n\n" +
      "Stop ROS monitoring before continuing. This cannot be undone.";
  } else if (action === "printer") {
    if (!Object.hasOwn(currentConfig.printers, printerId)) return;
    if (printerAssociations(printerId).length !== 0) return;

    endpoint = `/api/v1/printers/${encodeURIComponent(printerId)}`;
    method = "DELETE";
    description = `Printer definition ${printerId} removed.`;
    confirmation =
      `Remove printer definition ${printerId}?\n\n` +
      "No commands will be sent to the physical printer. This cannot be undone.";
  } else if (action === "detach") {
    if (!Object.hasOwn(currentConfig.printers, printerId)) return;
    const monitors = printerAssociations(printerId);
    if (monitors.length !== 1) return;

    const monitorId = monitors[0];
    endpoint = `/api/v1/monitors/${encodeURIComponent(monitorId)}/printer`;
    method = "PATCH";
    body = { printer_id: null };
    description = `Printer ${printerId} detached from ${deviceLabel(monitorId)}.`;
    confirmation =
      `Detach printer ${printerId} from device ${deviceLabel(monitorId)}?\n\n` +
      "The device remains registered. The running printer controller is unchanged until applying settings.";
  } else {
    return;
  }

  if (!window.confirm(confirmation)) return;

  removalBusy = true;
  renderRemovalDetails();
  message("removal-message", "Updating saved configuration…");

  try {
    // A body is supplied to ensure the existing api() helper attaches CSRF.
    const result = await api(endpoint, {
      method,
      body: JSON.stringify(body),
    });

    description += result.restart_required ? " Apply saved settings from the Dashboard." : "";
    message("removal-message", description, "success");

    // If this refresh fails, the completed removal remains successful.
    try {
      await refreshConfig();
    } catch (refreshError) {
      message(
        "removal-message",
        description + ` Could not refresh configuration: ${refreshError.message}`,
        "error"
      );
    }
  } catch (error) {
    message("removal-message", error.message, "error");
  } finally {
    removalBusy = false;
    renderRemovalDetails();
  }
}

function updateMarlinVisibility() {
  const marlin = $("printer-backend").value === "marlin";
  $("marlin-fields").hidden = !marlin;
  $("serial-port").required = marlin;
  $("baud-rate").required = marlin;
}

function installHandlers() {
  $("printer-backend").addEventListener("change", updateMarlinVisibility);
  $("association-monitor").addEventListener("change", showAssociation);
  $("alarms-monitor").addEventListener("change", showAlarms);
  $("detection-monitor").addEventListener("change", showDetection);

  $("device-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const deviceId = $("device-id").value.trim();
    const success = await sendForm(
      event.currentTarget, "device-message", "/api/v1/devices", "POST",
      { device_id: deviceId }, `Device ${deviceId}`
    );
    if (success) $("device-id").value = "";
  });

  $("printer-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const printerId = $("new-printer-id").value.trim();
    const backend = $("printer-backend").value;
    const body = { printer_id: printerId, backend };
    if (backend === "marlin") {
      body.connection = {
        serial_port: $("serial-port").value.trim(),
        baud_rate: Number($("baud-rate").value),
      };
    }
    const success = await sendForm(
      event.currentTarget, "printer-message", "/api/v1/printers", "POST",
      body, `Printer ${printerId}`
    );
    if (success) $("new-printer-id").value = "";
  });

  $("association-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const monitorId = $("association-monitor").value;
    if (!monitorId) return;
    await sendForm(
      event.currentTarget, "association-message",
      `/api/v1/monitors/${encodeURIComponent(monitorId)}/printer`, "PATCH",
      { printer_id: $("association-printer").value || null }, "Printer association"
    );
  });

  $("alarms-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const monitorId = $("alarms-monitor").value;
    if (!monitorId) return;
    await sendForm(
      event.currentTarget, "alarms-message",
      `/api/v1/monitors/${encodeURIComponent(monitorId)}/alarms`, "PATCH",
      {
        telegram: $("alarm-telegram").checked,
        buzzer: $("alarm-buzzer").checked,
        pc: $("alarm-pc").checked,
      }, "Alarm settings"
    );
  });

  $("detection-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const monitorId = $("detection-monitor").value;
    if (!monitorId) return;
    await sendForm(
      event.currentTarget, "detection-message",
      `/api/v1/monitors/${encodeURIComponent(monitorId)}/detection`, "PATCH",
      {
        spaghetti: {
          critical_spaghetti_confidence: Number($("spaghetti-confidence").value),
          spaghetti_frame_buffer_size: Number($("spaghetti-buffer").value),
          critical_spaghetti_count: Number($("spaghetti-count").value),
        },
        filament: {
          filament_motion_timeout_ms: Number($("filament-timeout").value),
        },
      }, "Detection settings"
    );
  });

  $("security-device").addEventListener("change", () => {
    hideCredentialToken();
    message("credential-message", "");
    void refreshCredentialStatus();
  });
  $("credential-issue").addEventListener("click", () => changeDeviceCredential("issue"));
  $("credential-rotate").addEventListener("click", () => changeDeviceCredential("rotate"));
  $("credential-revoke").addEventListener("click", () => changeDeviceCredential("revoke"));
  $("credential-copy").addEventListener("click", copyDeviceCredential);
  $("credential-dismiss").addEventListener("click", hideCredentialToken);

  $("remove-device-select").addEventListener("change", renderRemovalDetails);
  $("remove-printer-select").addEventListener("change", renderRemovalDetails);
  $("remove-device-button").addEventListener("click", () => performEquipmentRemoval("device"));
  $("remove-printer-button").addEventListener("click", () => performEquipmentRemoval("printer"));
  $("detach-printer-button").addEventListener("click", () => performEquipmentRemoval("detach"));

  $("telegram-credentials-form").addEventListener("submit", saveTelegramCredentials);
  $("telegram-test-button").addEventListener("click", sendTelegramTest);

  updateMarlinVisibility();
}

async function initialize() {
  installHandlers();
  try {
    const response = await api("/csrf-token");
    csrfToken = response.csrf_token;
    try {
      await refreshConfig();
    } catch (error) {
      message("page-message", error.message, "error");
    }
    // Check Telegram status even when loading the other configuration fails.
    await refreshTelegramStatus();
  } catch (error) {
    message("page-message", error.message, "error");
    message("telegram-status", "Could not initialize the configuration page.", "error");
  }
}

initialize();
