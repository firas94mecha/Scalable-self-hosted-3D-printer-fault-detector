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

# Test 3: checking ESP processing time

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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.

## ESP serial output
rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)
configsip: 0, SPIWP:0xee
clk_drv:0x00,q_drv:0x00,d_drv:0x00,cs0_drv:0x00,hd_drv:0x00,wp_drv:0x00
mode:DIO, clock div:1
load:0x3fff0030,len:4876
ho 0 tail 12 room 4
load:0x40078000,len:16560
load:0x40080400,len:3500
entry 0x400805b4
STARTING SERIAL INITIALIZATION TEST

Scanning Wi-Fi networks...
0: TEST_NETWORK RSSI=-50
1: MTS-ROUTER RSSI=-86
2: NEARBY_NETWORK_04 RSSI=-90
3: NEARBY_NETWORK_03 RSSI=-91
4: NEARBY_NETWORK_01 RSSI=-91
5: MTS_Router_D4040F RSSI=-93
6: denya_nuta_IoT RSSI=-93
7: denya_nuta RSSI=-94
8: TP-Link_FOR RSSI=-96
WiFi connecting.............................................
WiFi connected
IP: 192.0.2.45
Boot ID: C559E6939C5838DE
filamet run-out sensor reading: 0 filamet motion sensor reading: 0
 filamet tangle sensor reading: 0
E (8950) gpio: gpio_install_isr_service(537): GPIO isr service already installed
Camera initialized successfully!
Frame: 1
0
Reading sensors time: 64 Micros
Frame capturing time: 192058 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP transport error: connection refused
HTTP post time: 3004398 Micros
Request denied
Frame: 2
0
Reading sensors time: 70 Micros
Frame capturing time: 102374 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP transport error: connection refused
HTTP post time: 3004212 Micros
Request denied
Frame: 3
0
Reading sensors time: 65 Micros
Frame capturing time: 102790 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":3,"status":"accepted"}

HTTP post time: 7238122 Micros
Request accepted
Frame: 4
0
Reading sensors time: 67 Micros
Frame capturing time: 117287 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":4,"status":"accepted"}

HTTP post time: 929852 Micros
Request accepted
Frame: 5
0
Reading sensors time: 67 Micros
Frame capturing time: 57 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":5,"status":"accepted"}

HTTP post time: 4169452 Micros
Request accepted
Frame: 6
0
Reading sensors time: 67 Micros
Frame capturing time: 143774 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP transport error: send payload failed
HTTP post time: 30244156 Micros
Request denied
Frame: 7
0
Reading sensors time: 70 Micros
Frame capturing time: 127383 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":7,"status":"accepted"}

HTTP post time: 19359058 Micros
Request accepted
Frame: 8
0
Reading sensors time: 67 Micros
Frame capturing time: 149647 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":8,"status":"accepted"}

HTTP post time: 6692768 Micros
Request accepted
Frame: 9
0
Reading sensors time: 83 Micros
Frame capturing time: 103051 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":9,"status":"accepted"}

HTTP post time: 2406984 Micros
Request accepted
Frame: 10
0
Reading sensors time: 66 Micros
Frame capturing time: 278 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP transport error: send payload failed
HTTP post time: 30361519 Micros
Request denied
Frame: 11
0
Reading sensors time: 69 Micros
Frame capturing time: 72108 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":11,"status":"accepted"}

HTTP post time: 4643092 Micros
Request accepted
Frame: 12
0
Reading sensors time: 69 Micros
Frame capturing time: 153741 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":12,"status":"accepted"}

HTTP post time: 23405920 Micros
Request accepted
Frame: 13
0
Reading sensors time: 67 Micros
Frame capturing time: 100597 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":13,"status":"accepted"}

HTTP post time: 1921193 Micros
Request accepted
Frame: 14
0
Reading sensors time: 67 Micros
Frame capturing time: 57 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":14,"status":"accepted"}

HTTP post time: 8501318 Micros
Request accepted
Frame: 15
0
Reading sensors time: 67 Micros
Frame capturing time: 113368 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":15,"status":"accepted"}

HTTP post time: 2436744 Micros
Request accepted
Frame: 16
0
Reading sensors time: 66 Micros
Frame capturing time: 65 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":16,"status":"accepted"}

HTTP post time: 3828305 Micros
Request accepted
Frame: 17
0
Reading sensors time: 67 Micros
Frame capturing time: 81268 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":17,"status":"accepted"}

HTTP post time: 1545448 Micros
Request accepted
Frame: 18
0
Reading sensors time: 66 Micros
Frame capturing time: 106 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":18,"status":"accepted"}

HTTP post time: 798424 Micros
Request accepted
Frame: 19
0
Reading sensors time: 67 Micros
Frame capturing time: 120 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":19,"status":"accepted"}

HTTP post time: 752300 Micros
Request accepted
Frame: 20
0
Reading sensors time: 66 Micros
Frame capturing time: 69 Micros
Metadata URL: http://192.0.2.1:8080/api/v1/frames
HTTP status code: 200
Server response: {"boot_id":"C559E6939C5838DE","device_id":"printer-client-01","duplicate":false,"frame_id":20,"status":"accepted"}

HTTP post time: 3282310 Micros
Request accepted

## Analysis
Sensor acquisition is not a significant contributor to frame-processing latency. HTTP transmission currently dominates total frame cycle time and exhibits substantial variability, including failures and delays of approximately 20–30 seconds. Camera acquisition is also variable, but its measured duration is generally much smaller than the HTTP operation.

# Test 4: more detailed HTTP request timing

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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.

## ESP serial output
0: TEST_NETWORK RSSI=-49
1: NEARBY_NETWORK_09 RSSI=-79
2: MTS-ROUTER RSSI=-85
3: NEARBY_NETWORK_04 RSSI=-87
4: NEARBY_NETWORK_08 RSSI=-88
5: NEARBY_NETWORK_03 RSSI=-90
6: NEARBY_NETWORK_01 RSSI=-94
7: NEARBY_NETWORK_07 RSSI=-96
WiFi connecting............
WiFi connected
IP: 192.0.2.45
Boot ID: 0E2CE32D980584D9
filamet run-out sensor reading: 0 filamet motion sensor reading: 0
 filamet tangle sensor reading: 0
E (5833) gpio: gpio_install_isr_service(537): GPIO isr service already installed
Camera initialized successfully!
Frame: 1
0
HTTP setup time (http.begin(networkClient, url)): 206 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1176 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002660 Micros
HTTP transport error: connection refused
HTTP post time: 3015753 Micros
Request denied
Frame: 2
0
HTTP setup time (http.begin(networkClient, url)): 155 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1116 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002393 Micros
HTTP transport error: connection refused
HTTP post time: 3015268 Micros
Request denied
Frame: 3
0
HTTP setup time (http.begin(networkClient, url)): 152 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1124 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3001896 Micros
HTTP transport error: connection refused
HTTP post time: 3014766 Micros
Request denied
Frame: 4
0
HTTP setup time (http.begin(networkClient, url)): 154 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1116 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002789 Micros
HTTP transport error: connection refused
HTTP post time: 3015661 Micros
Request denied
Frame: 5
0
HTTP setup time (http.begin(networkClient, url)): 154 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1116 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002774 Micros
HTTP transport error: connection refused
HTTP post time: 3015647 Micros
Request denied
Frame: 6
0
HTTP setup time (http.begin(networkClient, url)): 154 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1112 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002320 Micros
HTTP transport error: connection refused
HTTP post time: 3015187 Micros
Request denied
Frame: 7
0
HTTP setup time (http.begin(networkClient, url)): 152 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1115 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002183 Micros
HTTP transport error: connection refused
HTTP post time: 3015049 Micros
Request denied
Frame: 8
0
HTTP setup time (http.begin(networkClient, url)): 159 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1113 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002014 Micros
HTTP transport error: connection refused
HTTP post time: 3014889 Micros
Request denied
Frame: 9
0
HTTP setup time (http.begin(networkClient, url)): 171 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1142 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002603 Micros
HTTP transport error: connection refused
HTTP post time: 3015488 Micros
Request denied
Frame: 10
0
HTTP setup time (http.begin(networkClient, url)): 153 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1121 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002455 Micros
HTTP transport error: connection refused
HTTP post time: 3015324 Micros
Request denied
Frame: 11
0
HTTP setup time (http.begin(networkClient, url)): 155 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1123 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 3002226 Micros
HTTP transport error: connection refused
HTTP post time: 3015093 Micros
Request denied
Frame: 12
0
HTTP setup time (http.begin(networkClient, url)): 155 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1123 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 542742 Micros
HTTP status code: 200
Server response: {"boot_id":"0E2CE32D980584D9","device_id":"printer-client-01","duplicate":false,"frame_id":12,"status":"accepted"}

