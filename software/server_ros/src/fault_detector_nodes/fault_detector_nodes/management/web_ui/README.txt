M13 LIVE MONITORING DASHBOARD
============================

This package updates only the dashboard frontend. Existing login and
configuration pages remain unchanged.

From the directory containing your management/web_ui directory:
  cd ~/Fault-Detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management/web_ui

Copy these files:
  templates/dashboard.html    -> web_ui/templates/dashboard.html
  static/css/dashboard.css    -> web_ui/static/css/dashboard.css
  static/js/dashboard.js      -> web_ui/static/js/dashboard.js

Or extract the ZIP directly INSIDE your existing web_ui directory.

The HTML references static/css/style.css, so retain your existing style.css.

Dashboard dependencies (already implemented in the backend):
  GET  /api/v1/config
  GET  /api/v1/devices/<device_id>/status
  GET  /api/v1/monitors/<monitor_id>/faults
  GET  /api/v1/monitors/<monitor_id>/alarms
  GET  /api/v1/monitors/<monitor_id>/image/metadata
  GET  /api/v1/monitors/<monitor_id>/image
  GET  /api/v1/monitors/<monitor_id>/printer/status
  GET  /csrf-token
  POST /api/v1/monitors/<monitor_id>/alarms/acknowledge
  POST /api/v1/monitors/<monitor_id>/faults/reset
  POST /api/v1/monitors/<monitor_id>/printer/resume

Notes:
- Polls status every five seconds; JPEG fetched only for a fresh/new frame.
- Never labels a stale cached JPEG as live.
- Printer controls omitted for monitor-only and backend:none configurations.
- Acknowledge alarm, reset faults, and manual resume remain distinct actions.
- Resume and reset both require an explicit browser confirmation.
- Uses existing authenticated session and X-CSRF-Token.
- No backend code or ROS interfaces included or changed.

Validation performed in this environment:
- JavaScript syntax checked by node --check.
- Browser render with simulated API data and no JavaScript errors.
- Actual Ubuntu + ROS backend integration should be tested after installing.
