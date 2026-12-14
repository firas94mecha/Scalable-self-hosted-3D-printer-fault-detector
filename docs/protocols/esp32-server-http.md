# ESP32-CAM to Server HTTP Protocol
## 1. Purpose

This document defines the HTTP communication contract between an ESP32-CAM sensor client and the Ubuntu server.

This describes the current implementation, including changes introduced since the original MVP. The contract specifies:

- Who initiates communication
- HTTP method and endpoint
- Request headers
- Request body format
- Sensor-state values
- Response format
- HTTP status codes
- Timeout and retry behavior
- Image-size limits
- Protocol versioning

The objective is to allow the ESP32 firmware and Ubuntu receiver to be implemented independently while remaining compatible.

ESP32-CAM
    │
    │ HTTP request following the contract
    ▼
Ubuntu receiver
    │
    │ HTTP response following the contract
    ▼
ESP32-CAM

## 2. Scope
### Included
- Device bearer-token authentication and monitoring-state polling
- One JPEG image
- Runout sensor state
- Motion sensor state
- Device identification
- Basic timing/frame identification

### Excluded
- Fault-detection result
- Printer pause commands
- Klipper/Moonraker
- Streaming video
- ROS 2 message definitions
- Remote configuration
- Firmware updates
- Web UI user authentication

## 3. Roles and communication flow

### Client
EPS32-CAM

### Server
Ubuntu HTTP receiver

### Communication initiator
The ESP32-CAM initiates all HTTP requests. 
The Ubuntu server does not connect to the ESP32-CAM to request a frame.

#### Communication flow
ESP32 captures a frame
    ↓
ESP32 reads sensor states
    ↓
ESP32 sends HTTP POST
    ↓
Ubuntu server validates it
    ↓
Server responds

This is suitable because:
- The ESP32 knows when a sample is ready.
- The server can receive data from multiple future clients.
- The ESP32 does not need to expose an incoming HTTP server.

## 4. Protocol version

### HTTP transport version
HTTP/1.1

### Application protocol version
The application contract is versioned through the endpoint path:

/api/v1/frames

An incompatible future contract must use a new path, for example:

/api/v2/frames

Minor implementation changes that do not alter the documented request or response format do not require a new protocol version.

## 5. Server configuration example:
- Host: 192.168.1.100
- Port: 8080
- Endpoint: /api/v1/frames
Complete example URL:

http://192.168.1.100:8080/api/v1/frames

## 6. Frame upload request
Raw JPEG body plus HTTP headers. May later change to multipart request.

### HTTP method 
POST

### Request path 
/api/v1/frames

### Request format
The request uses:

HTTP headers for metadata
Raw JPEG bytes as the request body

The image is not Base64-encoded and is not embedded in JSON.

### Required headers
- Content-Type: image/jpeg The receiver accepts JPEG images only.
- X-Device-ID: This identifies the ESP32 client. it should be stable across restarts and unique among connected devices.
- X-Frame-ID: Frame sequence number within a boot (uint32 in firmware). Useful for diagnosing lost, repeated or out-of-order frames.
- X-Authorization: Bearer <device_token> (project-specific header, not Authorization).
- X-Boot-ID: Identifier generated on each configured firmware boot.
- X-Capture-Uptime-Ms: Value of millis() immediately after frame acquisition.
- X-Runout-State: Allowed values unknown/present/absent
- X-Filament-Pulse-Age-Ms: Age of the last accepted pulse in milliseconds, saturated at the unsigned 32-bit limit in current firmware.
- X-Tangle-State: Allowed values unknown/normal/tangle
- X-Alarm-Acknowledged: Allowed values true/false
- Content-Length: The exact number of JPEG bytes in the request body (equal to frame->len)

### Optional headers
- X-Filament-Pulse-Count: Boot-scoped accepted-pulse count, unsigned decimal uint64. Required for preparation-aware stuck detection in the current release. The receiver accepts omission for legacy compatibility, representing unavailable counter data rather than zero. Invalid values return 422.
Standard HTTP headers may still be added by the HTTP client library.

### Request body
The request body contains exactly frame->len JPEG bytes beginning at frame->buf
Supported image format: JPEG only
Current production sketch default: XGA (1024 × 768); VGA (640 × 480) was also used in testing. Receiver checks JPEG markers, not image dimensions.
Maximum accepted image size: 1,048,576 bytes (1 MiB)
Empty body is valid: no


## 7. Sensor-state vocabulary
### Runout state
runout = unknown -> Initial runout state at the beginnig of the client work.
runout = present -> The filament run-out sensor is switched on meaning the filament peresents.
runout = absent  -> The filament run-out sensor is switched off meaning the filament has run-out.

### Derived motion state

Motion state is derived from pulse telemetry by the server; it is not an `X-Motion-State` request header.

unknown/moving/stopped

