#!/bin/bash

source /home/test-user/Fault-Detector/software/server_ros/.venv/bin/activate
export PYTHONPATH="/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONPATH="$VIRTUAL_ENV/lib/python3.12/site-packages:$PYTHONPATH"
python3 -m colcon build
source /home/test-user/Fault-Detector/software/server_ros/install/setup.bash
set -a
source ~/.config/fault-detector/web.env
set +a

sudo ip -4 rule add priority 8999 to 10.42.0.0/24 lookup main