HTTP post time: 567683 Micros
Request accepted
Frame: 13
0
HTTP setup time (http.begin(networkClient, url)): 158 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 12180 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 410551 Micros
HTTP status code: 200
Server response: {"boot_id":"0E2CE32D980584D9","device_id":"printer-client-01","duplicate":false,"frame_id":13,"status":"accepted"}

HTTP post time: 443363 Micros
Request accepted
Frame: 14
0
HTTP setup time (http.begin(networkClient, url)): 155 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 12130 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 2504638 Micros
HTTP status code: 200
Server response: {"boot_id":"0E2CE32D980584D9","device_id":"printer-client-01","duplicate":false,"frame_id":14,"status":"accepted"}

HTTP post time: 2531277 Micros
Request accepted
Frame: 15
0
HTTP setup time (http.begin(networkClient, url)): 156 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 12166 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 811637 Micros
HTTP status code: 200
Server response: {"boot_id":"0E2CE32D980584D9","device_id":"printer-client-01","duplicate":false,"frame_id":15,"status":"accepted"}

HTTP post time: 838743 Micros
Request accepted
Frame: 16
0
HTTP setup time (http.begin(networkClient, url)): 155 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 12178 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 1472628 Micros
HTTP status code: 200
Server response: {"boot_id":"0E2CE32D980584D9","device_id":"printer-client-01","duplicate":false,"frame_id":16,"status":"accepted"}

HTTP post time: 1499399 Micros
Request accepted
Frame: 17
0
HTTP setup time (http.begin(networkClient, url)): 156 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 12133 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 5434692 Micros
HTTP status code: 200
Server response: {"boot_id":"0E2CE32D980584D9","device_id":"printer-client-01","duplicate":false,"frame_id":17,"status":"accepted"}

HTTP post time: 5459612 Micros
Request accepted
Frame: 18
0
HTTP setup time (http.begin(networkClient, url)): 159 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1128 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 23775159 Micros
HTTP status code: 200
Server response: {"boot_id":"0E2CE32D980584D9","device_id":"printer-client-01","duplicate":false,"frame_id":18,"status":"accepted"}

HTTP post time: 23803891 Micros
Request accepted
Frame: 19
0
HTTP setup time (http.begin(networkClient, url)): 158 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 1125 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 2055458 Micros
HTTP status code: 200
Server response: {"boot_id":"0E2CE32D980584D9","device_id":"printer-client-01","duplicate":false,"frame_id":19,"status":"accepted"}

HTTP post time: 2086384 Micros
Request accepted
Frame: 20
0
HTTP setup time (http.begin(networkClient, url)): 155 Micros
HTTP request construction time (http.setConnectTimeout; setTimeout; addHeader): 12181 Micros
HTTP post time (http.POST(frame->buf, frame->len)): 36702864 Micros
HTTP transport error: send payload failed
HTTP post time: 36715784 Micros
Request denied

## conclusion
Frames 1–11:

HTTP POST ≈ 3.002 s
HTTP transport error: connection refused

This is remarkably consistent.

That strongly suggests the ESP32 is repeatedly hitting the 3-second connection timeout.
After the server starts responding, the HTTP POST times are still highly variable:

Frame 12   0.543 s
Frame 13   0.411 s
Frame 14   2.505 s
Frame 15   0.812 s
Frame 16   1.473 s
Frame 17   5.435 s
Frame 18  23.775 s
Frame 19   2.055 s
Frame 20  36.703 s  FAILED

That is not normal enough to simply call this "ESP32 processing time."

And frame 18 is particularly interesting:

HTTP POST: 23,775,159 µs
HTTP status code: 200

The server eventually accepted it, but the ESP32 spent almost 24 seconds inside POST().

Frame 20 is even more interesting:

HTTP POST: 36,702,864 µs
send payload failed

# Test 5: more detailed HTTP request timing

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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.

## ESP serial output
0: TEST_NETWORK RSSI=-49
1: NEARBY_NETWORK_09 RSSI=-81
2: NEARBY_NETWORK_08 RSSI=-87
3: MTS-ROUTER RSSI=-89
4: NEARBY_NETWORK_03 RSSI=-90
5: NEARBY_NETWORK_04 RSSI=-90
6: NEARBY_NETWORK_07 RSSI=-94
7: TP-Link_FOR RSSI=-94
8: NEARBY_NETWORK_01 RSSI=-94
WiFi connecting.......................
WiFi connected
IP: 192.0.2.45
Boot ID: BADCCE4372510863
filamet run-out sensor reading: 0 filamet motion sensor reading: 0
 filamet tangle sensor reading: 0
E (7133) gpio: gpio_install_isr_service(537): GPIO isr service already installed
Camera initialized successfully!
Frame: 1
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002594 Micros
JPEG size: 38910 bytes
HTTP transport error: connection refused
HTTP post time: 3015708 Micros
Request denied
Frame: 2
0
HTTP post time (http.POST(frame->buf, frame->len)): 1656437 Micros
JPEG size: 127799 bytes
HTTP status code: 200
HTTP post time: 1662933 Micros
Request accepted
Frame: 3
0
HTTP post time (http.POST(frame->buf, frame->len)): 1339748 Micros
JPEG size: 88261 bytes
HTTP status code: 200
HTTP post time: 1348222 Micros
Request accepted
Frame: 4
0
HTTP post time (http.POST(frame->buf, frame->len)): 30155193 Micros
JPEG size: 81565 bytes
HTTP transport error: send payload failed
HTTP post time: 30168021 Micros
Request denied
Frame: 5
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002769 Micros
JPEG size: 78921 bytes
HTTP transport error: connection refused
HTTP post time: 3015548 Micros
Request denied
Frame: 6
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002775 Micros
JPEG size: 78690 bytes
HTTP transport error: connection refused
HTTP post time: 3015549 Micros
Request denied
Frame: 7
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002517 Micros
JPEG size: 88921 bytes
HTTP transport error: connection refused
HTTP post time: 3015291 Micros
Request denied
Frame: 8
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002203 Micros
JPEG size: 90670 bytes
HTTP transport error: connection refused
HTTP post time: 3014997 Micros
Request denied
Frame: 9
0
HTTP post time (http.POST(frame->buf, frame->len)): 3001977 Micros
JPEG size: 90826 bytes
HTTP transport error: connection refused
HTTP post time: 3014747 Micros
Request denied
Frame: 10
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002735 Micros
JPEG size: 90898 bytes
HTTP transport error: connection refused
HTTP post time: 3015548 Micros
Request denied
Frame: 11
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002482 Micros
JPEG size: 90827 bytes
HTTP transport error: connection refused
HTTP post time: 3015255 Micros
Request denied
Frame: 12
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002191 Micros
JPEG size: 90787 bytes
HTTP transport error: connection refused
HTTP post time: 3014990 Micros
Request denied
Frame: 13
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002011 Micros
JPEG size: 91114 bytes
HTTP transport error: connection refused
HTTP post time: 3014811 Micros
Request denied
Frame: 14
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002645 Micros
JPEG size: 90580 bytes
HTTP transport error: connection refused
HTTP post time: 3015436 Micros
Request denied
Frame: 15
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002446 Micros
JPEG size: 90716 bytes
HTTP transport error: connection refused
HTTP post time: 3015217 Micros
Request denied
Frame: 16
0
HTTP post time (http.POST(frame->buf, frame->len)): 32782237 Micros
JPEG size: 90626 bytes
HTTP transport error: send payload failed
HTTP post time: 32795037 Micros
Request denied
Frame: 17
0
HTTP post time (http.POST(frame->buf, frame->len)): 30571699 Micros
JPEG size: 90751 bytes
HTTP transport error: send payload failed
HTTP post time: 30584503 Micros
Request denied
Frame: 18
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002795 Micros
JPEG size: 90639 bytes
HTTP transport error: connection refused
HTTP post time: 3015597 Micros
Request denied
Frame: 19
0
HTTP post time (http.POST(frame->buf, frame->len)): 30401724 Micros
JPEG size: 91023 bytes
HTTP transport error: send payload failed
HTTP post time: 30414522 Micros
Request denied
Frame: 20
0
HTTP post time (http.POST(frame->buf, frame->len)): 3002746 Micros
JPEG size: 90803 bytes
HTTP transport error: connection refused
HTTP post time: 3015526 Micros
Request denied

