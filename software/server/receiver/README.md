# Basic ESP32-CAM HTTP Receiver

## Purpose of the receiver
- Listening for HTTP requests from ESP32-CAM clients.
- Accepting JPEG frames and filament sensor metadata.
- Validating required HTTP headers.
- Validating the JPEG request body.
- Returning clear HTTP success or error responses.
- Logging the frame ID and filament sensor states.
- Optionally saving received JPEG files for verification.

## Project structure
software/ 
---└── server/ 
------└── receiver/ 
---------├── README.md 
---------├── requirements.txt 
---------├── receiver.py 
---------└── captures/

## Supported endpoint
POST /api/v1/frames
The request body must contain raw JPEG bytes.

## Required HTTP Headers
The request must include:

Content-Type: image/jpeg
X-Device-ID
X-Boot-ID
X-Frame-ID
X-Capture-Uptime-Ms
X-Runout-State
X-Motion-State
Content-Length

Allowed runout states:

unknown
present
absent

Allowed motion states:

unknown
moving
stopped

## Create and activate the virtual environment
### Windows 
cd software\server\receiver
py -m venv .venv
.venv\Scripts\activate

### Ubuntu
cd software/server/receiver
python3 -m venv .venv
source .venv/bin/activate

## Install requirements
need to have requirements.txt file with 
Flask>=3.1,<4 
in it.
### windows
py -m pip install -r requirements.txt
### Ubuntu
python3 -m pip install -r requirements.txt

## Run 
### Windows
.venv\Scripts\activate
py -m flask --app receiver run --host=0.0.0.0 --port=8080

### Ubuntu
source .venv/bin/activate
python3 -m flask --app receiver run --host=0.0.0.0 --port=8080

## Discover the PC LAN IP
### Windows 
ipconfig

### Ubuntu
hostname -I

## Test localy with curl
Place a valid JPEG file named test.jpg inside:

software/server/receiver/

Start the receiver, then open a second terminal in the same directory.

127.0.0.1 works only when curl and the HTTP receiver run on the same computer.

### windows
curl.exe -i -v --max-time 10 http://127.0.0.1:8080/api/v1/frames -H "Content-Type: image/jpeg" -H "X-Device-ID: printer-client-01" -H "X-Boot-ID: testboot01" -H "X-Frame-ID: 1" -H "X-Capture-Uptime-Ms: 1000" -H "X-Runout-State: present" -H "X-Motion-State: moving" --data-binary "@test.jpg"

### Ubuntu 
curl -i -v --max-time 10 \ http://127.0.0.1:8080/api/v1/frames \ -H "Content-Type: image/jpeg" \ -H "X-Device-ID: printer-client-01" \ -H "X-Boot-ID: testboot01" \ -H "X-Frame-ID: 1" \ -H "X-Capture-Uptime-Ms: 1000" \ -H "X-Runout-State: present" \ -H "X-Motion-State: moving" \ --data-binary "@test.jpg"

## Where captured images are stored
PATH_TO/receiver/captured

## Example Successful Response
{ "status": "accepted", "device_id": "printer-client-01", "boot_id": "testboot01", "frame_id": 1, "duplicate": false }

## Expected HTTP Status Codes
200 OK	Frame and metadata were accepted
400 Bad Request	Required data is missing or malformed
413 Payload Too Large	JPEG exceeds the maximum accepted size
415 Unsupported Media Type	Request body is not declared as image/jpeg
422 Unprocessable Content	A sensor state or another value is unsupported
500 Internal Server Error	Unexpected receiver failure
503 Service Unavailable	Receiver is temporarily unavailable

Example error response:

{
  "status": "error",
  "error": "invalid_motion_state"
}

## Security limitation: 
- Development and integration-test service only.
- Intended for use on a trusted local network.
- No authentication.
- No encryption or HTTPS.
- Must not be exposed directly to the public internet.
- No ROS 2 integration.
- No computer-vision processing.
- No database.
- No printer-control commands.
- Flask's built-in development server is not intended for production deployment.


