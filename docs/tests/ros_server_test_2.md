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

## Hardware Information:
- **Hardware Model:**                              Gigabyte Technology Co., Ltd. X399 AORUS PRO
- **Memory:**                                      64.0 GiB
- **Processor:**                                   AMD Ryzen™ Threadripper™ 1920X × 24
- **Graphics:**                                    NVIDIA GeForce RTX™ 2060
- **Disk Capacity:**                               3.0 TB

## Software Information:
- **Firmware Version:**                            F2
- **OS Name:**                                     Ubuntu 24.04.4 LTS
- **OS Build:**                                    (null)
- **OS Type:**                                     64-bit
- **GNOME Version:**                               46
- **Windowing System:**                            X11
- **Kernel Version:**                              Linux 7.0.0-34-generic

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
client and server are connected through mobile hotspot!

## output
### http_reciever output
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:03:34] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:03:35] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:03:38] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:03:44] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:03:50] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:04:04] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:04:07] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:04:20] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:04:41] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:04:53] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:05:00] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:05:16] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:05:27] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:05:31] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:05:41] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:06:01] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:07:59] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:08:00] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:08:05] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:08:07] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:08:25] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:08:29] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:08:33] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:08:44] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:01] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:02] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:03] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:08] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:09] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:19] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:20] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:30] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:09:35] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 203.0.113.160 - - [24/Sep/2026 22:10:29] "POST /api/v1/frames HTTP/1.1" 200 -


### /printer1/filament/telemetry

frame_id: 1
capture_uptime_ms: 7215
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 2
capture_uptime_ms: 10173
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 3
capture_uptime_ms: 13023
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 4
capture_uptime_ms: 16650
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 5
capture_uptime_ms: 19508
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 6
capture_uptime_ms: 36239
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 7
capture_uptime_ms: 40556
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 8
capture_uptime_ms: 45034
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 9
capture_uptime_ms: 55748
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 11
capture_uptime_ms: 70140
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 12
capture_uptime_ms: 73818
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 13
capture_uptime_ms: 76679
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 14
capture_uptime_ms: 79814
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 15
capture_uptime_ms: 82730
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 16
capture_uptime_ms: 90608
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 17
capture_uptime_ms: 93482
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 18
capture_uptime_ms: 101642
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 19
capture_uptime_ms: 106359
runout_state: present
motion_state: stall
tangle_state: normal

### /printer1/filament/result
frame_id: 1
capture_uptime_ms: 7215
filament_runout_detected: false
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 2
capture_uptime_ms: 10173
filament_runout_detected: false
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 3
capture_uptime_ms: 13023
filament_runout_detected: false
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 4
capture_uptime_ms: 16650
filament_runout_detected: false
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 5
capture_uptime_ms: 19508
filament_runout_detected: false
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 6
capture_uptime_ms: 36239
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 7
capture_uptime_ms: 40556
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 8
capture_uptime_ms: 45034
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 9
capture_uptime_ms: 55748
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 11
capture_uptime_ms: 70140
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 12
capture_uptime_ms: 73818
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 13
capture_uptime_ms: 76679
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 14
capture_uptime_ms: 79814
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 15
capture_uptime_ms: 82730
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 16
capture_uptime_ms: 90608
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 17
capture_uptime_ms: 93482
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 18
capture_uptime_ms: 101642
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 19
capture_uptime_ms: 106359
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---

### /printer1/fault/event
no output

