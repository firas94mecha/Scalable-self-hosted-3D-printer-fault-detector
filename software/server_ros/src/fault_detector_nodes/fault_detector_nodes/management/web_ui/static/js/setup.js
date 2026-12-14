// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

(() => {
  "use strict";
  const A = window.FDAdmin, by = id => document.getElementById(id), form = by("setup-form"), button = form.querySelector("button"), fields = by("setup-password-fields"), warning = by("setup-open-warning"), accept = by("setup-accept"), feedback = by("setup-message"), fallback = by("use-setup-token"), tokenInput = by("setup-token");
  const protectedMode = () => form.querySelector('input[name="mode"]:checked').value === "protected";
  function mode() { const enabled = protectedMode(); fields.hidden = !enabled; fields.disabled = !enabled; warning.hidden = enabled; accept.disabled = enabled; accept.required = !enabled; accept.checked = false; }
  function method() { by("setup-token-fields").hidden = !fallback.checked; tokenInput.disabled = !fallback.checked; tokenInput.required = fallback.checked; if (!fallback.checked) tokenInput.value = ""; button.textContent = fallback.checked ? "Complete setup with code" : "Verify Linux account and complete setup"; }
  form.querySelectorAll('input[name="mode"]').forEach(input => input.addEventListener("change", mode));
  fallback.addEventListener("change", method);
  A.strength(by("setup-password"), by("setup-strength")); mode(); method();
  form.addEventListener("submit", async event => {
    event.preventDefault(); if (button.disabled) return;
    button.disabled = true;
    try {
      const enabled = protectedMode(), payload = {password_enabled: enabled}, useToken = fallback.checked;
      if (enabled) { payload.password = A.confirmed(by("setup-password").value, by("setup-confirmation").value); payload.confirmation = by("setup-confirmation").value; }
      else if (!accept.checked) throw new Error("Confirm that you understand the risks of passwordless access.");
      if (useToken) {
        if (!/^[A-Za-z0-9_-]{43}$/.test(tokenInput.value)) throw new Error("Enter the complete one-time setup code.");
        payload.setup_token = tokenInput.value;
        A.message(feedback, "Saving access settings…", "info");
      } else {
        payload.confirmation_code = A.confirmationCode();
        if (!enabled) payload.accept_passwordless = true;
        A.message(feedback, `Browser confirmation code: ${payload.confirmation_code}. Match it in the desktop dialog, then verify your Linux account.`, "info");
      }
      const result = await A.post(useToken ? "/setup" : "/api/v1/admin/setup/graphical", payload);
      form.reset(); A.go(result.redirect);
    } catch (error) { A.message(feedback, A.errorText(error)); button.disabled = false; }
  });
  button.disabled = false;
})();
