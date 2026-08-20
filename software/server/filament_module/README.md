# Basic filament detector
The filament_detector.py is the main filament faults detecting script.

## Main capability
- Detecting filament run-out. 
- Detecting filament motion.
- Detecting filament tangle.

## Purpose of the filament detector
early detection of feeding problems to prevent loosing time and materials.

## Project structure
software/ 
---└── server/ 
------└── filament_module/ 
---------├── README.md 
---------├── requirements.txt 
---------├── captures/
---------└── filament_detector.py 


## Create and activate the virtual environment
### Windows 
cd software\server\filament_module
py -m venv .venv
.venv\Scripts\activate

### Ubuntu
cd software/server/filament_module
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


## filament run-out detection logic
when the filament_status['runout'] attribute value turns to "absent" it means the filament is running out and it calls the sound_filament_alarm method.

## filament no-feed detection logic
when the filament_status['motion'] attribute value turns to "stall" it means the filament is stopped which provokes printing head motion detection process based on aruco center coordinates difference between consequitive 
frames, if the distance between the center of aruco in the last captured frame and one of the previuse frames (depth of 20) is bigger than the min_motion_distance then the printing head is moving and 
the printer is printeing, then the sound_filament_alarm method is called, otherwise the filament is stopped and the printer is not printing which means there is no problem.

## filament tangle detection logic
when the filament_status['tangle'] attribute value turns to "tangle" it means the filament is tangeled and it calls the sound_filament_alarm method.
