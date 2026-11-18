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

    def __init__(self, registry, on_frame_received_callback=None, credential_manager=None):
        validate_registry(registry)
        if credential_manager is None:
            raise ValueError("Device credential manager is required")

        self.credential_manager = credential_manager
        self.device_to_monitor = registry
        self.on_frame_received_callback = on_frame_received_callback

        self.last_received_at = {
            device_id: None
            for device_id in registry
        }
        self.client_status_lock = threading.Lock()

        self.app = Flask(__name__)  # app represents the HTTP application.

        self.app.config[
            "MAX_CONTENT_LENGTH"] = self.MAX_IMAGE_BYTES  # Flask provides MAX_CONTENT_LENGTH to limit how much request data it will read;

        # oversized requests can be rejected as 413 Payload Too Large.

        self.alarm_enabled = dict()
        for monitor_id in set(registry.values()):
            self.alarm_enabled[monitor_id] = "OFF"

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
                                           alarm_acknowledged=alarm_acknowledged)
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
            raise KeyError("Devise is unknown")
        with self.client_status_lock:
            last_seen_at = self.last_received_at[device_id]
        if last_seen_at is None:
            return "never_seen"
        elapsed_time = time.monotonic() - last_seen_at
        if elapsed_time <= 15:
            return "receiving"

        return "stale"

    def error_response(self, error_name: str, status_code: int):
        """Return one consistent JSON error format."""
        # TODO


if __name__ == "__main__":
    from waitress import serve
    import time

    registery = {
        "printer-client-01": "printer01",
        "printer-client-02": "printer02"
    }


    def on_frame_received(frame):
        print(
            f"Time: {time.time()} | "
            f"Device: {frame.device_id} | "
            f"Boot: {frame.boot_id} | "
            f"Frame: {frame.frame_id} | "
            f"Bytes: {len(frame.image_bytes)}",
            flush=True
        )


    http_receiver = HTTPReceiver(registery, on_frame_received)
    # client = http_receiver.app.test_client()
    serve(
        http_receiver.app,
        host="0.0.0.0",
        port=8080,
        threads=4
    )
    # http_receiver.app.run(host="0.0.0.0", port=8080)

    # jpeg = b"\xff\xd8" + b"test image" + b"\xff\xd9"
    # headers = {
    #     "X-Device-ID": "printer-client-01",
    #     "X-Boot-ID": "boot01",
    #     "X-Frame-ID": "1",
    #     "X-Capture-Uptime-Ms": "1000",
    #     "X-Runout-State": "present",
    #     "X-Filament-Pulse-Age-Ms": "100",
    #     "X-Tangle-State": "normal",
    #     "X-alarm-acknowledged": "false"
    # }
    # response = client.post(
    #     "/api/v1/frames",
    #     headers=headers,
    #     data=jpeg,
    #     content_type="image/jpeg"
    # )

    # print("HTTP Status:", response.status_code)
    # print("Response:", response.get_json())
    # print("Callback calls:", len(received_frames))