## conclusion
JPEG size is not the cause

Failure type A
HTTP transport error: connection refused
HTTP POST ≈ 3.002 s

This means the request didn't successfully establish the connection to the HTTP server.

Failure type B
HTTP transport error: send payload failed
HTTP POST ≈ 30–33 s


# Test 6: TCP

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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.

## sudo tcpdump -i <interface> -nn -tttt host 192.0.2.45 and port 8080 output
20:45:52.828900 IP 192.0.2.1.8080 > 192.0.2.45.61024: Flags [.], ack 44900, win 65535, length 0
20:45:52.858490 IP 192.0.2.45.61024 > 192.0.2.1.8080: Flags [.], seq 44900:46336, ack 1, win 5760, length 1436: HTTP
20:45:52.858510 IP 192.0.2.1.8080 > 192.0.2.45.61024: Flags [.], ack 46336, win 65535, length 0
20:45:52.860867 IP 192.0.2.45.61024 > 192.0.2.1.8080: Flags [P.], seq 46336:47772, ack 1, win 5760, length 1436: HTTP
20:45:52.860934 IP 192.0.2.1.8080 > 192.0.2.45.61024: Flags [.], ack 47772, win 65535, length 0
20:45:52.867743 IP 192.0.2.45.61024 > 192.0.2.1.8080: Flags [.], seq 47772:49208, ack 1, win 5760, length 1436: HTTP
20:45:52.908613 IP 192.0.2.1.8080 > 192.0.2.45.61024: Flags [.], ack 49208, win 65535, length 0
20:45:53.201602 IP 192.0.2.45.61024 > 192.0.2.1.8080: Flags [.], seq 50644:52080, ack 1, win 5760, length 1436: HTTP
20:45:53.201632 IP 192.0.2.1.8080 > 192.0.2.45.61024: Flags [.], ack 49208, win 65535, options [nop,nop,sack 1 {50644:52080}], length 0
20:45:53.201644 IP 192.0.2.45.61024 > 192.0.2.1.8080: Flags [P.], seq 52080:53516, ack 1, win 5760, length 1436: HTTP
20:45:53.201653 IP 192.0.2.1.8080 > 192.0.2.45.61024: Flags [.], ack 49208, win 65535, options [nop,nop,sack 1 {50644:53516}], length 0
20:45:55.092173 IP 192.0.2.45.61024 > 192.0.2.1.8080: Flags [.], seq 49208:50644, ack 1, win 5760, length 1436: HTTP
20:45:55.092217 IP 192.0.2.1.8080 > 192.0.2.45.61024: Flags [.], ack 53516, win 65535, length 0
20:45:55.094452 IP 192.0.2.45.61023 > 192.0.2.1.8080: Flags [.], seq 3256:4692, ack 1, win 5760, length 1436: HTTP
20:45:55.094474 IP 192.0.2.1.8080 > 192.0.2.45.61023: Flags [.], ack 4692, win 65535, length 0
20:45:55.265628 IP 192.0.2.45.61023 > 192.0.2.1.8080: Flags [.], seq 6128:7564, ack 1, win 5760, length 1436: HTTP
20:45:55.265656 IP 192.0.2.1.8080 > 192.0.2.45.61023: Flags [.], ack 4692, win 65535, options [nop,nop,sack 1 {6128:7564}], length 0
20:45:55.265668 IP 192.0.2.45.61024 > 192.0.2.1.8080: Flags [.], seq 53516:54952, ack 1, win 5760, length 1436: HTTP
20:45:55.265680 IP 192.0.2.1.8080 > 192.0.2.45.61024: Flags [.], ack 54952, win 65535, length 0

## conclusion
TCP-level analysis showed packet reordering and retransmission during HTTP payload transmission. In one observed connection, the server received later TCP segments while an earlier segment was missing and explicitly reported the out-of-order data using TCP SACK. The missing segment was retransmitted approximately 1.9 seconds later. This demonstrates that the large HTTP POST delays are associated with TCP transmission problems rather than ESP32 sensor processing or JPEG payload size alone. The exact source of the packet loss or delay has not yet been isolated.


# Test 7: TCP through router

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

## configuration
client and server are connected via router, distance between client and router is 1.5 m. server is connected to router via Ethernet cable. disconnected ESP32 external antenna.

## output
The server timestamps are:

05:54:34
05:54:36   +2 s
05:54:40   +4 s
05:54:42   +2 s
05:54:46   +4 s
05:54:48   +2 s
05:54:51   +3 s
05:54:55   +4 s
05:54:58   +3 s
05:55:01   +3 s
05:55:05   +4 s
05:55:13   +8 s   ← suspicious
05:55:17   +4 s
05:55:20   +3 s
05:55:23   +3 s
05:55:25   +2 s
05:55:31   +6 s   ← suspicious
05:55:32   +1 s
05:55:39   +7 s   ← suspicious
05:55:44   +5 s

## conclusion
The conventional router path is capable of completing 20/20 JPEG uploads successfully, even with the ESP32 antenna disconnected. However, tcpdump still shows occasional TCP out-of-order delivery and retransmission/recovery delays, so the underlying transmission remains inefficient. The ESP32 being merely warm makes severe thermal overheating less likely, but does not establish the cause. The next controlled experiment should use a very small HTTP payload to determine whether the abnormal behavior is specific to sustained JPEG transmission.

# Test 8: Tiny jpeg image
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

## configuration
client and server are connected via router, distance between client and router is 1.5 m. server is connected to router via Ethernet cable. 
disconnected ESP32 external antenna.
used FRAMESIZE_QQVGA for image (160*120 px)

## output
 some requests are extremely fast


06:21:46.174354  HTTP headers
06:21:46.194035  first JPEG segment
06:21:46.206905  second JPEG segment
06:21:46.207465  HTTP 200

some requests are slow!

06:21:43.169632  HTTP headers
06:21:43.169653  server ACKs headers

            ~2.49 seconds

06:21:45.659221  first JPEG segment
06:21:45.669250  second JPEG segment
06:21:45.670004  HTTP 200

That means the problem is not simply "large JPEG takes a long time to transmit."
The ESP32 sends the HTTP headers, the server acknowledges them, and then there is a ~2.5-second pause before the tiny JPEG payload starts.

In the previous large-JPEG capture we saw things like:
later TCP segment arrives
        ↓
missing earlier segment
        ↓
SACK
        ↓
retransmission
        ↓
continue

With QQVGA, the payload itself is clean.

## conclusion
The large-JPEG transmission problem was at least partly a consequence of sustained transmission, but the QQVGA test shows that there is also a separate intermittent delay before the payload transmission begins.
The question now becomes:

Why does the ESP32 sometimes wait ~2–2.5 seconds before sending the JPEG after it has already sent the HTTP headers?

# Test 8: Tiny jpeg image but back to ubuntu hotspot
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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.
disconnected ESP32 external antenna.
used FRAMESIZE_QQVGA for image (160*120 px)

## output
 | Approx. time | TCP connection | Flask | ESP32    |
