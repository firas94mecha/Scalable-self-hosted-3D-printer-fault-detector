# Test1: Filament faults (filament not moving and no aruco motion) 
## System details
### Report details
- **Date generated:**                              2026-09-24 14:56:18

### Hardware Information:
- **Hardware Model:**                              LTD Delovoy Office EVE 14 C414
- **Memory:**                                      4.0 GiB
- **Processor:**                                   Intel® Celeron® N4000 × 2
- **Graphics:**                                    Intel® UHD Graphics 600 (GLK 2)
- **Disk Capacity:**                               125.1 GB

### Software Information:
- **Firmware Version:**                            NSD-BI-14-Y116GRX500-G56B-078-C
- **OS Name:**                                     Ubuntu 24.04.4 LTS
- **OS Build:**                                    (null)
- **OS Type:**                                     64-bit
- **GNOME Version:**                               46
- **Windowing System:**                            Wayland
- **Kernel Version:**                              Linux 7.0.0-31-generic

## tested software commit
a3450f9

## run test: 
source setup.sh
ros2 launch fault_detector_nodes launch.py

## observing topics
/printer1/fault/event
/printer1/filament/result
/printer1/filament/telemetry

## client behaviour 
sends 20 http POST requests with 3 seconds between every request

## output
### /printer1/filament/telemetry
frame_id: 2
capture_uptime_ms: 12146
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 3
capture_uptime_ms: 15033
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 4
capture_uptime_ms: 18033
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 5
capture_uptime_ms: 21033
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 6
capture_uptime_ms: 24033
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 7
capture_uptime_ms: 27033
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 8
capture_uptime_ms: 30033
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 9
capture_uptime_ms: 33033
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 10
capture_uptime_ms: 36532
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 11
capture_uptime_ms: 39392
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 13
capture_uptime_ms: 72752
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 14
capture_uptime_ms: 96179
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 15
capture_uptime_ms: 99024
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 16
capture_uptime_ms: 105374
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 17
capture_uptime_ms: 108257
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 18
capture_uptime_ms: 141833
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 19
capture_uptime_ms: 144751
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 20
capture_uptime_ms: 147751
runout_state: present
motion_state: stall
tangle_state: normal
---

### /printer1/filament/result
frame_id: 2
capture_uptime_ms: 12146
filament_runout_detected: false
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 3
capture_uptime_ms: 15033
filament_runout_detected: false
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 4
capture_uptime_ms: 18033
filament_runout_detected: false
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 5
capture_uptime_ms: 21033
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 6
capture_uptime_ms: 24033
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 7
capture_uptime_ms: 27033
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 8
capture_uptime_ms: 30033
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 9
capture_uptime_ms: 33033
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 10
capture_uptime_ms: 36532
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 11
capture_uptime_ms: 39392
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 13
capture_uptime_ms: 72752
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 14
capture_uptime_ms: 96179
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 15
capture_uptime_ms: 99024
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 16
capture_uptime_ms: 105374
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 17
capture_uptime_ms: 108257
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 18
capture_uptime_ms: 141833
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 19
capture_uptime_ms: 144751
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 20
capture_uptime_ms: 147751
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---

### /printer1/fault/event
no output-

## analysis
noted the next:
1- 1 frame is lost due to HTTP error.
2- some frames takes mor that 3 seconds to arrive. it may be due the fact that this machine has no GPU so the yolo is working on CPU.
3- the stall slogic is working fine, detecting stall on the frame 5 ( after 20 seconds of stall).

## conclusion
need to redo the test on stronger PC.

# Test 2: Filament faults (filament tangle) 
## System details
### Hardware Information:
- **Hardware Model:**                              LTD Delovoy Office EVE 14 C414
- **Memory:**                                      4.0 GiB
- **Processor:**                                   Intel® Celeron® N4000 × 2
- **Graphics:**                                    Intel® UHD Graphics 600 (GLK 2)
- **Disk Capacity:**                               125.1 GB
### Software Information:
- **Firmware Version:**                            NSD-BI-14-Y116GRX500-G56B-078-C
- **OS Name:**                                     Ubuntu 24.04.4 LTS
- **OS Build:**                                    (null)
- **OS Type:**                                     64-bit
- **GNOME Version:**                               46
- **Windowing System:**                            Wayland
- **Kernel Version:**                              Linux 7.0.0-31-generic

## tested software commit
a3450f9

## run test: 
source setup.sh
ros2 launch fault_detector_nodes launch.py

## observing topics
/printer1/fault/event
/printer1/filament/result
/printer1/filament/telemetry

## client behaviour 
sends 20 http POST requests with 3 seconds between every request.
activate tangle sensor after receiving the 10th frame.

## output
### /printer1/filament/telemetry
