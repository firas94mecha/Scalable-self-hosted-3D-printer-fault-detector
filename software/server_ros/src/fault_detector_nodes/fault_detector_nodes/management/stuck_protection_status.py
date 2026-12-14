# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Combine receiver session ownership with the filament node's current status."""


def read_stuck_protection(adapter, monitor_id, session):
    def unavailable(reason):
        return {"state": "UNKNOWN", "telemetry_available": False,
                "reason": reason, "preparation_timeout_reached": None}

    if not session.active:
        return {"state": "DISABLED", "telemetry_available": False,
                "reason": "monitoring_inactive", "preparation_timeout_reached": False}
    if not getattr(session, "session_id", 0):
        return unavailable("session_unverified")
    try:
        status = adapter.get_stuck_detection_status(monitor_id)
        if not status.active or status.session_id != session.session_id:
            return unavailable("session_mismatch")
        if status.stuck_detection_state not in ("WAITING_FOR_EXTRUSION", "ARMED"):
            return unavailable("status_unavailable")
        return {"state": status.stuck_detection_state,
                "telemetry_available": status.stuck_telemetry_available,
                "reason": status.stuck_status_reason,
                "preparation_timeout_reached": status.preparation_timeout_reached}
    except (AttributeError, KeyError, RuntimeError, TimeoutError, OSError):
        return unavailable("status_unavailable")
