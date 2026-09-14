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
    └── server_ros/
        └── src/
            └── fault_detector_nodes/
                └── fault_detector_nodes/
                    └── filament
                        ├── README.md 
                        ├── requirements.txt 
                        ├── filament_detector.py 
                        └── __init__.py



## filament run-out detection logic
when the filament_status['runout'] attribute value turns to "absent" it means the filament is running out and turns filament_runout_detected value to true.

## filament no-feed detection logic
when the filament_status['motion'] attribute value turns to "stall" it means the filament is stopped and turns filament_stuck_detected value to true.

which provokes printing head motion detection process based on aruco center coordinates difference between consequitive 
frames, if the distance between the center of aruco in the last captured frame and one of the previuse frames (depth of 20) is bigger than the min_motion_distance then the printing head is moving and 
the printer is printeing, then the sound_filament_alarm method is called, otherwise the filament is stopped and the printer is not printing which means there is no problem.

## filament tangle detection logic
when the filament_status['tangle'] attribute value turns to "tangle" it means the filament is tangeled and turns filament_tangle_detected value to true.
