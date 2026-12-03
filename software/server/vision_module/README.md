# Basic spaghetti detector

> Historical standalone development component, not the current ROS server installation. For Community Edition use the [server installation guide](../../../docs/installation.md). The commands below describe earlier experiments and are not a supported installation path.
The AI_detector.py is the main detecting script.


## YOLO model
model: yolov26 
classes: OK, Spaghetti.

## Purpose of the AI_detector
- check images sent by clients to detect spaghetti.

## Project structure
software/ 
---└── server/ 
------└── vision_module/ 
---------├── README.md 
---------├── requirements.txt 
---------├── ai_detector.py 
---------├── best.pt 
---------└── test.jpg


## Create and activate the virtual environment
### Windows 
cd software\server\vision_module
py -m venv .venv
.venv\Scripts\activate

### Ubuntu
cd software/server/vision_module
python3 -m venv .venv
source .venv/bin/activate

## Install requirements
need to have requirements.txt file with 

ultralytics==8.4.116

in it.
### windows
py -m pip install -r requirements.txt
### Ubuntu
python3 -m pip install -r requirements.txt

## Run 
### Windows
.venv\Scripts\activate


### Ubuntu
source .venv/bin/activate