| ------------ | -------------: | ----- | -------- |
| 13:34:12     |          64687 | 200   | Frame 3  |
| 13:34:12     |          64688 | 200   | Frame 4  |
| 13:34:15     |          64689 | 200   | Frame 5  |
| 13:34:18     |          64690 | 200   | Frame 6  |
| 13:34:21     |          64691 | 200   | Frame 7  |
| 13:34:24     |          64692 | 200   | Frame 8  |
| 13:34:27     |          64693 | 200   | Frame 9  |
| 13:34:30     |          64694 | 200   | Frame 10 |
| 13:34:33     |          64695 | 200   | Frame 11 |
| 13:34:45     |          64698 | 200   | Frame 14 |
| 13:34:45     |          64699 | 200   | Frame 15 |
| 13:34:51     |          64701 | 200   | Frame 17 |
| 13:34:57     |          64703 | 200   | Frame 19 |
| 13:35:00     |          64704 | 200   | Frame 20 |

At 13:34:51 we see:

64700 → SYN
server → SYN-ACK
64700 → RST

while immediately afterward:

64701 → SYN
server → SYN-ACK
64701 → HTTP POST
server → HTTP 200

## conclusion
So the current evidence points much more strongly toward an intermittent TCP connection-establishment/client behavior problem, rather than Flask, ROS, YOLO, or JPEG processing.
And we have an important clue: at least two failed connection attempts are followed by an RST generated by the ESP32 itself after receiving the server's SYN-ACK.
I would now investigate why the ESP32 is creating/abandoning these TCP connections, rather than changing the server.

# Test 9: Tiny jpeg image but back to ubuntu hotspot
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

## configuration
redid the same test twice!
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.
disconnected ESP32 external antenna.
used FRAMESIZE_QQVGA for image (160*120 px)

## output
no TCP reset!
## conclusion 
The evidence currently points to an intermittent connection-establishment problem somewhere between the ESP32 Wi-Fi/TCP stack and the Ubuntu hotspot, rather than an application-layer problem.

# Test 10: Isolating HTTP request from TCP connetion processes 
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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.
disconnected ESP32 external antenna.
used FRAMESIZE_QQVGA for image (160*120 px)
used wifi connecting function instead of the whole HTTP request function:
bool sendFullData(
    const FilamentSensorStatus& status,
    const camera_fb_t* frame,
    uint32_t frameId,
    unsigned long capture_up_time_Ms
) {

    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("Wi-Fi disconnected");
        return false;
    }

    WiFiClient client;

    unsigned long start = micros();

    bool connected = client.connect(SERVER_HOST, SERVER_PORT);

    unsigned long elapsed = micros() - start;

    Serial.print("TCP connect time: ");
    Serial.print(elapsed);
    Serial.println(" us");

    if (!connected) {
        Serial.println("TCP connection failed");
        client.stop();
        return false;
    }

    Serial.println("TCP connection successful");

    client.stop();

    return true;
}

## ESP output
rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)
configsip: 0, SPIWP:0xee
clk_drv:0x00,q_drv:0x00,d_drv:0x00,cs0_drv:0x00,hd_drv:0x00,wp_drv:0x00
mode:DIO, clock div:1
load:0x3fff0030,len:4876
ho 0 tail 12 room 4
load:0x40078000,len:16560
load:0x40080400,len:3500
entry 0x400805b4
STARTING SERIAL INITIALIZATION TEST

Scanning Wi-Fi networks...
0: TEST_NETWORK RSSI=-47
1: NEARBY_NETWORK_09 RSSI=-69
2: NEARBY_NETWORK_03 RSSI=-82
3: NEARBY_NETWORK_01 RSSI=-84
4: ASUS-TOLIK RSSI=-92
5: NEARBY_NETWORK_08 RSSI=-94
6: NEARBY_NETWORK_04 RSSI=-95
7: MTS_Router_D4040F RSSI=-97
8: TP-Link_FOR RSSI=-98
WiFi connecting...............................................
WiFi connected
IP: 192.0.2.45
Boot ID: E31C42EE57199CF1
E (9521) gpio: gpio_install_isr_service(537): GPIO isr service already installed
Camera initialized successfully!
Frame: 1
0
TCP connect time: 3003245 us
TCP connection failed
Request denied
Frame: 2
0
TCP connect time: 3002444 us
TCP connection failed
Request denied
Frame: 3
0
TCP connect time: 310631 us
TCP connection successful
Request accepted
Frame: 4
0
TCP connect time: 15705 us
TCP connection successful
Request accepted
Frame: 5
0
TCP connect time: 696662 us
TCP connection successful
Request accepted
Frame: 6
0
TCP connect time: 5472 us
TCP connection successful
Request accepted
Frame: 7
0
TCP connect time: 26583 us
TCP connection successful
Request accepted
Frame: 8
0
TCP connect time: 390307 us
TCP connection successful
Request accepted
Frame: 9
0
TCP connect time: 3001499 us
TCP connection failed
Request denied
Frame: 10
0
TCP connect time: 7916 us
TCP connection successful
Request accepted
Frame: 11
0
TCP connect time: 33132 us
TCP connection successful
Request accepted
Frame: 12
0
TCP connect time: 12200 us
TCP connection successful
Request accepted
Frame: 13
0
TCP connect time: 3002514 us
TCP connection failed
Request denied
Frame: 14
0
TCP connect time: 97965 us
TCP connection successful
Request accepted
Frame: 15
0
TCP connect time: 3897 us
TCP connection successful
Request accepted
Frame: 16
0
TCP connect time: 1142759 us
TCP connection successful
Request accepted
Frame: 17
0
TCP connect time: 23719 us
TCP connection successful
Request accepted
Frame: 18
0
TCP connect time: 95618 us
TCP connection successful
Request accepted
Frame: 19
0
TCP connect time: 28926 us
TCP connection successful
Request accepted
Frame: 20
0
TCP connect time: 253137 us
TCP connection successful
Request accepted


Frame 1 → TCP connect: 3003 ms → failed
Frame 2 → TCP connect: 3002 ms → failed
Frame 3 → 311 ms → successful
Frame 4 → 15 ms → successful
Frame 5 → 697 ms → successful
Frame 6 → 5 ms → successful
...
Frame 9 → 3001 ms → failed
Frame 13 → 3002 ms → failed

## conclusion 
The HTTP layer is not the root cause.
WiFiClient.connect() itself is sometimes taking the entire 3-second connection timeout and returning false.
We now have three layers:

Wi-Fi association
       ↓
TCP connection       ← current problem
       ↓
HTTP
       ↓
Flask

# Test 11: Isolating HTTP request from TCP connetion processes (more detailed serial output)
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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.
disconnected ESP32 external antenna.
used FRAMESIZE_QQVGA for image (160*120 px)
used wifi connecting function instead of the whole HTTP request function:
bool sendFullData(
    const FilamentSensorStatus& status,
    const camera_fb_t* frame,
    uint32_t frameId,
    unsigned long capture_up_time_Ms
) {

    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("Wi-Fi disconnected");
        return false;
    }

    WiFiClient client;

    Serial.print("WiFi status before connect: ");
    Serial.println(WiFi.status());

    Serial.print("Local IP: ");
    Serial.println(WiFi.localIP());

    Serial.print("RSSI: ");
    Serial.println(WiFi.RSSI());

    Serial.print("Free heap: ");
    Serial.println(ESP.getFreeHeap());

    Serial.print("Free PSRAM: ");
    Serial.println(ESP.getFreePsram());

    unsigned long start = micros();

    bool connected = client.connect(SERVER_HOST, SERVER_PORT);

    unsigned long elapsed = micros() - start;

    Serial.print("TCP connect time: ");
    Serial.print(elapsed);
    Serial.println(" us");

    Serial.print("Local port: ");
    Serial.println(client.localPort());

    Serial.print("Client connected(): ");
    Serial.println(client.connected() ? "true" : "false");

    if (!connected) {
        Serial.println("TCP connection failed");
        client.stop();
        return false;
    }

    Serial.println("TCP connection successful");

    client.stop();

    return true;
}

