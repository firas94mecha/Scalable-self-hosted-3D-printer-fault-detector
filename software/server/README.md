# Server-Side Components

> Historical standalone development component, not the current ROS server installation. For Community Edition use the [server installation guide](../../docs/installation.md). The commands below describe earlier experiments and are not a supported installation path.

This directory contains the reusable Python components of the 3D printer fault detector server.

The server-side software is organized as a single Python package called `server`. Individual components are grouped into subpackages according to their responsibility.

## YOLO model
model: yolov26 
classes: OK, Spaghetti.

## Purpose of the server
- Run HTTP receiver to get data from clients.
- Pass the images to vision_module.
- Pass filament status to filamet_module.
- Pass detection results and sensor state to decision making module.

## Directory Structure

software/server/
├── server/
│   ├── __init__.py
│   ├── receiver/
│   │   ├── __init__.py
│   │   └── receiver.py
│   ├── vision_module/
│   │   ├── __init__.py
│   │   └── ai_detector.py
│   └── filament_module/
│       ├── __init__.py
│       └── filament_detector.py
├── pyproject.toml
├── requirements.txt
└── README.md

## Python Package

The server components are packaged using pyproject.toml and setuptools.

The package metadata is defined in:

pyproject.toml

The package name is:

fault-detector-server

The package is installed in editable mode during development:

python -m pip install -e .

Editable installation allows changes to the source code to be used immediately without reinstalling the package after every modification.

## Create and activate the virtual environment
### Windows 
cd software\server
py -m venv .venv
.venv\Scripts\activate

### Ubuntu
cd software/server
python3 -m venv .venv
source .venv/bin/activate

## Importing Server Components

After installing the package in editable mode, server components can be imported normally.

For example:

from server.receiver import HTTPReceiver

The receiver implementation is located internally at:

server/receiver/receiver.py

but the public import interface is:

from server.receiver import HTTPReceiver

The receiver/__init__.py file exposes the public classes of the receiver module.

## Testing the Package Import

From:

software/server/

with the virtual environment activated:

python -c "from server.receiver import HTTPReceiver; print(HTTPReceiver)"

Expected output:

<class 'server.receiver.receiver.HTTPReceiver'>

This verifies that:

Python can locate the server package.
The receiver subpackage is installed correctly.
HTTPReceiver can be imported through the public package interface.

## Why the Server Was Packaged

Previously, the ROS 2 node used a sys.path modification to locate the server code.

That approach was only a temporary development workaround because it depends on the location of the source files and becomes unreliable when ROS 2 installs the node into its own workspace.

The server components are now a proper Python package.

This allows other components, including ROS 2 nodes, to import them using normal Python imports:

from server.receiver import HTTPReceiver

without modifying sys.path.


## Install requirements
need to have requirements.txt file with the following in it:
Flask>=3.1,<4
numpy==2.5.1
ultralytics==8.4.116
torch==2.13.0
opencv-python==5.0.0.93

### windows
py -m pip install -r requirements.txt
### Ubuntu
python3 -m pip install -r requirements.txt

## Run 
to run the server at whole (HTTP request listener + vision module) got to main project folder and run:
### Windows
software/server/.venv/Scripts/activate
py -m flask --app software/server/receiver/receiver run --host=0.0.0.0 --port=8080

### Ubuntu
source software/server/.venv/bin/activate
python3 -m flask --app software/server/receiver/receiver run --host=0.0.0.0 --port=8080





