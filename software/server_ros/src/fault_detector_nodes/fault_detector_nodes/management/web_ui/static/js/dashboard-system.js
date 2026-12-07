// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

/* Dashboard lifecycle panel. The production API remains authoritative. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  if (!$('backend-management')) return;
  let state = null, busy = false, inFlight = null, timer = null, signedOut = false;
  const operations = ['start', 'stop', 'restart'];
  const descriptions = {
    stopped: ['Stopped', 'unknown', 'Monitoring backend is stopped. Start it to load saved settings.'],
    running: ['Running', 'ok', 'Backend is ready. Device and printer connectivity are checked separately.'],
    starting: ['Starting', 'warn', 'Waiting for backend readiness.'],
    stopping: ['Stopping', 'warn', 'Waiting for verified shutdown.'],
    restarting: ['Restarting', 'warn', 'Applying saved settings and waiting for backend readiness.'],
    failed: ['Failed', 'error', 'Backend did not start or remain ready. Check diagnostics before retrying.'],
    external: ['Externally managed', 'warn', 'Stop the externally launched backend in its original terminal before using these controls.'],
    unavailable: ['Unavailable', 'error', 'Cannot verify backend state or ownership. Check diagnostics.']
  };
  const text = (id, value) => { if ($(id).textContent !== value) $(id).textContent = value; };
  async function json(url, options = {}) {
    const response = await fetch(url, {cache:'no-store', credentials:'same-origin', ...options});
    if (response.status === 401) { signedOut = true; location.replace('/login'); throw new Error('Login required'); }
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Request failed');
    return data;
  }
  function allowed(op) {
    if (!state || busy || signedOut) return false;
    if (op === 'start') return ['stopped','failed'].includes(state.state) && state.unit_active === false;
    if (op === 'stop') return state.unit_active === true && ['running','starting','failed'].includes(state.state);
    return ['running','stopped','failed'].includes(state.state) && typeof state.unit_active === 'boolean';
  }
  function buttons() { for (const op of operations) $('system-'+op).disabled = !allowed(op); }
  function render(error = '') {
    const description = descriptions[state?.state] || descriptions.unavailable;
    text('system-state', description[0]); $('system-state').dataset.tone = description[1];
    text('system-status', description[2]);
    text('system-sessions', Array.isArray(state?.active_sessions) ? `${state.active_sessions.length} active monitoring session(s)` : 'Monitoring session state not verified.');
    text('system-readiness', state?.ready === true ? 'Backend readiness verified. Physical printer readiness is separate.' : 'Backend readiness not verified.');
    const lines = [error || state?.message || '',
      ...(state?.missing_nodes || []).map(x => 'Missing node: '+x),
      ...(state?.unexpected_nodes || []).map(x => 'Unexpected or duplicate node: '+x),
      ...(state?.missing_services || []).map(x => 'Missing service: '+x),
      state?.receiver_ready === false ? 'HTTP receiver unavailable' : ''];
    text('system-details', lines.filter(Boolean).join('\n'));
    const command = state?.diagnostic_command || '';
    text('system-command', command); $('system-command').hidden = !command; $('system-command-help').hidden = !command;
    buttons();
  }
  function refresh() {
    if (signedOut) return Promise.resolve();
    if (inFlight) return inFlight;
    clearTimeout(timer);
    inFlight = (async () => {
      try { state = await json('/api/v1/system/status'); render(); }
      catch (error) { state = null; render(error.message); }
    })().finally(() => {
      inFlight = null;
      if (!signedOut) timer = setTimeout(refresh, ['starting','stopping','restarting'].includes(state?.state) ? 2500 : 5000);
    });
    return inFlight;
  }
  async function operate(op) {
    if (!allowed(op)) return;
    let confirmed = false;
    if (op !== 'start' && state.state !== 'stopped') {
      if (!confirm('Stop or restart monitoring? Fault protection will be interrupted. This does not pause, cancel or resume the physical printer. Ensure it is safe before continuing.')) return;
      confirmed = true;
    }
    busy = true; buttons(); text('system-feedback','Submitting…'); $('system-feedback').dataset.tone = 'unknown';
    // Do not let an earlier status request overwrite the result of a command.
    if (inFlight) await inFlight;
    try {
      const {csrf_token} = await json('/csrf-token');
      await json('/api/v1/system/'+op, {method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':csrf_token}, body:JSON.stringify({confirm_interruption:confirmed})});
      text('system-feedback','Operation accepted. Check the backend status above for completion.');
    } catch (error) {
      text('system-feedback',error.message + ' Check the current backend status before trying again.'); $('system-feedback').dataset.tone = 'error';
    } finally {
      // A timeout or rejected request is never automatically retried.
      if (inFlight) await inFlight;
      state = null; buttons(); await refresh(); busy = false; buttons();
      window.dispatchEvent(new Event('fd-config-saved'));
    }
  }
  for (const op of operations) $('system-'+op).addEventListener('click', () => operate(op));
  $('refresh-button').addEventListener('click', () => { refresh(); window.dispatchEvent(new Event('fd-config-saved')); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  window.addEventListener('pagehide', () => clearTimeout(timer));
  refresh();
})();