## ESP output
□�x����������x����□�����x□�xx□�x��x�x�x��□�□x□�□�□x□x��xxxxx�x��ets Jul 29 2019 12:21:46

rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)
configsip: 0, SPIWP:0xee
clk_drv:0x00,q_drv:0x00,d_drv:0x00,cs0_drv:0x00,hd_drv:0x00,wp_drv:0x00
mode:DIO, clock div:1
load:0x3fff0030,len:4876
ho 0 tail 12 room 4
load:0x40078000,len:16560
load:0x40080400,len:3500
entry 0x400805b4
STARTING SERIAL INITIALIZATION TEST

Scanning Wi-Fi networks...
0: TEST_NETWORK RSSI=-46
1: NEARBY_NETWORK_09 RSSI=-69
2: NEARBY_NETWORK_03 RSSI=-82
3: NEARBY_NETWORK_01 RSSI=-85
4: ASUS-TOLIK RSSI=-89
5: MTS_Router_D4040F RSSI=-90
6: NEARBY_NETWORK_08 RSSI=-90
7: TP-Link_FOR RSSI=-91
8: 13 RSSI=-95
9: NEARBY_NETWORK_04 RSSI=-95
WiFi connecting.............................
WiFi connected
IP: 192.0.2.45
Boot ID: A3E2465898DEF490
E (7722) gpio: gpio_install_isr_service(537): GPIO isr service already installed
Camera initialized successfully!
Frame: 1
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -46
Free heap: 179516
Free PSRAM: 4181980
TCP connect time: 3003167 us
Local port: 0
Client connected(): false
TCP connection failed
Request denied
Frame: 2
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -51
Free heap: 179104
Free PSRAM: 4181980
TCP connect time: 8499 us
Local port: 60208
Client connected(): true
TCP connection successful
Request accepted
Frame: 3
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 178820
Free PSRAM: 4181980
TCP connect time: 4037 us
Local port: 60209
Client connected(): true
TCP connection successful
Request accepted
Frame: 4
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 178560
Free PSRAM: 4181980
TCP connect time: 12438 us
Local port: 60210
Client connected(): true
TCP connection successful
Request accepted
Frame: 5
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 178300
Free PSRAM: 4181980
TCP connect time: 8524 us
Local port: 60211
Client connected(): true
TCP connection successful
Request accepted
Frame: 6
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 178040
Free PSRAM: 4181980
TCP connect time: 6647 us
Local port: 60212
Client connected(): true
TCP connection successful
Request accepted
Frame: 7
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 177780
Free PSRAM: 4181980
TCP connect time: 22459 us
Local port: 60213
Client connected(): true
TCP connection successful
Request accepted
Frame: 8
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 177520
Free PSRAM: 4181980
TCP connect time: 18034 us
Local port: 60214
Client connected(): true
TCP connection successful
Request accepted
Frame: 9
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 177260
Free PSRAM: 4181980
TCP connect time: 13418 us
Local port: 60215
Client connected(): true
TCP connection successful
Request accepted
Frame: 10
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -51
Free heap: 177000
Free PSRAM: 4181980
TCP connect time: 11229 us
Local port: 60216
Client connected(): true
TCP connection successful
Request accepted
Frame: 11
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 176740
Free PSRAM: 4181980
TCP connect time: 5633 us
Local port: 60217
Client connected(): true
TCP connection successful
Request accepted
Frame: 12
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -48
Free heap: 176480
Free PSRAM: 4181980
TCP connect time: 3002524 us
Local port: 0
Client connected(): false
TCP connection failed
Request denied
Frame: 13
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -50
Free heap: 176200
Free PSRAM: 4181980
TCP connect time: 45262 us
Local port: 60219
Client connected(): true
TCP connection successful
Request accepted
Frame: 14
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -50
Free heap: 176220
Free PSRAM: 4181980
TCP connect time: 10898 us
Local port: 60220
Client connected(): true
TCP connection successful
Request accepted
Frame: 15
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -50
Free heap: 175960
Free PSRAM: 4181980
TCP connect time: 31644 us
Local port: 60221
Client connected(): true
TCP connection successful
Request accepted
Frame: 16
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 175700
Free PSRAM: 4181980
TCP connect time: 5385 us
Local port: 60222
Client connected(): true
TCP connection successful
Request accepted
Frame: 17
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -52
Free heap: 175440
Free PSRAM: 4181980
TCP connect time: 35681 us
Local port: 60223
Client connected(): true
TCP connection successful
Request accepted
Frame: 18
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -51
Free heap: 175180
Free PSRAM: 4181980
TCP connect time: 5113 us
Local port: 60224
Client connected(): true
TCP connection successful
Request accepted
Frame: 19
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -46
Free heap: 174920
Free PSRAM: 4181980
TCP connect time: 3002505 us
Local port: 0
Client connected(): false
TCP connection failed
Request denied
Frame: 20
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -46
Free heap: 174968
Free PSRAM: 4181980
TCP connect time: 3002486 us
Local port: 0
Client connected(): false
TCP connection failed
Request denied


## Analysis 
1. Wi-Fi itself looks healthy
2. Memory is not suddenly collapsing
3. The tcpdump is the really important part

Look at frame 1 / port 60207.

The ESP32 sends:

60207 → 8080  SYN

and Ubuntu immediately responds:

8080 → 60207  SYN-ACK

That's only about 39 microseconds later.

But the ESP32 never sends the expected ACK for 60207.

Instead, ~180 ms later, another connection appears:

60208 → 8080 SYN
8080 → 60208 SYN-ACK
60208 → 8080 ACK

and then the ESP32 closes 60208 normally. At essentially the same moment, it resets 60207.

That is very significant.

The server is clearly responding to the connection attempt.

The problem occurs after the server sends SYN-ACK and before the ESP32 completes the TCP handshake for that socket.

4. We see the same pattern again

Frame 12 is particularly useful.

The ESP32 attempts:

60218 → SYN
Ubuntu → SYN-ACK

but doesn't ACK it.

About 87 ms later:

60219 → SYN
Ubuntu → SYN-ACK
60218 → RST
60219 → ACK
60219 → FIN

And frame 20 shows another failed connection:

60226 → SYN
Ubuntu → SYN-ACK
...
60226 → RST

So this isn't a random Flask delay.

## conclusion
The interesting mystery: why are there two TCP sockets?
ESP32 code conceptually does:
WiFiClient client;
bool connected = client.connect(SERVER_HOST, SERVER_PORT);
We expected one TCP connection attempt per frame.
But during failed attempts, tcpdump shows something like:
ESP32
  │
  ├── port 60218 → SYN
  │              ← SYN-ACK
  │              [no ACK]
  │
  └── port 60219 → SYN
                 ← SYN-ACK
                 → ACK
                 → FIN
That means two different TCP connection attempts are appearing very close together.
And this is consistent with what we saw in your previous capture too.
This is much more interesting than the earlier “maybe Wi-Fi is weak” hypothesis.

# Test 12: Isolating HTTP request from TCP connetion processes (more detailed serial output)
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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.
disconnected ESP32 external antenna.
used FRAMESIZE_QQVGA for image (160*120 px)
used wifi connecting function instead of the whole HTTP request function:
Instead of constructing the WiFiClient inside sendFullData(), create one persistent client outside the function sendFullData()

## conclusion 
The persistent WiFiClient did not solve the problem