motion = unknown -> Initial motion state at the beginnig of the client work.
motion = moving  -> Valid tachometer pulse has been accepted within the configured motion timeout.
motion = stopped -> No valid tachometer pulse has been accepted within the configured motion timeout.

### Tangle state
unknown/normal/tangle

## 8. Successful response
### Status code
200 OK
A 200 OK response means:

- All required headers were present
- Header values were valid
- The complete request body was received
- The body size matched Content-Length
- The body passed JPEG start/end marker checks
- The frame was accepted for processing in the active monitoring session
### Content-Type
application/json

### Response body
example:
{
  "status": "accepted", 
  "device_id": "printer-client-01", 
  "boot_id": "a14f92c7", 
  "frame_id": 127
}

Response header: `X-Buzzer: ON` or `X-Buzzer: OFF`.


## 9. Error responses
### 401 Unauthorized

Missing, invalid, revoked or cross-device credentials, or an unregistered device.

### 409 Conflict

Monitoring is inactive or its session changed during the upload. No frame is published.

### 400 Bad Request

Used when:

A required header is missing
A numeric header is malformed
The body length does not match Content-Length
The request cannot be parsed

Example:

{
  "status": "error",
  "error": "missing_device_id"
}
### 413 Payload Too Large

Used when the JPEG exceeds the maximum accepted size.

{
  "status": "error",
  "error": "image_too_large"
}
### 415 Unsupported Media Type

Used when Content-Type is not:

image/jpeg
{
  "status": "error",
  "error": "unsupported_media_type"
}
### 422 Unprocessable Content

Used when the request syntax is valid but an application value is unsupported.

Examples:

Unsupported runout state
Invalid device identifier
Invalid pulse count
{
  "status": "error",
  "error": "invalid_filament_pulse_count"
}
### 500 Internal Server Error

Used when an unexpected server error prevents the request from being accepted.

{
  "status": "error",
  "error": "internal_server_error"
}
### 503 Service Unavailable

Used when device credential verification is unavailable.

{
  "status": "error",
  "error": "service_unavailable"
}

## 10. Timing, timeout, and retry behavior

The current firmware configures a 3000 ms connection timeout and a 5000 ms I/O timeout. It attempts each captured frame once, releases its frame buffer and continues the loop. Failed requests may cause the HTTP client to reconnect; the firmware does not implement a per-frame retry loop. Polling is scheduled every 2000 ms and active frame capture every 3000 ms, subject to execution and network delays.

## 11. Frame identity and duplicate handling
Frame identity is the device ID, boot ID and frame ID. The current receiver does not implement duplicate-frame suppression; do not assume exactly-once delivery or a `duplicate` response field. The boot ID changes on reboot and the frame ID is scoped to the boot.

## 12. Size and format limits
Image encoding	JPEG
Resolution	XGA default; not a receiver-enforced resolution
Maximum body size	1,048,576 bytes
Minimum body size	Greater than zero
Metadata format	HTTP headers
Image transfer format	Raw binary JPEG
Base64 encoding	Not supported
Multipart request	Not supported
Video stream	Not supported

## 13. Security assumptions
Transport: HTTP over a trusted local network
Encryption: none
Authentication: per-device bearer token in `X-Authorization`
Tokens travel in plaintext; use only a trusted isolated LAN.
Internet exposure: not supported

## 14. Example request and response
POST /api/v1/frames HTTP/1.1 
Host: 192.168.1.100:8080 
Content-Type: image/jpeg 
Content-Length: 42731 
Connection: close 
X-Device-ID: printer-client-01 
X-Authorization: Bearer <device_token>
X-Boot-ID: a14f92c7 
X-Frame-ID: 127 
X-Capture-Uptime-Ms: 583400 
X-Runout-State: present 
X-Filament-Pulse-Age-Ms: 120
X-Filament-Pulse-Count: 42
X-Tangle-State: normal
X-Alarm-Acknowledged: false
[JPEG binary body: exactly 42731 bytes]

## 15. Monitoring-state polling

The device sends `GET /api/v1/devices/<device_id>/monitoring` with `X-Authorization: Bearer <device_token>`. A valid poll updates authenticated connectivity even when monitoring is inactive. The successful JSON response contains `monitoring` (`active` or `inactive`), `poll_interval_ms` (2000) and `buzzer` (`ON` or `OFF`, forced OFF while inactive). The response also includes `X-Monitoring` and `Cache-Control: no-store`. The firmware does not capture/upload frames in its normal loop while monitoring is inactive. This endpoint uses the same credentials as frame uploads (401 for rejected authentication, 503 if authentication is unavailable).

## 16. Non-goals and future extensions
Possible future protocol extensions include:

- Multipart metadata and image upload
- HTTPS
- Configurable image resolution
- Server-to-device commands
- Printer identifiers
- Firmware and hardware version fields
- Batch sensor reports
- Remote configuration
- Firmware updates

ROS 2 topics, fault-detection results, and printer-control commands must be documented in separate interfaces rather than added implicitly to this frame-upload contract.
