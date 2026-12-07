// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

"use strict";

// This UI edits the saved schema-v2 YAML through the existing authenticated API.
// Changes are not applied to running ROS 2 nodes until restart.

let currentConfig = null;
let csrfToken = null;
let telegramConfigured = false;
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
    select.add(new Option(Object.hasOwn(labels, name) ? labels[name] : name, name));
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
const cards = new Map();
const printerEditors = new Map();
let refreshSequence = 0;
let writeBusy = false;
const own = (obj, key) => Object.hasOwn(obj ?? {}, key);
function feedback(form, text, kind = "info") {
  const el = form.querySelector("[data-feedback]"); el.textContent = text; el.dataset.kind = kind;
}
function snapshot(monitor, group) {
  if (group === "printer") return monitor.printer_id ?? null;
  if (group === "alarms") return {pc:monitor.alarms.pc,telegram:monitor.alarms.telegram,buzzer:monitor.alarms.buzzer};
  const s = monitor.detection.spaghetti;
  return {spaghetti:{critical_spaghetti_confidence:s.critical_spaghetti_confidence,spaghetti_frame_buffer_size:s.spaghetti_frame_buffer_size,critical_spaghetti_count:s.critical_spaghetti_count},filament:{filament_motion_timeout_ms:monitor.detection.filament.filament_motion_timeout_ms,preparation_timeout_ms:monitor.detection.filament.preparation_timeout_ms ?? 600000}};
}
const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
// Display seconds in the form; keep snapshots and API payloads in integer milliseconds.
const secondsToMs = value => Math.round(Number(value) * 1000);
const msToSeconds = value => value / 1000;
function readGroup(form, group) {
  const e = form.elements;
  if (group === "printer") return e.printer_id.value || null;
  if (group === "alarms") return {pc:e.pc.checked,telegram:e.telegram.checked,buzzer:e.buzzer.checked};
  return {spaghetti:{critical_spaghetti_confidence:Number(e.confidence.value),spaghetti_frame_buffer_size:Number(e.buffer.value),critical_spaghetti_count:Number(e.count.value)},filament:{filament_motion_timeout_ms:secondsToMs(e.timeout.value),preparation_timeout_ms:secondsToMs(e.preparation_timeout.value)}};
}
function writeGroup(form, group, value) {
  const e = form.elements;
  if (group === "printer") e.printer_id.value = value ?? "";
  else if (group === "alarms") for (const key of ["pc","telegram","buzzer"]) e[key].checked = value[key];
  else { e.confidence.value = value.spaghetti.critical_spaghetti_confidence; e.buffer.value = value.spaghetti.spaghetti_frame_buffer_size; e.count.value = value.spaghetti.critical_spaghetti_count; e.timeout.value = msToSeconds(value.filament.filament_motion_timeout_ms); e.preparation_timeout.value = msToSeconds(value.filament.preparation_timeout_ms); }
}
function updatePrinterChoices(card, value) {
  const select = card.groups.printer.form.elements.printer_id;
  select.replaceChildren(new Option("No printer — monitoring only", ""));
  for (const id of Object.keys(currentConfig.printers).sort()) {
    const other = printerAssociations(id).some(mid => mid !== card.monitorId);
    const opt = new Option(id + (other ? " — already associated" : ""), id);
    opt.disabled = other;
    select.add(opt);
  }
  if (value && !own(currentConfig.printers,value)) { const opt = new Option(value + " — no longer registered",value); opt.disabled=true; select.add(opt); }
  select.value = value ?? "";
}
function updateDraft(group) {
  group.form.querySelector(".draft-discard").hidden = !group.dirty;
}
function renderCard(card, monitor) {
  const printer = currentConfig.printers[monitor.printer_id];
  card.node.querySelector('[data-field="printer-info"]').textContent = monitor.printer_id ? `Saved printer: ${monitor.printer_id}\nController: ${printer?.backend ?? "Unknown"}${printer?.connection ? `\nSerial: ${printer.connection.serial_port}\nBaud: ${printer.connection.baud_rate}` : ""}` : "Saved printer: None — monitoring only";
  for (const [key,g] of Object.entries(card.groups)) {
    const latest = snapshot(monitor,key);
    if (key === "printer") updatePrinterChoices(card, g.dirty ? readGroup(g.form,key) : latest);
    if (!g.dirty) { writeGroup(g.form,key,latest); g.baseline = latest; }
    else if (!same(g.baseline,latest)) feedback(g.form,"Saved settings changed elsewhere. Discard edits to reload before saving.","error");
    g.latest = latest;
    updateDraft(g);
  }
}
function makeCard(deviceId, monitorId) {
  const node = $("device-config-template").content.firstElementChild.cloneNode(true);
  const card = {node,deviceId,monitorId,groups:{}};
  node.querySelector('[data-field="device-id"]').textContent = deviceId;
  node.setAttribute("aria-label", `Configuration for ${deviceId}`);
  node.querySelector('[data-action="provision"]').setAttribute("aria-label", `Reprovision over USB — ${deviceId}`);
  node.querySelector('[data-action="provision"]').href = "/provisioning?device="+encodeURIComponent(deviceId);
  for (const form of node.querySelectorAll("form[data-group]")) {
    const key=form.dataset.group, g={form,dirty:false,baseline:null,latest:null,busy:false}; card.groups[key]=g;
    form.setAttribute("aria-label", `${form.querySelector("h4").textContent} — ${deviceId}`);
    for (const button of form.querySelectorAll("button")) button.setAttribute("aria-label", `${button.textContent} — ${deviceId}`);
    form.addEventListener("input",()=>{g.dirty=true;updateDraft(g);});
    form.addEventListener("change",()=>{g.dirty=true;updateDraft(g);});
    form.querySelector(".draft-discard").addEventListener("click",()=>{g.dirty=false;g.baseline=g.latest;if(key==="printer")updatePrinterChoices(card,g.latest);writeGroup(form,key,g.latest);updateDraft(g);feedback(form,"Edits discarded.");});
    form.addEventListener("submit",e=>{e.preventDefault();void saveCard(card,key);});
  }
  return card;
}
async function saveCard(card,key) {
  const g=card.groups[key], form=g.form;
  if (g.busy) return;
  if (writeBusy) {feedback(form,"Another configuration operation is in progress. Try again when it finishes.","error");return;}
  if (!currentConfig || !own(currentConfig.devices,card.deviceId)) {feedback(form,"Saved configuration unavailable. Reload the page before saving.","error");return;}
  if (!same(g.baseline,g.latest)) { feedback(form,"Saved settings changed elsewhere. Discard edits and try again.","error");return; }
  const value=readGroup(form,key);
  if (key==="printer" && value && (!own(currentConfig.printers,value)||printerAssociations(value).some(mid=>mid!==card.monitorId))) {feedback(form,"Selected printer is unavailable for this device.","error");return;}
  if (key==="detection" && value.spaghetti.critical_spaghetti_count>value.spaghetti.spaghetti_frame_buffer_size) { feedback(form,"Critical count must not exceed frame buffer size.","error");return; }
  if(key==="printer" && g.baseline && value!==g.baseline && !window.confirm(`Change the printer association for ${card.deviceId}? The running controller remains unchanged until settings are applied.`)) return;
  writeBusy=true;g.busy=true;
  const controls=[...form.elements]; controls.forEach(el=>el.disabled=true); feedback(form,"Saving…");
  let saved=false;
  try {
    const result=await api(`/api/v1/monitors/${encodeURIComponent(card.monitorId)}/${key}`,{method:"PATCH",body:JSON.stringify(key==="printer"?{printer_id:value}:value)});
    saved=true;g.dirty=false;g.baseline=value;g.latest=value;updateDraft(g);
    feedback(form,(result.status==="unchanged"?"No changes needed.":"Saved.")+(result.restart_required?" Apply saved settings from the Dashboard.":""),"success");
    await refreshConfig();
  } catch(e) {feedback(form,saved?`Saved, but refresh failed: ${e.message}. Reload the page before further changes.`:e.message,"error"); if(saved) currentConfig=null;}
  finally {controls.forEach(el=>el.disabled=false);g.busy=false;writeBusy=false;}
}
function printerSnapshot(p) {
  return p.backend === "marlin" ? {backend:p.backend,connection:{serial_port:p.connection.serial_port,baud_rate:p.connection.baud_rate}} : {backend:p.backend};
}
function showPrinterConnection(form) {
  const marlin = form.elements.backend.value === "marlin";
  form.querySelector("[data-marlin-edit]").hidden = !marlin;
  for (const key of ["serial_port","baud_rate"]) {
    form.elements[key].required = marlin;
    form.elements[key].disabled = !marlin;
  }
}
function writePrinterEditor(editor,p) {
  const e=editor.form.elements;
  e.backend.value=p.backend;
  e.serial_port.value=p.connection?.serial_port ?? "";
  e.baud_rate.value=p.connection?.baud_rate ?? 250000;
  showPrinterConnection(editor.form);
}
function readPrinterEditor(form) {
  const e=form.elements;
  return e.backend.value === "marlin" ? {backend:"marlin",connection:{serial_port:e.serial_port.value.trim(),baud_rate:Number(e.baud_rate.value)}} : {backend:e.backend.value};
}
function renderPrinterEditors(printerIds) {
  const list=$("printer-definition-list");
  for (const [id,editor] of printerEditors) if (!own(currentConfig.printers,id)) {editor.node.remove();printerEditors.delete(id);}
  for (const id of printerIds) {
    const p=printerSnapshot(currentConfig.printers[id]);
    let editor=printerEditors.get(id);
    if (!editor) {
      const node=$("printer-edit-template").content.firstElementChild.cloneNode(true), form=node.querySelector("form");
      editor={node,form,id,baseline:p,latest:p,dirty:false,busy:false,conflict:false};
      form.dataset.printerId=id;
      printerEditors.set(id,editor);list.append(node);
      form.addEventListener("input",()=>{editor.dirty=true;updateDraft(editor);});
      form.addEventListener("change",()=>{editor.dirty=true;showPrinterConnection(form);updateDraft(editor);});
      form.querySelector(".draft-discard").addEventListener("click",async()=>{
        if(editor.busy||writeBusy)return;
        // Refresh before discarding, including after a conflict in another tab.
        writeBusy=true;
        try {await refreshConfig(); if(!printerEditors.has(id))return; editor.dirty=false;editor.conflict=false;editor.baseline=editor.latest;writePrinterEditor(editor,editor.latest);updateDraft(editor);feedback(form,"Edits discarded.");}
        catch(e){feedback(form,e.message,"error");}finally{writeBusy=false;}
      });
      form.addEventListener("submit",e=>{e.preventDefault();void savePrinterEditor(editor);});
    }
    editor.node.querySelector("[data-printer-label]").textContent=`${id} — ${p.backend}${p.connection?` · ${p.connection.serial_port} · ${p.connection.baud_rate} baud`:""} · ${printerAssociations(id).map(deviceLabel).join(", ")||"Unassociated"}`;
    editor.latest=p;
    if (!editor.dirty) {editor.baseline=p;editor.conflict=false;writePrinterEditor(editor,p);}
    else if (!same(editor.baseline,p)) {editor.conflict=true;feedback(editor.form,"Saved printer settings changed. Discard edits to reload before saving.","error");}
    updateDraft(editor);
  }
  let empty=list.querySelector("[data-empty-printers]");
  if(!printerIds.length&&!empty){empty=document.createElement("p");empty.dataset.emptyPrinters="";empty.textContent="No printers registered.";list.append(empty);}
  if(printerIds.length&&empty)empty.remove();
}
async function savePrinterEditor(editor) {
  const {form,id}=editor;
  if(editor.busy)return;
  if(writeBusy){feedback(form,"Another configuration operation is in progress.","error");return;}
  if(!currentConfig||!own(currentConfig.printers,id)){feedback(form,"Printer configuration unavailable. Reload the page.","error");return;}
  if(editor.conflict||!same(editor.baseline,editor.latest)){feedback(form,"Saved printer settings changed. Discard edits to reload.","error");return;}
  const value=readPrinterEditor(form);
  if(value.backend==="marlin"&&(!value.connection.serial_port||!Number.isSafeInteger(value.connection.baud_rate)||value.connection.baud_rate<=0)){feedback(form,"Enter a serial port and positive integer baud rate.","error");return;}
  if(!same(value,editor.baseline)&&!window.confirm(`Save changed settings for ${id}? Verify the physical adapter for Marlin and ensure no print relies on monitoring before applying. Running settings remain unchanged until you apply saved settings.`))return;
  writeBusy=true;editor.busy=true;const controls=[...form.elements];controls.forEach(e=>e.disabled=true);feedback(form,"Saving…");let saved=false;
  try {
    const result=await api(`/api/v1/printers/${encodeURIComponent(id)}`,{method:"PATCH",body:JSON.stringify({printer:value,expected:editor.baseline})});
    saved=true;editor.dirty=false;editor.baseline=value;editor.latest=value;updateDraft(editor);
    await refreshConfig();feedback(form,(result.status==="unchanged"?"No changes needed.":"Printer settings saved.")+(result.restart_required?" Apply saved settings from the Dashboard.":""),"success");
  } catch(e) {if(saved){currentConfig=null;feedback(form,`Saved, but refresh failed: ${e.message}. Reload the page.`,"error");}else{editor.dirty=true;updateDraft(editor);feedback(form,e.message,"error");}}
  finally{controls.forEach(e=>e.disabled=false);showPrinterConnection(form);editor.busy=false;writeBusy=false;}
}
function renderConfig() {
  const deviceIds=Object.keys(currentConfig.devices).sort(), printerIds=Object.keys(currentConfig.printers).sort();
  fillSelect("remove-device-select",deviceIds); fillSelect("remove-printer-select",printerIds);
  for (const [id,card] of cards) if(!own(currentConfig.devices,id)||currentConfig.devices[id].monitor_id!==card.monitorId){card.node.remove();cards.delete(id);}
  for(const id of deviceIds){const mid=currentConfig.devices[id].monitor_id, monitor=currentConfig.monitors[mid]; if(!monitor)continue;let card=cards.get(id);if(!card){card=makeCard(id,mid);cards.set(id,card);$("device-config-list").append(card.node);}renderCard(card,monitor);}
  $("device-config-empty").hidden=deviceIds.length!==0;
  renderPrinterEditors(printerIds);
  renderRemovalDetails();message("page-message",`${deviceIds.length} device(s), ${printerIds.length} printer(s) configured.`);
}
async function refreshConfig() {
  const sequence=++refreshSequence;
  const result=await api("/api/v1/config",{cache:"no-store"});
  if(sequence!==refreshSequence)return;
  currentConfig=result.config;renderConfig();window.dispatchEvent(new Event("fd-config-saved"));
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

async function sendDesktopTest() {
  const button = $("desktop-test-button");
  button.disabled = true;
  message("desktop-test-message", "Sending desktop test notification…");
  try {
    const result = await api("/api/v1/pc/test", {method: "POST", body: JSON.stringify({})});
    message("desktop-test-message", result.message, "success");
  } catch (error) {
    message("desktop-test-message", error.message, "error");
  } finally {
    button.disabled = false;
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
  if (writeBusy) { message(feedbackId,"Another configuration operation is in progress. Try again when it finishes.","error"); return false; }
  writeBusy = true;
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
    button.disabled = false;
    writeBusy = false;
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
  const device = own(currentConfig.devices,deviceId) ? currentConfig.devices[deviceId] : null;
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
  if (removalBusy) return;
  if (writeBusy || !currentConfig) { message("removal-message","Configuration is unavailable or another operation is in progress.","error"); return; }

  const deviceId = $("remove-device-select").value;
  const printerId = $("remove-printer-select").value;
  let endpoint;
  let method;
  let body = {};
  let confirmation;
  let description;

  if (action === "device") {
    const device = own(currentConfig.devices,deviceId) ? currentConfig.devices[deviceId] : null;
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
  writeBusy = true;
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
    writeBusy = false;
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

  $("remove-device-select").addEventListener("change", renderRemovalDetails);
  $("remove-printer-select").addEventListener("change", renderRemovalDetails);
  $("remove-device-button").addEventListener("click", () => performEquipmentRemoval("device"));
  $("remove-printer-button").addEventListener("click", () => performEquipmentRemoval("printer"));
  $("detach-printer-button").addEventListener("click", () => performEquipmentRemoval("detach"));

  $("telegram-credentials-form").addEventListener("submit", saveTelegramCredentials);
  $("telegram-test-button").addEventListener("click", sendTelegramTest);
  $("desktop-test-button").addEventListener("click", sendDesktopTest);

  window.addEventListener("pagehide",()=>{$("telegram-bot-token").value="";$("telegram-chat-id").value="";});
  updateMarlinVisibility();
}

async function initialize() {
  installHandlers();
  try {
    const response = await api("/csrf-token");
    csrfToken = response.csrf_token;
    $("desktop-test-button").disabled = false;
    try {
      await refreshConfig();
      const section=new URLSearchParams(location.search).get("section");
      const target={devices:"current-config-title",printers:"printer-management",detection:"current-config-title",notifications:"notification-services-title"}[section];
      if(target){const el=$(target);if(el.tagName==="DETAILS")el.open=true;el.scrollIntoView({block:"start"});}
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
