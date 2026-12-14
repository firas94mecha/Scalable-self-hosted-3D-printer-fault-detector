# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from flask import Flask, request
import re
from dataclasses import dataclass
import time
import threading


@dataclass
class ReceivedFrame:
    device_id: str
    boot_id: str
    frame_id: int
    capture_uptime_ms: int
    runout_state: str
    filament_pulse_age_ms: int
    tangle_state: str
    image_bytes: bytes
    alarm_acknowledged: bool
    # None denotes legacy firmware, not a measured zero.
    filament_pulse_count: int | None = None
    session_id: int = 0


def parse_filament_pulse_count(value):
    """Optional unsigned decimal uint64 header; None means unsupported."""
    if value is None:
        return None
    if re.fullmatch(r"[0-9]{1,20}", value) is None:
        raise ValueError("Invalid filament pulse count")
    count = int(value)
    if count > (1 << 64) - 1:
        raise ValueError("Filament pulse count exceeds uint64")
    return count


def validate_registry(registry: dict):
    if not isinstance(registry, dict):
        raise TypeError("Registry must be a dictionary")
    for key in registry:
        if key is None or registry[key] is None or not len(key) or not len(registry[key]):
            raise ValueError("Registry contains invalid identifiers")
    monitor_ids = list(registry.values())
    if len(monitor_ids) != len(set(monitor_ids)):
        raise ValueError("Multiple clients assigned to the same monitor")


