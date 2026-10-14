#!/bin/bash

source /home/test-user/Fault-Detector/software/server_ros/.venv/bin/activate
export PYTHONPATH="/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONPATH="$VIRTUAL_ENV/lib/python3.12/site-packages:$PYTHONPATH"
python3 -m colcon build
source /home/test-user/Fault-Detector/software/server_ros/install/setup.bash

read -rsp "Telegram bot token: " TELEGRAM_BOT_TOKEN
echo
export TELEGRAM_BOT_TOKEN
export TELEGRAM_CHAT_ID="1324319753"


