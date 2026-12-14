// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

(() => {
  "use strict";
  async function json(url, options = {}) {
    const response = await fetch(url, {credentials: "same-origin", cache: "no-store", ...options});
    let data;
    try { data = await response.json(); } catch { throw new Error("Unexpected response from the Web UI."); }
    if (!response.ok) {
      const error = new Error(data.error || data.status || `Request failed (${response.status}).`);
      error.status = response.status;
      error.retryAfter = response.headers.get("Retry-After");
      throw error;
    }
    return data;
  }
  async function post(url, payload) {
    const {csrf_token} = await json("/csrf-token");
    return json(url, {method: "POST", headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf_token}, body: JSON.stringify(payload)});
  }
  function message(element, text, kind = "error") { element.textContent = text; element.dataset.kind = kind; }
  function password(value) {
    const length = Array.from(value).length;
    if (length < 1 || length > 128) throw new Error("Password must contain 1–128 characters.");
    return value;
  }
  function confirmed(value, confirmation) {
    password(value);
    if (value !== confirmation) throw new Error("Passwords do not match.");
    return value;
  }
  function strength(input, hint) {
    input.addEventListener("input", () => {
      const length = Array.from(input.value).length;
      hint.textContent = length > 128 ? "Password exceeds 128 characters." : length > 0 && length < 15 ? "Short passwords are allowed but easy to guess. Consider a longer passphrase." : "1–128 characters. A long, unique passphrase is recommended.";
    });
  }
  function go(path) {
    if (!["/login", "/dashboard", "/setup", "/account"].includes(path)) throw new Error("Unexpected redirect.");
    window.location.replace(path);
  }
  function confirmationCode() {
    // This is a visual request-matching code, NOT an authentication secret.
    return String(crypto.getRandomValues(new Uint32Array(1))[0] % 1000000).padStart(6, "0");
  }
  function errorText(error) {
    return error.status === 429 && error.retryAfter ? `${error.message} Retry in ${error.retryAfter} seconds.` : error.message;
  }
  window.FDAdmin = Object.freeze({json, post, message, password, confirmed, strength, go, errorText, confirmationCode});
})();
