// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

(() => {
  "use strict";
  const A = window.FDAdmin, by = id => document.getElementById(id), feedback = by("account-message"), badge = by("account-mode"), controls = [...document.querySelectorAll("form button, #account-logout")];
  let busy = false, ready = false;
  const disable = value => controls.forEach(button => {button.disabled = value;});
  async function refresh() {
    const state = await A.json("/session");
    if (state.setup_required) { A.go("/setup"); return false; }
    if (!state.authenticated) { A.go("/login"); return false; }
    if (typeof state.password_enabled !== "boolean") throw new Error("Invalid account status.");
    badge.textContent = state.password_enabled ? "Password enabled" : "Password disabled";
    badge.dataset.mode = state.password_enabled ? "protected" : "open";
    by("protected-panel").hidden = !state.password_enabled;
    by("open-panel").hidden = state.password_enabled;
    return true;
  }
  async function handle(action, getPayload) {
    if (busy || !ready) return;
    busy = true; disable(true); A.message(feedback, "Saving…", "info");
    let navigating = false;
    try {
      const result = await A.post(action === "logout" ? "/logout" : `/api/v1/admin/password/${action}`, getPayload());
      document.querySelectorAll("form").forEach(form => form.reset());
      A.go(action === "logout" ? "/login" : result.redirect); navigating = true;
    } catch (error) {
      A.message(feedback, A.errorText(error));
      if ([401,403,409,503].includes(error.status)) {
        try { ready = await refresh(); } catch { ready = false; }
      }
    } finally { if (!navigating) { busy = false; disable(!ready); } }
  }
  for (const action of ["enable", "change", "disable"]) {
    by(`${action}-form`).addEventListener("submit", event => {
      event.preventDefault();
      handle(action, () => {
        const payload = {};
        if (action !== "enable") payload.current_password = A.password(by(`${action}-current`).value);
        if (action !== "disable") { payload.new_password = A.confirmed(by(`${action}-new`).value, by(`${action}-confirm`).value); payload.confirmation = by(`${action}-confirm`).value; }
        else if (!by("disable-accept").checked) throw new Error("Confirm that you understand the risk.");
        return payload;
      });
    });
  }
  A.strength(by("enable-new"), by("enable-strength")); A.strength(by("change-new"), by("change-strength"));
  by("account-logout").addEventListener("click", () => handle("logout", () => ({})));
  async function load() { if (busy) return; disable(true); try { ready = await refresh(); if (ready) disable(false); } catch (error) { ready = false; A.message(feedback, A.errorText(error)); } }
  window.addEventListener("pageshow", event => {if (event.persisted) load();});
  load();
})();
