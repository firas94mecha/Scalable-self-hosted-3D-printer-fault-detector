// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

(() => {
  'use strict';
  const nav = document.querySelector('.fd-nav');
  if (!nav) return;
  const logout = document.getElementById('fd-logout');
  if (logout) logout.addEventListener('click', async event => {
    event.preventDefault();
    if (logout.dataset.busy) return;
    logout.dataset.busy = '1';
    try {
      const csrf = await fetch('/csrf-token', {cache:'no-store', credentials:'same-origin'});
      if (!csrf.ok) throw new Error('Could not obtain CSRF token.');
      const {csrf_token} = await csrf.json();
      const result = await fetch('/logout', {method:'POST', cache:'no-store', credentials:'same-origin', headers:{'Content-Type':'application/json','X-CSRF-Token':csrf_token}, body:'{}'});
      if (result.ok || result.status === 401) { location.replace('/login'); return; }
      throw new Error('Logout failed; open Account to try again.');
    } catch (error) { window.alert(error.message); }
    finally { delete logout.dataset.busy; }
  });
  let polling = false;
  async function update() {
    if (polling || document.hidden) return;
    polling = true;
    try {
      const response = await fetch('/session', {cache:'no-store', credentials:'same-origin'});
      if (!response.ok) throw new Error('Session unavailable');
      const state = await response.json();
      if (state.setup_required) { location.replace('/setup'); return; }
      if (!state.authenticated) { location.replace('/login'); return; }
      if (logout) logout.hidden = state.password_enabled !== true;
    } catch { if (logout) logout.hidden = true; }
    finally { polling = false; }
  }
  update();
  document.addEventListener('visibilitychange', update);
  window.addEventListener('pageshow', update);
  setInterval(update, 10000);
})();