class HTTPReceiver:
    # according to communication contract
    FRAME_ENDPOINT = "/api/v1/frames"
    MONITORING_ENDPOINT = "/api/v1/devices/<device_id>/monitoring"
    POLL_INTERVAL_MS = 2000
    MAX_IMAGE_BYTES = 1_048_576
    ALLOWED_RUNOUT_STATES = {
        "unknown",
        "present",
        "absent",
    }

    ALLOWED_TANGLE_STATES = {
        "unknown",
        "normal",
        "tangle"
    }
    REQUIRED_HEADERS = (
        "X-Device-ID",
        "X-Boot-ID",
        "X-Frame-ID",
        "X-Capture-Uptime-Ms",
        "X-Runout-State",
        "X-Filament-Pulse-Age-Ms",
        "X-Tangle-State",
        "X-alarm-acknowledged",
    )
    # Basic JPEG validation
    JPEG_START = b"\xFF\xD8"
    JPEG_END = b"\xFF\xD9"
    IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

    def __init__(self, registry, on_frame_received_callback=None, credential_manager=None,
                 on_session_changed_callback=None):
        validate_registry(registry)
        if credential_manager is None:
            raise ValueError("Device credential manager is required")

        self.credential_manager = credential_manager
        self.device_to_monitor = registry
        self.on_frame_received_callback = on_frame_received_callback
        self.on_session_changed_callback = on_session_changed_callback

        self.last_received_at = {
            device_id: None
            for device_id in registry
        }
        self.client_status_lock = threading.Lock()
        self.monitoring_lock = threading.Lock()

        self.monitoring_active = {
            monitor_id: False
            for monitor_id in set(registry.values())
        }

        self.monitoring_session = {mid: 0 for mid in self.monitoring_active}

        self.last_poll_at = {
            device_id: None
            for device_id in registry
        }

        self.app = Flask(__name__)  # app represents the HTTP application.

        self.app.config[
            "MAX_CONTENT_LENGTH"] = self.MAX_IMAGE_BYTES  # Flask provides MAX_CONTENT_LENGTH to limit how much request data it will read;

        # oversized requests can be rejected as 413 Payload Too Large.

        self.alarm_enabled = dict()
        for monitor_id in set(registry.values()):
            self.alarm_enabled[monitor_id] = "OFF"

        @self.app.get("/health")
        def health():
            return {"component": "fault-detector-receiver", "status": "ok"}

        @self.app.get(self.MONITORING_ENDPOINT)
        def get_device_monitoring_state(device_id):

            if (
                    not self.IDENTIFIER_PATTERN.fullmatch(device_id)
                    or device_id not in self.device_to_monitor
            ):
                return {"error": "unauthorized_device"}, 401

            authorization = request.headers.get("X-Authorization", "")
            parts = authorization.split(maxsplit=1)

            if len(parts) != 2 or parts[0] != "Bearer" or not parts[1].strip():
                return {"error": "invalid_authorization"}, 401

            try:
                authenticated = self.credential_manager.authenticate(
                    device_id, parts[1]
                )
            except (OSError, ValueError):
                return {"error": "authentication_unavailable"}, 503

            if not authenticated:
                return {"error": "unauthorized_device"}, 401

            monitor_id = self.device_to_monitor[device_id]
            active = self.get_monitoring_state(monitor_id)

            with self.client_status_lock:
                self.last_poll_at[device_id] = time.monotonic()

            result = {
                "monitoring": "active" if active else "inactive",
                "poll_interval_ms": self.POLL_INTERVAL_MS,
                "buzzer": self.alarm_enabled[monitor_id] if active else "OFF"
            }

            return result, 200, {
                "Cache-Control": "no-store",
                "X-Monitoring": result["monitoring"],
            }

        @self.app.post(self.FRAME_ENDPOINT)  
        # The decorator means: When the server receives POST /api/v1/frames, call receive_frame().
        def receive_frame():

            # read header values
            device_id = request.headers.get("X-Device-ID")

            if not self.IDENTIFIER_PATTERN.fullmatch(device_id):
                return {
                    "status": "error",
                    "error": "invalid_device_id",
                }, 422

            if device_id not in self.device_to_monitor:
                return {
                    "status": "rejected",
                    "error": "unauthorized device",
                }, 401
            
            authorization = request.headers.get("X-Authorization")

            if authorization is None or len(authorization) == 0:
                return{
                    "status": "error",
                    "error": "invalid authorization header",
                }, 401
            
            parts = authorization.split(maxsplit=1)
            if len(parts) < 2:
                return{
                    "status": "error",
                    "error": "invalid authorization header (missing authorization parts)",
                }, 401
            scheme = parts[0]
            token = parts[1]
            if scheme != "Bearer":
                return{
                    "status": "error",
                    "error": "invalid authorization scheme",
                }, 401

            if not token.strip():
                return{
                    "status": "error",
                    "error": "invalid authorization token",
                }, 401

            try:
                certified = self.credential_manager.authenticate(device_id, token)

            except (OSError, ValueError):
                return{
                    "status": "error",
                    "error": "authentication unavailable",
                }, 503

            if not certified:
                return{
                    "status": "rejected",
                    "error": "unauthorized device",
                }, 401

            monitor_id = self.device_to_monitor[device_id]
            # Snapshot before reading the JPEG; do not relabel an in-flight upload
            # after an End/Start transition.
            with self.monitoring_lock:
                active = self.monitoring_active[monitor_id]
                session_id = self.monitoring_session[monitor_id]
            if not active:
                return {
                    "status": "rejected",
                    "error": "monitoring_inactive",
                }, 409

            # check for missing headers
            missing_headers = [name for name in self.REQUIRED_HEADERS if request.headers.get(name) is None]
            if missing_headers:
                return {
                    "status": "error",
                    "error": "missing_required_headers",
                    "missing": missing_headers,
                }, 400

            # validate Content-Type
            # Prefer request.mimetype over comparing the complete Content-Type string because it represents the parsed media type.
            if request.mimetype != "image/jpeg":
                return {
                    "status": "error",
                    "error": "unsupported_media_type",
                }, 415
            
            boot_id = request.headers.get("X-Boot-ID")
            frame_id_text = request.headers.get("X-Frame-ID")
            uptime_text = request.headers.get("X-Capture-Uptime-Ms")
            runout_state = request.headers.get("X-Runout-State")
            filament_pulse_age_ms_text = request.headers.get("X-Filament-Pulse-Age-Ms")
            tangle_state = request.headers.get("X-Tangle-State")
            alarm_acknowledged = request.headers.get("X-alarm-acknowledged")
            

            

            # parse numeric values
            try:
                frame_id = int(frame_id_text)
                capture_uptime_ms = int(uptime_text)
                filament_pulse_age_ms = int(filament_pulse_age_ms_text)
                alarm_acknowledged = alarm_acknowledged.lower() == "true"
            except ValueError:
                return {
                    "status": "error",
                    "error": "invalid_numeric_header",
                }, 400

            try:
                filament_pulse_count = parse_filament_pulse_count(
                    request.headers.get("X-Filament-Pulse-Count")
                )
            except ValueError:
                return {
                    "status": "error",
                    "error": "invalid_filament_pulse_count",
                }, 422

            # reject negative values
            if frame_id < 0 or capture_uptime_ms < 0:
                return {
                    "status": "error",
                    "error": "negative_numeric_header",
                }, 422

            # validate filament sensor values
            if runout_state not in self.ALLOWED_RUNOUT_STATES:
                return {
                    "status": "error",
                    "error": "invalid_runout_state",
                }, 422
            if filament_pulse_age_ms < 0:
                return {
                    "status": "error",
                    "error": "negative_filament_pulse_age_ms",
                }, 422
            if tangle_state not in self.ALLOWED_TANGLE_STATES:
                return {
                    "status": "error",
                    "error": "invalid_tangle_state",
                }, 422
            # Your filenames may contain the device and boot identifiers, so validate them before using them.

            

            if not self.IDENTIFIER_PATTERN.fullmatch(boot_id):
                return {
                    "status": "error",
                    "error": "invalid_boot_id",
                }, 422

            # Check Content-Length before reading the body
            declared_length = request.content_length
            if declared_length is None:
                return {
                    "status": "error",
                    "error": "missing_content_length",
                }, 400

            if declared_length == 0:
                return {
                    "status": "error",
                    "error": "empty_image",
                }, 400

            if declared_length > self.MAX_IMAGE_BYTES:
                return {
                    "status": "error",
                    "error": "image_too_large",
                }, 413

            # Read the JPEG bytes
            image_bytes = request.get_data(cache=False, as_text=False)

            # validate the actual size
            if len(image_bytes) != declared_length:
                return {
                    "status": "error",
                    "error": "content_length_mismatch",
                }, 400

            if not image_bytes.startswith(self.JPEG_START):
                return {
                    "status": "error",
                    "error": "invalid_jpeg_start",
                }, 422

            if not image_bytes.endswith(self.JPEG_END):
                return {
                    "status": "error",
                    "error": "invalid_jpeg_end",
                }, 422

            # Log the received sample
            self.app.logger.info(
                "frame received device=%s boot=%s frame=%d "
                "bytes=%d runout=%s motion=%s tangle=%s uptime_ms=%d",
                device_id,
                boot_id,
                frame_id,
                len(image_bytes),
                runout_state,
                filament_pulse_age_ms,
                tangle_state,
                capture_uptime_ms,
            )
            # Expected console output:
            # frame received device=printer-client-01 boot=a14f92c7
            # frame=127 bytes=42731 runout=present motion=moving tangle=normal
            # uptime_ms=583400

            received_frame = ReceivedFrame(device_id=device_id, boot_id=boot_id, frame_id=frame_id,
                                           capture_uptime_ms=capture_uptime_ms, runout_state=runout_state,
                                           filament_pulse_age_ms=filament_pulse_age_ms,
                                           tangle_state=tangle_state, image_bytes=image_bytes,
                                           alarm_acknowledged=alarm_acknowledged,
                                           filament_pulse_count=filament_pulse_count,
                                           session_id=session_id)

            with self.monitoring_lock:
                if (not self.monitoring_active[monitor_id]
                        or self.monitoring_session[monitor_id] != session_id):
                    return {
                        "status": "rejected",
                        "error": "monitoring_inactive",
                    }, 409

                if self.on_frame_received_callback is not None:
                    self.on_frame_received_callback(received_frame)

                with self.client_status_lock:
                    self.last_received_at[device_id] = time.monotonic()

            return {
                "status": "accepted",
                "device_id": device_id,
                "boot_id": boot_id,
                "frame_id": frame_id,
            }, 200, {"X-Buzzer": self.alarm_enabled[self.device_to_monitor[device_id]]}

        # This ensures the ESP32 receives JSON rather than Flask’s default HTML error page.
        @self.app.errorhandler(413)
        def handle_payload_too_large(error):
            return {
                "status": "error",
                "error": "image_too_large",
            }, 413

    def get_client_status(self, device_id):

        if device_id not in self.device_to_monitor:
            raise KeyError("Device is unknown")

        with self.client_status_lock:
            last_poll = self.last_poll_at[device_id]
            last_frame = self.last_received_at[device_id]

        now = time.monotonic()

        # A successful authenticated poll indicates the ESP32 is online.
        # Allow extra time for synchronous JPEG uploads.
        if last_poll is not None and now - last_poll <= 20:

            if last_frame is not None and now - last_frame <= 15:
                return "receiving"

            return "polling"

        if last_poll is None and last_frame is None:
            return "never_seen"

        return "stale"

    def get_monitoring_state(self, monitor_id):
        with self.monitoring_lock:
            return self.monitoring_active[monitor_id]

    def get_monitoring_session(self, monitor_id):
        """Return the active flag and session generation under one lock."""
        with self.monitoring_lock:
            return self.monitoring_active[monitor_id], self.monitoring_session[monitor_id]

    def set_monitoring_state(self, monitor_id, active):
        if type(active) is not bool:
            raise ValueError("Monitoring state must be boolean")

        with self.monitoring_lock:
            if monitor_id not in self.monitoring_active:
                raise KeyError(f"Unknown monitor: {monitor_id}")

            previous = self.monitoring_active[monitor_id]
            if previous == active:
                return False
            session_id = self.monitoring_session[monitor_id] + int(active)
            # Same lock and publisher as data frames: order boundary markers
            # before any accepted frame of the new session.
            if self.on_session_changed_callback is not None:
                self.on_session_changed_callback(monitor_id, session_id, active)
            self.monitoring_session[monitor_id] = session_id
            self.monitoring_active[monitor_id] = active
            return True
    def error_response(self, error_name: str, status_code: int):
        """Return one consistent JSON error format."""
        # TODO