# Test 13: detailed investigating wifi.connect() 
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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.
disconnected ESP32 external antenna.
used FRAMESIZE_QQVGA for image (160*120 px)
used wifi connecting function instead of the whole HTTP request function:
bool sendFullData(
    const FilamentSensorStatus& status,
    const camera_fb_t* frame,
    uint32_t frameId,
    unsigned long capture_up_time_Ms
) {

    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("Wi-Fi disconnected");
        return false;
    }

    Serial.print("WiFi status before connect: ");
    Serial.println(WiFi.status());

    Serial.print("Local IP: ");
    Serial.println(WiFi.localIP());

    Serial.print("RSSI: ");
    Serial.println(WiFi.RSSI());

    Serial.print("Free heap: ");
    Serial.println(ESP.getFreeHeap());

    Serial.print("Free PSRAM: ");
    Serial.println(ESP.getFreePsram());

    unsigned long start = micros();

    Serial.print("Before connect: ");
    Serial.println(micros());
    bool connected = client.connect(SERVER_HOST, SERVER_PORT);
    Serial.print("connect() returned: ");
    Serial.println(micros());

    Serial.print("connected = ");
    Serial.println(connected);

    Serial.print("client.connected() = ");
    Serial.println(client.connected());

    unsigned long elapsed = micros() - start;

    Serial.print("TCP connect time: ");
    Serial.print(elapsed);
    Serial.println(" us");

    Serial.print("Local port: ");
    Serial.println(client.localPort());

    Serial.print("Client connected(): ");
    Serial.println(client.connected() ? "true" : "false");

    if (!connected) {
        Serial.println("TCP connection failed");
        client.stop();
        return false;
    }

    Serial.println("TCP connection successful");

    delay(5000);
    client.stop();

    return true;
}

## esp output
STARTING SERIAL INITIALIZATION TEST

Scanning Wi-Fi networks...
0: TEST_NETWORK RSSI=-47
1: NEARBY_NETWORK_09 RSSI=-74
2: NEARBY_NETWORK_03 RSSI=-83
3: NEARBY_NETWORK_01 RSSI=-84
4: NEARBY_NETWORK_04 RSSI=-87
WiFi connecting...........
WiFi connected
IP: 192.0.2.45
Boot ID: C22579F611F8838A
E (5335) gpio: gpio_install_isr_service(537): GPIO isr service already installed
Camera initialized successfully!
Frame: 1
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -47
Free heap: 179896
Free PSRAM: 4182000
Before connect: 5552734
connect() returned: 8431879
connected = 1
client.connected() = 1
TCP connect time: 2879388 us
Local port: 62758
Client connected(): true
TCP connection successful
Request accepted
Frame: 2
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -54
Free heap: 179008
Free PSRAM: 4182000
Before connect: 13469066
connect() returned: 13486225
connected = 1
client.connected() = 1
TCP connect time: 17386 us
Local port: 62759
Client connected(): true
TCP connection successful
Request accepted
Frame: 3
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 178608
Free PSRAM: 4182000
Before connect: 18526997
connect() returned: 18578166
connected = 1
client.connected() = 1
TCP connect time: 51405 us
Local port: 62760
Client connected(): true
TCP connection successful
Request accepted
Frame: 4
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -54
Free heap: 178692
Free PSRAM: 4182000
Before connect: 23624958
connect() returned: 23637003
connected = 1
client.connected() = 1
TCP connect time: 12263 us
Local port: 62761
Client connected(): true
TCP connection successful
Request accepted
Frame: 5
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 178432
Free PSRAM: 4182000
Before connect: 28682928
connect() returned: 28715425
connected = 1
client.connected() = 1
TCP connect time: 32717 us
Local port: 62762
Client connected(): true
TCP connection successful
Request accepted
Frame: 6
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 178172
Free PSRAM: 4182000
Before connect: 33761211
connect() returned: 33772201
connected = 1
client.connected() = 1
TCP connect time: 11224 us
Local port: 62763
Client connected(): true
TCP connection successful
Request accepted
Frame: 7
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 177912
Free PSRAM: 4182000
Before connect: 38818869
connect() returned: 38833518
connected = 1
client.connected() = 1
TCP connect time: 14880 us
Local port: 62764
Client connected(): true
TCP connection successful
Request accepted
Frame: 8
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 177652
Free PSRAM: 4182000
Before connect: 43876847
connect() returned: 43880212
connected = 1
client.connected() = 1
TCP connect time: 14610 us
Local port: 62765
Client connected(): true
TCP connection successful
Request accepted
Frame: 9
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 177188
Free PSRAM: 4182000
Before connect: 48914827
connect() returned: 48928735
connected = 1
client.connected() = 1
TCP connect time: 14135 us
Local port: 62766
Client connected(): true
TCP connection successful
Request accepted
Frame: 10
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 177132
Free PSRAM: 4182000
Before connect: 53972812
connect() returned: 53975882
connected = 1
client.connected() = 1
TCP connect time: 14290 us
Local port: 62767
Client connected(): true
TCP connection successful
Request accepted
Frame: 11
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -54
Free heap: 176872
Free PSRAM: 4182000
Before connect: 59010794
connect() returned: 59017341
connected = 1
client.connected() = 1
TCP connect time: 6772 us
Local port: 62768
Client connected(): true
TCP connection successful
Request accepted
Frame: 12
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 176612
Free PSRAM: 4182000
Before connect: 64068772
connect() returned: 64082355
connected = 1
client.connected() = 1
TCP connect time: 13816 us
Local port: 62769
Client connected(): true
TCP connection successful
Request accepted
Frame: 13
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 176352
Free PSRAM: 4182000
Before connect: 69126744
connect() returned: 69136678
connected = 1
client.connected() = 1
TCP connect time: 10159 us
Local port: 62770
Client connected(): true
TCP connection successful
Request accepted
Frame: 14
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 175952
Free PSRAM: 4182000
Before connect: 74184719
connect() returned: 76812738
connected = 1
client.connected() = 1
TCP connect time: 2628246 us
Local port: 62771
Client connected(): true
TCP connection successful
Request accepted
Frame: 15
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -54
Free heap: 175480
Free PSRAM: 4182000
Before connect: 81861648
connect() returned: 81982211
connected = 1
client.connected() = 1
TCP connect time: 120806 us
Local port: 62772
Client connected(): true
TCP connection successful
Request accepted
Frame: 16
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -54
Free heap: 175368
Free PSRAM: 4182000
Before connect: 87019925
connect() returned: 87022931
connected = 1
client.connected() = 1
TCP connect time: 14227 us
Local port: 62773
Client connected(): true
TCP connection successful
Request accepted
Frame: 17
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 175312
Free PSRAM: 4182000
Before connect: 92057566
connect() returned: 92222987
connected = 1
client.connected() = 1
TCP connect time: 165654 us
Local port: 62774
Client connected(): true
TCP connection successful
Request accepted
Frame: 18
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -54
Free heap: 174960
Free PSRAM: 4182000
Before connect: 97275558
connect() returned: 97280110
connected = 1
client.connected() = 1
TCP connect time: 15810 us
Local port: 62775
Client connected(): true
TCP connection successful
Request accepted
Frame: 19
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -54
Free heap: 175312
Free PSRAM: 4182000
Before connect: 102313468
connect() returned: 102322514
connected = 1
client.connected() = 1
TCP connect time: 9274 us
Local port: 62776
Client connected(): true
TCP connection successful
Request accepted
Frame: 20
WiFi status before connect: 3
Local IP: 192.0.2.45
RSSI: -53
Free heap: 175100
Free PSRAM: 4182000
Before connect: 107371444
connect() returned: 107408716
connected = 1
client.connected() = 1
TCP connect time: 37505 us
Local port: 62777
Client connected(): true
TCP connection successful
Request accepted

## conclusion 
The ESP32 TCP stack has completed the TCP handshake, but WiFiClient.connect() is nevertheless blocking for ~3 seconds.

The intermittent delay occurs at or below the ESP32 TCP/IP/Wi-Fi networking layer. In abnormal cases, the ESP32 receives the server's SYN-ACK but delays sending the final ACK, causing WiFiClient.connect() to block for seconds.
The ESP32's WiFiClient.connect() call is sometimes waiting internally despite the TCP packets being exchanged on the network.

The problem could therefore be somewhere between:

ESP32 application
      ↓
WiFiClient.connect()
      ↓
lwIP TCP state
      ↓
ESP32 Wi-Fi driver
      ↓
802.11
      ↓
Ubuntu

