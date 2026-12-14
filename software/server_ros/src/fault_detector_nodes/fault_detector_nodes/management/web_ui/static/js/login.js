// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

(() => {
  "use strict";
  const A = window.FDAdmin, by = id => document.getElementById(id);
  const form = by("login-form"), input = by("password"), feedback = by("login-message"), button = form.querySelector("button");
  const recovery = by("recovery-form"), resetButton = recovery.querySelector("button"), resetFeedback = by("recovery-message");
  const newPassword = by("recovery-password"), confirmation = by("recovery-confirmation");
  function busy(value) { button.disabled = value; resetButton.disabled = value; }
  A.strength(newPassword, by("recovery-strength"));
  form.addEventListener("submit", async event => {
    event.preventDefault(); if (button.disabled) return;
    busy(true); A.message(feedback, "Signing in…", "info");
    try { await A.post("/login", {password: A.password(input.value)}); input.value = ""; A.go("/dashboard"); }
    catch (error) { A.message(feedback, A.errorText(error)); busy(false); }
  });
  recovery.addEventListener("submit", async event => {
    event.preventDefault(); if (resetButton.disabled) return;
    busy(true);
    try {
      const password = A.confirmed(newPassword.value, confirmation.value), code = A.confirmationCode();
      A.message(resetFeedback, `Browser confirmation code: ${code}. Match it in the desktop dialog, then verify your Linux account.`, "info");
      const result = await A.post("/api/v1/admin/password/reset", {new_password: password, confirmation: confirmation.value, confirmation_code: code});
      recovery.reset(); form.reset(); by("recovery-panel").open = false;
      A.message(feedback, "Password reset. Log in with your new password.", "success"); input.focus();
    } catch (error) { A.message(resetFeedback, A.errorText(error)); }
    finally { busy(false); }
  });
  busy(false);
})();
