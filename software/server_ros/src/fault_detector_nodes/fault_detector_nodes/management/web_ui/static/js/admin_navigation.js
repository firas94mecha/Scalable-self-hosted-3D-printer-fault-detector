(() => {
  "use strict";
  // Standalone script: does not modify monitoring handlers or depend on other JS.
  const nav = document.querySelector(".dash-nav, .page-nav");
  if (!nav) return;
  const dashboard = nav.classList.contains("dash-nav");
  if (!nav.querySelector('a[href="/account"]')) {
    const link = document.createElement("a"); link.href = "/account"; link.textContent = "Account";
    if (dashboard) link.className = "nav-link";
    nav.append(link);
  }
  // Logout lives on the account page as well; add a quick link without taking over existing controls.
  const existing = document.querySelector('#logout-button, #logout-btn, [data-action="logout"], [href="/logout"]');
  const logout = existing || document.createElement("a");
  if (!existing) {
    logout.href = "/account"; logout.textContent = "Log out"; logout.hidden = true;
    if (dashboard) logout.className = "nav-link";
    // Explicit display control works even with the dashboard's nav-link CSS.
    logout.style.display = "none";
    nav.append(logout);
    logout.addEventListener("click", async event => {
      event.preventDefault();
      if (logout.dataset.busy) return;
      logout.dataset.busy = "true";
      try {
        const csrf = await fetch("/csrf-token", {cache:"no-store"});
        if (!csrf.ok) throw new Error("Could not obtain CSRF token.");
        const {csrf_token} = await csrf.json();
        const response = await fetch("/logout", {method:"POST", headers:{"Content-Type":"application/json", "X-CSRF-Token":csrf_token}, body:"{}", cache:"no-store"});
        if (!response.ok) { if (response.status === 401) { window.location.replace("/login"); return; } throw new Error("Logout failed. Open Account to try again."); }
        window.location.replace("/login");
      } catch (error) { window.alert(error.message); }
      finally { delete logout.dataset.busy; }
    });
  }
  async function update() {
    try {
      const response = await fetch("/session", {cache:"no-store"});
      if (!response.ok) throw new Error("Session unavailable");
      const state = await response.json();
      if (state.setup_required) { window.location.replace("/setup"); return; }
      if (!state.authenticated) { window.location.replace("/login"); return; }
      logout.hidden = state.password_enabled !== true;
      logout.style.display = state.password_enabled === true ? "" : "none";
    } catch { logout.hidden = true; logout.style.display = "none"; }
  }
  update();
  document.addEventListener("visibilitychange", () => { if (!document.hidden) update(); });
  window.addEventListener("pageshow", event => { if (event.persisted) update(); });
  setInterval(() => {if (!document.hidden) update();}, 10000);
})();