## Current diagnosis
Wi-Fi association        → healthy
Channel stability        → healthy
BSSID stability          → healthy
RSSI                     → good
PSRAM                     → healthy
Heap                      → gradually decreasing, but not exhausted
Ubuntu TCP server         → responds immediately
SYN transmission          → working
SYN-ACK transmission      → working
ESP32 final ACK            → sometimes delayed, sometimes fast
WiFiClient.connect()      → sometimes blocks ~3 s despite network activity
Flask/HTTP                 → not implicated

# Test 14: detailed investigating wifi.connect() 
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

## configuration
connecting to ubuntu hotspot "TEST_NETWORK", distance between client and server 30 cm.
disconnected ESP32 external antenna.
used FRAMESIZE_QQVGA for image (160*120 px)
bypassed wificlient.connect():

bbool sendFullData(
    const FilamentSensorStatus& status,
    const camera_fb_t* frame,
    uint32_t frameId,
    unsigned long capture_up_time_Ms
) {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("Wi-Fi disconnected");
        return false;
    }

    Serial.print("WiFi status: ");
    Serial.println(WiFi.status());

    Serial.print("IP: ");
    Serial.println(WiFi.localIP());

    Serial.print("RSSI: ");
    Serial.println(WiFi.RSSI());

    int sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);

    if (sock < 0) {
        Serial.println("socket() failed");
        Serial.print("errno: ");
        Serial.println(errno);
        return false;
    }

    struct sockaddr_in serverAddr;
    memset(&serverAddr, 0, sizeof(serverAddr));

    serverAddr.sin_family = AF_INET;
    serverAddr.sin_port = htons(SERVER_PORT);

    if (inet_pton(AF_INET, SERVER_HOST, &serverAddr.sin_addr) != 1) {
        Serial.println("Invalid server IP");

        close(sock);
        return false;
    }

    unsigned long start = micros();

    Serial.println("Before native connect()");

    int result = connect(
        sock,
        (struct sockaddr*)&serverAddr,
        sizeof(serverAddr)
    );

    unsigned long elapsed = micros() - start;

    Serial.println("After native connect()");

    Serial.print("connect result: ");
    Serial.println(result);

    Serial.print("TCP connect time: ");
    Serial.print(elapsed);
    Serial.println(" us");

    if (result < 0) {
        Serial.println("TCP connection failed");

        Serial.print("errno: ");
        Serial.println(errno);

        close(sock);
        return false;
    }

    Serial.println("TCP connection successful");

    delay(5000);

    close(sock);

    return true;
}

## esp output
□�x����������x����□�����x□�xx□�x��x�x�x��□�□x□�□�□x□x��xxxxx�x��ets Jul 29 2019 12:21:46

rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)
configsip: 0, SPIWP:0xee
clk_drv:0x00,q_drv:0x00,d_drv:0x00,cs0_drv:0x00,hd_drv:0x00,wp_drv:0x00
mode:DIO, clock div:1
load:0x3fff0030,len:4876
ho 0 tail 12 room 4
load:0x40078000,len:16560
load:0x40080400,len:3500
entry 0x400805b4
STARTING SERIAL INITIALIZATION TEST

Scanning Wi-Fi networks...
0: TEST_NETWORK RSSI=-49
1: NEARBY_NETWORK_09 RSSI=-77
2: NEARBY_NETWORK_03 RSSI=-84
3: NEARBY_NETWORK_01 RSSI=-86
4: TP-Link_FOR RSSI=-89
5: ASUS-TOLIK RSSI=-92
6: NEARBY_NETWORK_04 RSSI=-92
7: MTS-ROUTER RSSI=-93
WiFi connecting.......................
WiFi connected
IP: 192.0.2.45
Boot ID: AFBF8996CE95F727
E (6730) gpio: gpio_install_isr_service(537): GPIO isr service already installed
Camera initialized successfully!
Frame: 1
WiFi status: 3
IP: 192.0.2.45
RSSI: -49
Before native connect()
After native connect()
connect result: 0
TCP connect time: 3034964 us
TCP connection successful
Request accepted
Frame: 2
WiFi status: 3
IP: 192.0.2.45
RSSI: -53
Before native connect()
After native connect()
connect result: 0
TCP connect time: 17582 us
TCP connection successful
Request accepted
Frame: 3
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 11540 us
TCP connection successful
Request accepted
Frame: 4
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 15916 us
TCP connection successful
Request accepted
Frame: 5
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 11820 us
TCP connection successful
Request accepted
Frame: 6
WiFi status: 3
IP: 192.0.2.45
RSSI: -53
Before native connect()
After native connect()
connect result: 0
TCP connect time: 35745 us
TCP connection successful
Request accepted
Frame: 7
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 26116 us
TCP connection successful
Request accepted
Frame: 8
WiFi status: 3
IP: 192.0.2.45
RSSI: -53
Before native connect()
After native connect()
connect result: 0
TCP connect time: 14905 us
TCP connection successful
Request accepted
Frame: 9
WiFi status: 3
IP: 192.0.2.45
RSSI: -53
Before native connect()
After native connect()
connect result: 0
TCP connect time: 10375 us
TCP connection successful
Request accepted
Frame: 10
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 12974 us
TCP connection successful
Request accepted
Frame: 11
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 8563 us
TCP connection successful
Request accepted
Frame: 12
WiFi status: 3
IP: 192.0.2.45
RSSI: -53
Before native connect()
After native connect()
connect result: 0
TCP connect time: 16212 us
TCP connection successful
Request accepted
Frame: 13
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 193957 us
TCP connection successful
Request accepted
Frame: 14
WiFi status: 3
IP: 192.0.2.45
RSSI: -53
Before native connect()
After native connect()
connect result: 0
TCP connect time: 3476 us
TCP connection successful
Request accepted
Frame: 15
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 15062 us
TCP connection successful
Request accepted
Frame: 16
WiFi status: 3
IP: 192.0.2.45
RSSI: -53
Before native connect()
After native connect()
connect result: 0
TCP connect time: 11931963 us
TCP connection successful
Request accepted
Frame: 17
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 2485 us
TCP connection successful
Request accepted
Frame: 18
WiFi status: 3
IP: 192.0.2.45
RSSI: -55
Before native connect()
After native connect()
connect result: 0
TCP connect time: 6603 us
TCP connection successful
Request accepted
Frame: 19
WiFi status: 3
IP: 192.0.2.45
RSSI: -55
Before native connect()
After native connect()
connect result: 0
TCP connect time: 7593 us
TCP connection successful
Request accepted
Frame: 20
WiFi status: 3
IP: 192.0.2.45
RSSI: -54
Before native connect()
After native connect()
connect result: 0
TCP connect time: 6322 us
TCP connection successful
Request accepted

## conclusion
The native BSD connect() reproduces the problem, so WiFiClient is not the culprit.
Your application
      │
      ▼
native BSD socket connect()
      │
      ▼
lwIP TCP/IP
      │
      ▼
ESP-IDF Wi-Fi stack/driver
      │
      ▼
802.11

And the problem still exists.

# Test 15: downgrade the Arduino core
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

## configuration
Previouse
Arduino 3.3.8
      ↓
ESP-IDF 5.5.4
      ↓
3-second / 12-second TCP delays


TEST
Arduino 3.2.x
      ↓
ESP-IDF 5.4
      ↓
same firmware
same ESP32
same AP
same Ubuntu
same native socket test


## esp output
ets Jul 29 2019 12:21:46

rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)
configsip: 0, SPIWP:0xee
clk_drv:0x00,q_drv:0x00,d_drv:0x00,cs0_drv:0x00,hd_drv:0x00,wp_drv:0x00
mode:DIO, clock div:1
load:0x3fff0030,len:4888
load:0x40078000,len:16516
load:0x40080400,len:4
load:0x40080404,len:3476
entry 0x400805b4

=== ESP32 SYSTEM INFO ===
ESP-IDF SDK: v5.4.1-1-g2f7dcd862a-dirty
Chip model: ESP32-D0WD-V3
Chip revision: 301
Arduino ESP32 core: 3.2.0
=========================
STARTING SERIAL INITIALIZATION TEST

