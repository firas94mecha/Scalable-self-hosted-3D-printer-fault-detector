# Basic ESP32-CAM HTTP Receiver
The receiver.py is the main server receiver.
The receiver_test.py dedicated to test ESP32-CAM sending its header without the image body. (used for issue 19).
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

// for receiver_test
POST /api/v1/metadata-test

## Required HTTP Headers
### for receiver.py
The request must include:

Content-Type: image/jpeg
X-Device-ID
X-Boot-ID
X-Frame-ID
X-Capture-Uptime-Ms
X-Runout-State
X-Motion-State
X-Tangle-State
Content-Length

### for receiver_test.py
Content-Type: text/plain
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
stall

## Required HTTP Body
### for receiver.py
imag .jpg

### for receiver_test.py
any text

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
curl -i -v --max-time 10 http://127.0.0.1:8080/api/v1/frames -H "Content-Type: image/jpeg" -H "X-Device-ID: printer-client-01" -H "X-Boot-ID: testboot01" -H "X-Frame-ID: 1" -H "X-Capture-Uptime-Ms: 1000" -H "X-Runout-State: present" -H "X-Motion-State: moving" --data-binary "@test.jpg"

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

## Why Flask
Flask is not the only possible choice. We selected it because it exposes the important HTTP concepts without requiring much framework machinery.
Your first receiver needs only:
POST /api/v1/frames
    ↓
read headers
    ↓
read raw JPEG bytes
    ↓
validate
    ↓
return JSON

## Main alternatives
## FastAPI

FastAPI is probably the strongest alternative for this project.

A similar endpoint could look conceptually like:

@app.post("/api/v1/frames")
async def receive_frame(request: Request):
    jpeg_bytes = await request.body()

FastAPI’s major advantages are:

Python type-hint integration
Automatic input validation
Automatically generated OpenAPI descriptions
Interactive API documentation
Strong support for asynchronous handlers

FastAPI can automatically validate declared parameters and generate interactive API documentation. However, when you access the raw Request body directly, that body is not automatically validated or documented in the same way as declared structured parameters.

Why we did not start with it

Your body is arbitrary JPEG bytes, while most metadata is in custom headers. We would still need custom logic for:

JPEG validation
allowed sensor values
frame identity
duplicate detection
body-size policy

FastAPI would be a reasonable later choice, especially when the API grows to include:

device registration
configuration endpoints
server status
fault events
printer control
API documentation

But at the first stage, it introduces additional concepts:

ASGI
async def
await
type-driven dependency injection
Pydantic models
automatic OpenAPI generation

Those concepts are valuable, but they can distract from learning the basic HTTP transaction first.

