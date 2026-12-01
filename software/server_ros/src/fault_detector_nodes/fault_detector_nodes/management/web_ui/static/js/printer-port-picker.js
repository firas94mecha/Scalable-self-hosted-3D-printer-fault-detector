"use strict";
// Shared read-only inventory for registration, editing and wizard forms.
// A detected path is only copied after explicit selection and confirmation.
(() => {
  const inventories = new WeakMap();
  const status = (picker, text, kind = "info") => {
    const el = picker.querySelector("[data-port-status]");
    el.textContent = text; el.dataset.kind = kind;
  };
  const owner = picker => picker.closest("form").dataset.printerId || "";
  const otherOwners = (port, id) => [...new Set([...port.saved_by, ...port.applied_by])].filter(p => p !== id);
  function describe(port) {
    return `${port.description} · ${port.device} · saved: ${port.saved_by.join(", ") || "none"} · applied: ${port.applied_by.join(", ") || "none reported"}`;
  }
  async function refresh(picker) {
    if (inventories.get(picker)?.loading) return;
    const select = picker.querySelector("[data-port-options]");
    const data = {loading:true, entries:new Map(), snapshot:false};
    inventories.set(picker, data);
    select.replaceChildren(new Option("Loading adapters…", ""));
    status(picker, "Listing USB adapters (no serial connection opened)…");
    try {
      const response = await fetch("/api/v1/printer-ports", {credentials:"same-origin",cache:"no-store"});
      if (response.status === 401) {window.location.assign("/login");return;}
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || `Discovery failed (HTTP ${response.status})`);
      if (!Array.isArray(result.ports)) throw new Error("Invalid port inventory");
      data.snapshot = result.applied_snapshot_available === true;
      select.replaceChildren(new Option("Choose a detected path", ""));
      for (const port of result.ports) {
        const blocked = otherOwners(port, owner(picker));
        // Offer stable aliases if available; raw tty names remain a manual fallback.
        const stable = port.aliases.filter(path => path.includes("/by-path/") || path.includes("/by-id/"));
        const paths = stable.length ? stable : [port.port];
        for (const path of paths) {
          const option = new Option(`${path}${path === port.port ? " (preferred)" : ""} — ${describe(port)}${blocked.length ? " — RESERVED by " + blocked.join(", ") : ""}`, path);
          option.disabled = blocked.length > 0;
          select.add(option);
          data.entries.set(path, port);
        }
      }
      status(picker, result.ports.length ? `${result.ports.length} USB adapter(s) detected. Paths reserved by other printers are not selectable.${data.snapshot ? "" : " Applied configuration not available; reservations may be incomplete."}` : "No USB serial adapters detected. Connect the printer and refresh, or enter its path manually.");
    } catch (error) {
      data.entries.clear();select.replaceChildren(new Option("Discovery unavailable", ""));
      status(picker, `${error.message}. Manual entry remains available.`, "error");
    } finally {data.loading=false;}
  }
  // Stop discovery dropdown events from marking a printer editor dirty.
  for (const type of ["input", "change"]) document.addEventListener(type, event => {
    if (event.target.matches?.("[data-port-options]")) event.stopPropagation();
  }, true);
  document.addEventListener("click", event => {
    const button = event.target.closest?.("[data-port-refresh], [data-port-use]");
    if (!button || button.disabled) return;
    const picker = button.closest("[data-port-picker]");
    if (button.hasAttribute("data-port-refresh")) {void refresh(picker);return;}
    const data = inventories.get(picker);
    const select = picker.querySelector("[data-port-options]");
    const path = select.value;
    const port = data?.entries.get(path);
    const input = picker.closest("fieldset").querySelector("[data-printer-port]");
    if (!input || input.disabled) return;
    if (!port || data.loading) {status(picker,"Refresh and select an available adapter first.","error");return;}
    if (otherOwners(port,owner(picker)).length) {status(picker,"This adapter is reserved by another printer.","error");return;}
    if (!window.confirm(`Use ${path}? Confirm this cable is connected to the intended printer, not an ESP32 programming adapter. ${data.snapshot ? "" : "Applied reservations are not verified. "}USB paths can change; verify before applying settings.`)) return;
    input.value=path;
    input.dispatchEvent(new Event("input", {bubbles:true}));
    input.dispatchEvent(new Event("change", {bubbles:true}));
    status(picker, `Path selected: ${path}. Save the printer definition to keep it.`, "success");
  });
})();
