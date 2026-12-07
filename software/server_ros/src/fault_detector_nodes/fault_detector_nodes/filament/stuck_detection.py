# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Session-scoped filament stall arming; independent of ROS and printer APIs."""
from enum import Enum
import time


class ArmingState(str, Enum):
    DISABLED = "DISABLED"
    WAITING_FOR_EXTRUSION = "WAITING_FOR_EXTRUSION"
    ARMED = "ARMED"


class StuckDetectionArming:
    """One instance per monitor; call from a serialized executor/callback group.

    Session IDs must increase within the receiver lifetime. The caller must
    supply the session ID attached at frame acceptance, not the current ID
    looked up later. None from observe means an obsolete frame: drop the result.
    False means no stall indication (including unavailable pulse data).
    """

    def __init__(self, motion_timeout_ms=15000, preparation_timeout_ms=600000,
                 telemetry_timeout_ms=15000, *, clock=time.monotonic):
        for value in (motion_timeout_ms, preparation_timeout_ms, telemetry_timeout_ms):
            if type(value) is not int or value <= 0:
                raise ValueError("Timeouts must be positive integer milliseconds")
        self.motion_timeout_ms = motion_timeout_ms
        self.preparation_timeout_ms = preparation_timeout_ms
        self.telemetry_timeout_ms = telemetry_timeout_ms
        self._clock = clock
        self.state = ArmingState.DISABLED
        self.session_id = None
        self._last_session_id = 0
        self._clear_observations()

    def _clear_observations(self):
        self._started_at = None
        self._last_received_at = None
        self._boot_id = None
        self._retired_boots = set()
        self._frame_id = None
        self._pulse_count = None
        self._reason = "waiting_for_telemetry"

    def start_session(self, session_id):
        """Start a new session only; repeated Start cannot disarm protection."""
        if type(session_id) is not int or session_id <= 0:
            raise ValueError("Session ID must be a positive integer")
        if session_id <= self._last_session_id:
            return False
        self._clear_observations()
        self._last_session_id = session_id
        self.session_id = session_id
        self._started_at = self._clock()
        self.state = ArmingState.WAITING_FOR_EXTRUSION
        return True

    def end_session(self, session_id):
        if self.session_id is None or session_id != self.session_id:
            return False
        self.session_id = None
        self.state = ArmingState.DISABLED
        self._clear_observations()
        return True

    def observe(self, session_id, boot_id, frame_id, pulse_count, pulse_age_ms):
        """Consume one ordered frame. Return stall candidate, not final fault.

        pulse_count=None is legacy firmware. A new boot establishes a baseline,
        never an arming event. Once armed, a reboot does not disarm the session.
        The first valid sample on a boot is not itself a stall candidate.
        """
        if self.session_id is None or session_id != self.session_id:
            return None
        if not isinstance(boot_id, str) or not boot_id or type(frame_id) is not int or frame_id < 0:
            return None
        if boot_id in self._retired_boots:
            return None
        if boot_id != self._boot_id:
            if self._boot_id is not None:
                self._retired_boots.add(self._boot_id)
            self._boot_id = boot_id
            self._frame_id = None
            self._pulse_count = None
        if self._frame_id is not None and frame_id <= self._frame_id:
            return None
        self._frame_id = frame_id
        self._last_received_at = self._clock()
        if pulse_count is None:
            self._reason = "pulse_counter_unavailable"
            return False
        if (type(pulse_count) is not int or not 0 <= pulse_count < 2**64
                or type(pulse_age_ms) is not int or not 0 <= pulse_age_ms < 2**64
                or (self._pulse_count is not None and pulse_count < self._pulse_count)):
            self._reason = "invalid_pulse_measurement"
            return False
        self._reason = "available"
        previous = self._pulse_count
        self._pulse_count = pulse_count
        if previous is None:
            return False
        if self.state == ArmingState.WAITING_FOR_EXTRUSION:
            if pulse_count > previous:
                self.state = ArmingState.ARMED
            # No stall on the frame that establishes initial movement.
            return False
        return pulse_age_ms >= self.motion_timeout_ms

    def status(self):
        """Status is evaluated even without frames; no timeout auto-arms."""
        now = self._clock()
        reason = self._reason
        if self.state == ArmingState.DISABLED:
            reason = "monitoring_inactive"
        elif (self._last_received_at is not None
              and (now - self._last_received_at) * 1000 >= self.telemetry_timeout_ms):
            reason = "stale_telemetry"
        return {
            "session_id": self.session_id,
            "state": self.state.value,
            "telemetry_available": reason == "available",
            "reason": reason,
            "preparation_timeout_reached": (
                self.state == ArmingState.WAITING_FOR_EXTRUSION
                and (now - self._started_at) * 1000 >= self.preparation_timeout_ms
            ),
        }
