#!/bin/bash

source .venv/bin/activate
export PYTHONPATH="/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"
python3 -m colcon build
source install/setup.bash

