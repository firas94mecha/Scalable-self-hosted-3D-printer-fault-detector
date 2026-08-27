# Basic spaghetti detector
Server part of the Fault-Detector.


## YOLO model
model: yolov(?) 
classes: OK, Spaghetti.

## Purpose of the server
- Run HTTP receiver to get data from clients.
- Pass the images to vision_module.
- Pass detection results and sensor state to decision making module.

## Project structure
software/ 
---└── server/ 
------├── vision_module/ 
------├── receiver/ 
------├── README.md 
------└── requirements.txt 


## Create and activate the virtual environment
### Windows 
cd software\server
py -m venv .venv
.venv\Scripts\activate

### Ubuntu
cd software/server
python3 -m venv .venv
source .venv/bin/activate

## Install requirements
need to have requirements.txt file with 
Flask>=3.1,<4
numpy==2.5.1
ultralytics==8.4.116
torch==2.13.0
opencv-python==5.0.0.93

in it.
### windows
py -m pip install -r requirements.txt
### Ubuntu
python3 -m pip install -r requirements.txt

## Run 
to run the server at whole (HTTP request listener + vision module)
### Windows
E:\Scalable-self-hosted-3D-printer-fault-detector\software\server\.venv\Scripts\activate
py -m flask --app E:\Scalable-self-hosted-3D-printer-fault-detector\software\server\receiver\receiver run --host=0.0.0.0 --port=8080


### Ubuntu
source .venv/bin/activate
cd receiver
python3 -m flask --app receiver run --host=0.0.0.0 --port=8080