if __name__ == "__main__":
    # from receiver import HTTPReceiver

    from receiver import HTTPReceiver


    class FakeCredentials:
        tokens = {
            "client01": "token-one",
            "client02": "token-two",
        }

        def authenticate(self, device_id, token):
            return self.tokens.get(device_id) == token


    received_frames = []

    receiver = HTTPReceiver(
        {
            "client01": "monitor01",
            "client02": "monitor02",
        },
        on_frame_received_callback=received_frames.append,
        credential_manager=FakeCredentials(),
    )

    client = receiver.app.test_client()


    def send_frame(device_id, token, frame_id=1):
        return client.post(
            "/api/v1/frames",
            data=b"\xff\xd8\xff\xd9",
            headers={
                "Content-Type": "image/jpeg",
                "X-Device-ID": device_id,
                "X-Authorization": f"Bearer {token}",
                "X-Boot-ID": "boot01",
                "X-Frame-ID": str(frame_id),
                "X-Capture-Uptime-Ms": "1000",
                "X-Runout-State": "present",
                "X-Filament-Pulse-Age-Ms": "100",
                "X-Tangle-State": "normal",
                "X-alarm-acknowledged": "false",
            },
        )


    # 1. Default state: both monitors inactive.
    assert send_frame("client01", "token-one").status_code == 409
    assert send_frame("client02", "token-two").status_code == 409
    assert len(received_frames) == 0

    # 2. Start only monitor01.
    receiver.set_monitoring_state("monitor01", True)

    response = send_frame("client01", "token-one")
    assert response.status_code == 200, response.json
    assert len(received_frames) == 1

    # 3. Monitor02 must remain inactive.
    assert send_frame("client02", "token-two").status_code == 409
    assert len(received_frames) == 1

    # 4. Wrong credentials must fail.
    assert send_frame("client01", "wrong-token").status_code == 401
    assert len(received_frames) == 1

    # 5. End monitoring on monitor01.
    receiver.set_monitoring_state("monitor01", False)

    response = send_frame("client01", "token-one", frame_id=2)
    assert response.status_code == 409
    assert len(received_frames) == 1

    # 6. Both monitors can operate independently.
    receiver.set_monitoring_state("monitor02", True)

    response = send_frame("client02", "token-two")
    assert response.status_code == 200, response.json
    assert len(received_frames) == 2
    assert received_frames[-1].device_id == "client02"

    print("ALL FRAME MONITORING GUARD TESTS PASSED")