Scanning Wi-Fi networks...
0: TEST_NETWORK RSSI=-44
1: NEARBY_NETWORK_09 RSSI=-76
2: NEARBY_NETWORK_03 RSSI=-81
3: NEARBY_NETWORK_01 RSSI=-85
4: NEARBY_NETWORK_04 RSSI=-92
5: NEARBY_NETWORK_08 RSSI=-93
6: 13 RSSI=-94
7: MTS-ROUTER RSSI=-94
8: SNR-CPE-9F84 RSSI=-94
9: MTSRouter_27AA RSSI=-94
WiFi connecting.......................
WiFi connected
IP: 192.0.2.45
Boot ID: A3D3EE0D686A566F
E (7131) gpio: gpio_install_isr_service(502): GPIO isr service already installed
Camera initialized successfully!
Frame: 1
WiFi status: 3
IP: 192.0.2.45
RSSI: -43
Before native connect()
After native connect()
connect result: 0
TCP connect time: 6559739 us
TCP connection successful
Request accepted
Frame: 2
WiFi status: 3
IP: 192.0.2.45
RSSI: -48
Before native connect()
After native connect()
connect result: 0
TCP connect time: 5921166 us
TCP connection successful
Request accepted
Frame: 3
WiFi status: 3
IP: 192.0.2.45
RSSI: -48
Before native connect()
After native connect()
connect result: 0
TCP connect time: 3056507 us
TCP connection successful
Request accepted
Frame: 4
WiFi status: 3
IP: 192.0.2.45
RSSI: -47
Before native connect()
After native connect()
connect result: 0
TCP connect time: 1296115 us
TCP connection successful
Request accepted
Frame: 5
WiFi status: 3
IP: 192.0.2.45
RSSI: -48
Before native connect()
After native connect()
connect result: 0
TCP connect time: 5837075 us
TCP connection successful
Request accepted
Frame: 6
WiFi status: 3
IP: 192.0.2.45
RSSI: -51
Before native connect()
After native connect()
connect result: 0
TCP connect time: 3211 us
TCP connection successful
Request accepted
Frame: 7
WiFi status: 3
IP: 192.0.2.45
RSSI: -46
Before native connect()
After native connect()
connect result: 0
TCP connect time: 6242701 us
TCP connection successful
Request accepted
Frame: 8
WiFi status: 3
IP: 192.0.2.45
RSSI: -49
Before native connect()
After native connect()
connect result: 0
TCP connect time: 1298651 us
TCP connection successful
Request accepted
Frame: 9
WiFi status: 3
IP: 192.0.2.45
RSSI: -48
Before native connect()
After native connect()
connect result: 0
TCP connect time: 137660 us
TCP connection successful
Request accepted
Frame: 10
WiFi status: 3
IP: 192.0.2.45
RSSI: -46
Before native connect()
After native connect()
connect result: 0
TCP connect time: 9741830 us
TCP connection successful
Request accepted
Frame: 11
WiFi status: 3
IP: 192.0.2.45
RSSI: -46
Before native connect()
After native connect()
connect result: 0
TCP connect time: 3162886 us
TCP connection successful
Request accepted
Frame: 12
WiFi status: 3
IP: 192.0.2.45
RSSI: -51
Before native connect()
After native connect()
connect result: 0
TCP connect time: 7302 us
TCP connection successful
Request accepted
Frame: 13
WiFi status: 3
IP: 192.0.2.45
RSSI: -50
Before native connect()
After native connect()
connect result: 0
TCP connect time: 70378 us
TCP connection successful
Request accepted
Frame: 14
WiFi status: 3
IP: 192.0.2.45
RSSI: -45
Before native connect()
After native connect()
connect result: 0
TCP connect time: 5713856 us
TCP connection successful
Request accepted
Frame: 15
WiFi status: 3
IP: 192.0.2.45
RSSI: -46
Before native connect()
After native connect()
connect result: 0
TCP connect time: 2960764 us
TCP connection successful
Request accepted
Frame: 16
WiFi status: 3
IP: 192.0.2.45
RSSI: -47
Before native connect()
After native connect()
connect result: 0
TCP connect time: 3058734 us
TCP connection successful
Request accepted
Frame: 17
WiFi status: 3
IP: 192.0.2.45
RSSI: -45
Before native connect()
After native connect()
connect result: 0
TCP connect time: 3051382 us
TCP connection successful
Request accepted
Frame: 18
WiFi status: 3
IP: 192.0.2.45
RSSI: -46
Before native connect()
After native connect()
connect result: 0
TCP connect time: 2862423 us
TCP connection successful
Request accepted
Frame: 19
WiFi status: 3
IP: 192.0.2.45
RSSI: -47
Before native connect()
After native connect()
connect result: 0
TCP connect time: 3158955 us
TCP connection successful
Request accepted
Frame: 20
WiFi status: 3
IP: 192.0.2.45
RSSI: -49
Before native connect()
After native connect()
connect result: 0
TCP connect time: 82338 us
TCP connection successful
Request accepted

## conclusion
downgrading from Arduino-ESP32 3.3.8 / IDF 5.5.4 to 3.2.0 / IDF 5.4.1 did not solve it.

# Test 16: USing another ESP32-CAM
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

## configuration
Used another ESP32-CAM (a one with malfunctioning ESPRAM, so the camera saved the buffer in DRAM)
tested saving frame in DRAM on the current ESP32-CAM, too.

## observation
Healthy board + PSRAM framebuffer

→ multi-second delays

Damaged-PSRAM board + DRAM framebuffer

→ mostly fast, but still multi-second delays

Healthy board + DRAM framebuffer

→ still multi-second delays

Therefore:

Camera framebuffer location alone is not the root cause.

# Test 17: removing camera and sensor reading processes  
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

## configuration
using the working ESP32-CAM, commented code that responsible for camera capture and sensor reading.

## observation
the TCP test still shows variable latency, but the behavior is dramatically different:

Frame	TCP connect
1	14.5 ms
2	17.0 ms
3	233 ms
4	179 ms
5	15.3 ms
6	32.3 ms
7	4.8 ms
8	8.5 ms
9	22.2 ms
10	3.2 ms
11	141 ms
12	19.6 ms
13	8.6 ms
14	4.1 ms
15	22.3 ms
16	14.2 ms
17	103.6 ms
18	4.1 ms
19	21.7 ms
20	3.3 ms

So:

No multi-second TCP stalls occurred in this 20-connection run.

That's a major change from the previous tests where we saw seconds-long connect() calls and even an ~18-second failure.

## caonclusion
1. There is a baseline ESP32 Wi-Fi/TCP latency problem
Even with essentially nothing running, the ESP32 sometimes takes tens or hundreds of milliseconds to complete the TCP handshake.
2. The camera/sensor workload appears to make the problem substantially worse

# Test 18: removing camera and sensor reading processes (comparing the 2 ESP32)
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

## configuration
using the working ESP32-CAM and the broken SPRAM ESP, commented code that responsible for camera capture and sensor reading.

## observation
Original ESP32

50 connections produced:

normal: ~3–30 ms
several: 100–400 ms
Frame 27: 2.75 s
Frame 37: 3.00 s
Frame 48: 17.88 s

So the original board has a very heavy long-tail latency problem.

Damaged-PSRAM ESP32

50 connections produced:

overwhelmingly ~3–6 ms
a few around 6–10 ms
one ~77.6 ms
no multi-second delays at all

That's an enormous difference.

The broken-PSRAM board is actually behaving much more consistently for TCP despite having a damaged PSRAM chip.

## caonclusion
1. There is a baseline ESP32 Wi-Fi/TCP latency problem
Even with essentially nothing running, the ESP32 sometimes takes tens or hundreds of milliseconds to complete the TCP handshake.
2. The camera/sensor workload appears to make the problem substantially worse

# Test 19: using 1 TCP connection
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

## configuration
using the working ESP32-CAM, commented code that responsible for camera capture and sensor reading.
removed bool connected = client.connect(SERVER_HOST, SERVER_PORT); outside of sendFullData() function.

## caonclusion
solved the issue, needs further testing with the whole system turned on.


