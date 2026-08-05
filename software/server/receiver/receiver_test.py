from flask import Flask, request
from pathlib import Path
import re

app = Flask(__name__) # app represents the HTTP application.
# according to communication contract
FRAME_ENDPOINT = "/api/v1/metadata-test"
MAX_METADATA_BYTES = 1_048_576
ALLOWED_RUNOUT_STATES = {
    "unknown",
    "present",
    "absent",
}
ALLOWED_MOTION_STATES = {
    "unknown",
    "moving",
    "stopped",
}
REQUIRED_HEADERS = (
    "X-Device-ID",
    "X-Boot-ID",
    "X-Frame-ID",
    "X-Capture-Uptime-Ms",
    "X-Runout-State",
    "X-Motion-State",
)


app.config["MAX_CONTENT_LENGTH"] = MAX_METADATA_BYTES # Flask provides MAX_CONTENT_LENGTH to limit how much request data it will read;
# oversized requests can be rejected as 413 Payload Too Large.

def error_response(error_name: str, status_code: int):
    """Return one consistent JSON error format."""
    # TODO

@app.post(FRAME_ENDPOINT) # The decorator means: When the server receives POST /api/v1/frames, call receive_frame().
def receive_frame():
    # check for missing headers
    missing_headers = [name for name in REQUIRED_HEADERS if request.headers.get(name) is None]
    if missing_headers:
        return {
            "status": "error",
            "error": "missing_required_headers",
            "missing": missing_headers,
        }, 400

    # validate Content-Type
    # Prefer request.mimetype over comparing the complete Content-Type string because it represents the parsed media type.
    if request.mimetype != "text/plain":
        return {
            "status": "error",
            "error": "unsupported_media_type",
        }, 415

    # read header values
    device_id = request.headers.get("X-Device-ID")
    boot_id = request.headers.get("X-Boot-ID")
    frame_id_text = request.headers.get("X-Frame-ID")
    uptime_text = request.headers.get("X-Capture-Uptime-Ms")
    runout_state = request.headers.get("X-Runout-State")
    motion_state = request.headers.get("X-Motion-State")

    # parse numeric values
    try:
        frame_id = int(frame_id_text)
        capture_uptime_ms = int(uptime_text)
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
    if runout_state not in ALLOWED_RUNOUT_STATES:
        return {
            "status": "error",
            "error": "invalid_runout_state",
        }, 422
    if motion_state not in ALLOWED_MOTION_STATES:
        return {
            "status": "error",
            "error": "invalid_motion_state",
        }, 422

    # Your filenames may contain the device and boot identifiers, so validate them before using them.
    IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
    if not IDENTIFIER_PATTERN.fullmatch(device_id):
        return {
            "status": "error",
            "error": "invalid_device_id",
        }, 422

    if not IDENTIFIER_PATTERN.fullmatch(boot_id):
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

    if declared_length > MAX_METADATA_BYTES:
        return {
            "status": "error",
            "error": "image_too_large",
        }, 413

    # Read the meta text bytes
    meta_text_bytes = request.get_data(cache=False, as_text=False)

    # validate the actual size
    if len(meta_text_bytes) != declared_length:
        return {
            "status": "error",
            "error": "content_length_mismatch",
        }, 400

    # Log the received sample
    app.logger.info(
        "frame received device=%s boot=%s frame=%d "
        "bytes=%d runout=%s motion=%s uptime_ms=%d",
        device_id,
        boot_id,
        frame_id,
        len(meta_text_bytes),
        runout_state,
        motion_state,
        capture_uptime_ms,
    )
    # Expected console output:
    # frame received device=printer-client-01 boot=a14f92c7
    # frame=127 bytes=42731 runout=present motion=moving
    # uptime_ms=583400


    return {
        "status": "accepted",
        "device_id": device_id,
        "boot_id": boot_id,
        "frame_id": frame_id,
        "duplicate": False,
    }, 200

# This ensures the ESP32 receives JSON rather than Flask’s default HTML error page.
@app.errorhandler(413)
def handle_payload_too_large(error):
    return {
        "status": "error",
        "error": "image_too_large",
    }, 413
