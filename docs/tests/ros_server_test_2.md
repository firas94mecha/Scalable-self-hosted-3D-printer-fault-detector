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


# Test 6: TCP through mobile hotspot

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
client and server are connected via mobile hotspot, distance between client/server and hotspot is 30 cm.

## sudo tcpdump -i <interface> -nn -tttt host 192.0.2.45 and port 8080 output

