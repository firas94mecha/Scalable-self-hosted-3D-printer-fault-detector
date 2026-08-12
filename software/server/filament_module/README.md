# Basic filament detector
The filament_detector.py is the main filament faults detecting script.

## Main capability
- Detecting filament run-out. 
- Detecting filament motion.

## Purpose of the filament detector
early detection of feeding problems to prevent loosing time and materials.

## Project structure
software/ 
---└── server/ 
------└── filament_module/ 
---------├── README.md 
---------├── requirements.txt 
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


