# ESP32-CAM to Ubuntu Transmission Verification

## Test environment
### ESP32 hardware
Board: AI-Thinker ESP32-CAM
Camera sensor: OV2640
Power supply: <actual supply>
Runout sensor pin: GPIO14
Motion sensor pin: GPIO13
Camera format: JPEG
Resolution: VGA 640×480
Send interval: 3000 ms

#### Camera configuration
config.pixel_format = PIXFORMAT_JPEG;
config.frame_size = FRAMESIZE_VGA;
config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
config.jpeg_quality = 12;
config.fb_count = 1;

### Windows
- Edition	Windows 10 Pro
- Version	22H2
- Architecture: x86_64
- Python: 3.12.3
- Flask: 3.1.3
- Receiver port: 8080

### Ubuntu
- OS: Ubuntu 24.04 LTS
- Architecture: x86_64
- Python: 3.x.x
- Flask: 3.x.x
- Receiver port: 8080

## Network topology
AI-Thinker ESP32-CAM
        |
        | Wi-Fi / HTTP
        v
Local router or access point
        |
        | Ethernet or Wi-Fi
        v
Ubuntu 24.04 receiver
192.168.x.x:8080

## Run the 20-transmission test
Open the ESP32 serial monitor.
Power-cycle or reset the ESP32 to start a clean test run.
At a three-second interval, 20 transmissions require approximately one minute.

start the reciver server: see software\server\receiver\README.md

## Serial output
WiFi connected
10.250.1.125filamet run-out sensor reading: 0 filamet motion sensor reading: 0
E (2722) gpio: gpio_install_isr_service(534): GPIO isr service already installed
Camera initialized successfully!
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":1,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":2,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":3,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":4,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":5,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":6,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":7,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":8,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":9,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":10,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":11,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":12,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":13,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":14,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":15,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":16,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":17,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":18,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":19,"status":"accepted"}

Request accepted
Frame returned
Metadata URL: http://10.250.0.143:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"testboot01","device_id":"printer-client-01","duplicate":false,"frame_id":20,"status":"accepted"}

Request accepted
Frame returned

## Server output
(.venv) E:\Scalable-self-hosted-3D-printer-fault-detector\software\server\receiver>py -m flask --app receiver run --host=0.0.0.0 --port=8080
 * Serving Flask app 'receiver'
 * Debug mode: off
WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
 * Running on all addresses (0.0.0.0)
 * Running on http://127.0.0.1:8080
 * Running on http://10.250.0.143:8080
Press CTRL+C to quit
10.250.0.42 - - [07/Aug/2026 12:47:50] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:47:52] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:47:54] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:47:57] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:00] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:03] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:07] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:10] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:12] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:15] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:18] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:21] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:24] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:27] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:30] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:33] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:36] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:39] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:42] "POST /api/v1/frames HTTP/1.1" 200 -
10.250.0.42 - - [07/Aug/2026 12:48:45] "POST /api/v1/frames HTTP/1.1" 200 -

## Summary 
## Consecutive Transmission Results

| Attempt | Frame ID | ESP HTTP status | Server accepted | JPEG saved | Result |
|---:|---:|---:|---|---|---|
| 1 | 1 | 200 | Yes | Yes | Pass |
| 2 | 2 | 200 | Yes | Yes | Pass |
| 3 | 3 | 200 | Yes | Yes | Pass |
| 4 | 4 | 200 | Yes | Yes | Pass |
| 5 | 5 | 200 | Yes | Yes | Pass |
| 6 | 6 | 200 | Yes | Yes | Pass |
| 7 | 7 | 200 | Yes | Yes | Pass |
| 8 | 8 | 200 | Yes | Yes | Pass |
| 9 | 9 | 200 | Yes | Yes | Pass |
| 10 | 10 | 200 | Yes | Yes | Pass |
| 11 | 11 | 200 | Yes | Yes | Pass |
| 12 | 12 | 200 | Yes | Yes | Pass |
| 13 | 13 | 200 | Yes | Yes | Pass |
| 14 | 14 | 200 | Yes | Yes | Pass |
| 15 | 15 | 200 | Yes | Yes | Pass |
| 16 | 16 | 200 | Yes | Yes | Pass |
| 17 | 17 | 200 | Yes | Yes | Pass |
| 18 | 18 | 200 | Yes | Yes | Pass |
| 19 | 19 | 200 | Yes | Yes | Pass |
| 20 | 20 | 200 | Yes | Yes | Pass |

- Overall result: `PASS` 