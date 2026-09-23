# Test 1: Pipeline connectivity with no filament / no spaghetti 
## run test: 
source setup.sh
ros2 launch fault_detector_nodes launch.py

## observing topics
/printer1/fault/event
/printer1/filament/result
/printer1/filament/telemetry
/printer1/vision/result

## client behaviour 
sends 20 http POST requests with 3 seconds between every request

## output
### http_reciever
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:21:48] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:22:04] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:22:14] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:22:23] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:22:32] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:22:41] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:22:50] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:22:55] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:24:31] "POST /api/v1/frames HTTP/1.1" 400 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:24:41] "POST /api/v1/frames HTTP/1.1" 400 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:25:00] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:25:49] "POST /api/v1/frames HTTP/1.1" 400 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:25:51] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:26:09] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:26:57] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:27:17] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:27:27] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:27:36] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:27:47] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:28:44] "POST /api/v1/frames HTTP/1.1" 400 -

### /printer1/filament/telemetry
frame_id: 1
capture_uptime_ms: 933244
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 2
capture_uptime_ms: 932120
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 3
capture_uptime_ms: 363475
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 4
capture_uptime_ms: 157427
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 5
capture_uptime_ms: 112411
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 6
capture_uptime_ms: 67391
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 7
capture_uptime_ms: 782507
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 8
capture_uptime_ms: 977357
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 11
capture_uptime_ms: 243418
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 13
capture_uptime_ms: 566814
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 14
capture_uptime_ms: 235795
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 15
capture_uptime_ms: 65800
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 16
capture_uptime_ms: 879014
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 17
capture_uptime_ms: 468039
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 18
capture_uptime_ms: 542394
runout_state: present
motion_state: stall
tangle_state: normal
---
frame_id: 19
capture_uptime_ms: 657286
runout_state: absent
motion_state: stall
tangle_state: normal
---

### /printer1/filament/result
frame_id: 1
capture_uptime_ms: 933244
filament_runout_detected: true
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 2
capture_uptime_ms: 932120
filament_runout_detected: true
filament_stuck_detected: false
filament_tangle_detected: false
---
frame_id: 3
capture_uptime_ms: 363475
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 4
capture_uptime_ms: 157427
filament_runout_detected: true
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 5
capture_uptime_ms: 112411
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 6
capture_uptime_ms: 67391
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 7
capture_uptime_ms: 782507
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 8
capture_uptime_ms: 977357
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 11
capture_uptime_ms: 243418
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 13
capture_uptime_ms: 566814
filament_runout_detected: true
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 14
capture_uptime_ms: 235795
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 15
capture_uptime_ms: 65800
filament_runout_detected: true
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 16
capture_uptime_ms: 879014
filament_runout_detected: true
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 17
capture_uptime_ms: 468039
filament_runout_detected: true
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 18
capture_uptime_ms: 542394
filament_runout_detected: false
filament_stuck_detected: true
filament_tangle_detected: false
---
frame_id: 19
capture_uptime_ms: 657286
filament_runout_detected: true
filament_stuck_detected: true
filament_tangle_detected: false
---

### /printer1/vision/result
frame_id: 1
spaghetti_confidence: 0.27380403876304626
detection_valid: true
---
frame_id: 2
spaghetti_confidence: 0.21003971993923187
detection_valid: true
---
frame_id: 3
spaghetti_confidence: 0.20112408697605133
detection_valid: true
---
frame_id: 4
spaghetti_confidence: 0.21157047152519226
detection_valid: true
---
frame_id: 5
spaghetti_confidence: 0.23357649147510529
detection_valid: true
---
frame_id: 6
spaghetti_confidence: 0.2484440952539444
detection_valid: true
---
frame_id: 7
spaghetti_confidence: 0.17097215354442596
detection_valid: true
---
frame_id: 8
spaghetti_confidence: 0.1971469670534134
detection_valid: true
---
frame_id: 11
spaghetti_confidence: 0.2079014778137207
detection_valid: true
---
frame_id: 13
spaghetti_confidence: 0.2054336816072464
detection_valid: true
---
frame_id: 14
spaghetti_confidence: 0.21570608019828796
detection_valid: true
---
frame_id: 15
spaghetti_confidence: 0.17024527490139008
detection_valid: true
---
frame_id: 16
spaghetti_confidence: 0.18717341125011444
detection_valid: true
---
frame_id: 17
spaghetti_confidence: 0.18124786019325256
detection_valid: true
---
frame_id: 18
spaghetti_confidence: 0.20077480375766754
detection_valid: true
---
frame_id: 19
spaghetti_confidence: 0.15898355841636658
detection_valid: true
---

### /printer1/fault/event

device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---

## analysis
noted the next:
1- capture uptime ms is not monotonic:
frame_id: 1
capture_uptime_ms: 933244
frame_id: 2
capture_uptime_ms: 932120
frame_id: 3
capture_uptime_ms: 363475
frame_id: 4
capture_uptime_ms: 157427
frame_id: 5
capture_uptime_ms: 112411
frame_id: 6
capture_uptime_ms: 67391
frame_id: 7
capture_uptime_ms: 782507
frame_id: 8
capture_uptime_ms: 977357
frame_id: 11
capture_uptime_ms: 243418
frame_id: 13
capture_uptime_ms: 566814
frame_id: 14
capture_uptime_ms: 235795
frame_id: 15
capture_uptime_ms: 65800
frame_id: 16
capture_uptime_ms: 879014
frame_id: 17
capture_uptime_ms: 468039
frame_id: 18
capture_uptime_ms: 542394
frame_id: 19
capture_uptime_ms: 657286

2- there is big latency in the frame sending:
17/Sep/2026 22:21:48
17/Sep/2026 22:22:04
17/Sep/2026 22:22:14
17/Sep/2026 22:22:23
17/Sep/2026 22:22:32
17/Sep/2026 22:22:41
17/Sep/2026 22:22:50
17/Sep/2026 22:22:55
17/Sep/2026 22:24:31
17/Sep/2026 22:24:41
17/Sep/2026 22:25:00
17/Sep/2026 22:25:49
17/Sep/2026 22:25:51
17/Sep/2026 22:26:09
17/Sep/2026 22:26:57
17/Sep/2026 22:27:17
17/Sep/2026 22:27:27
17/Sep/2026 22:27:36
17/Sep/2026 22:27:47
17/Sep/2026 22:28:44

3- given the current communication contract the faulty received frames:
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:24:31] "POST /api/v1/frames HTTP/1.1" 400 -
[http_receiver-1] 198.51.100.12 - - [17/Sep/2026 22:24:41] "POST /api/v1/frames HTTP/1.1" 400 -
too broad to understand, it could be: 
- missing required headers
- invalid numeric header
- missing content length
- content length mismatch
- empty image


# Test 2: Pipeline connectivity with no filament / no spaghetti (with much stronger wifi signal)

## run test: 
cd ~/Fault-Detector/software/server_ros
source setup.sh
ros2 launch fault_detector_nodes launch.py
## observing topics
/printer1/fault/event
/printer1/filament/result
/printer1/filament/telemetry
/printer1/vision/result

## client behaviour 
sends 20 http POST requests with 3 seconds between every request

## output
### http_reciever
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:06:36] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:06:39] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:06:42] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:06:45] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:06:48] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:06:54] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:06:55] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:06:57] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:00] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:03] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:07] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:09] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:13] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:15] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:18] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:21] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:24] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:27] "POST /api/v1/frames HTTP/1.1" 200 -
[http_receiver-1] 192.0.2.45 - - [23/Sep/2026 22:07:30] "POST /api/v1/frames HTTP/1.1" 200 -


### /printer1/filament/telemetry
frame_id: 2
capture_uptime_ms: 511532
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 3
capture_uptime_ms: 911308
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 4
capture_uptime_ms: 709738
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 5
capture_uptime_ms: 907943
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 6
capture_uptime_ms: 866286
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 7
capture_uptime_ms: 744674
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 8
capture_uptime_ms: 901227
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 9
capture_uptime_ms: 620814
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 10
capture_uptime_ms: 179390
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 11
capture_uptime_ms: 137726
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 12
capture_uptime_ms: 96072
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 13
capture_uptime_ms: 294279
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 14
capture_uptime_ms: 172664
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 15
capture_uptime_ms: 370871
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 16
capture_uptime_ms: 89352
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 17
capture_uptime_ms: 207604
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 18
capture_uptime_ms: 85989
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 19
capture_uptime_ms: 44334
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 20
capture_uptime_ms: 82630
runout_state: absent
motion_state: moving
tangle_state: normal
---


### /printer1/filament/result
frame_id: 2
capture_uptime_ms: 511532
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 3
capture_uptime_ms: 911308
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 4
capture_uptime_ms: 709738
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 5
capture_uptime_ms: 907943
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 6
capture_uptime_ms: 866286
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 7
capture_uptime_ms: 744674
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 8
capture_uptime_ms: 901227
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 9
capture_uptime_ms: 620814
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 10
capture_uptime_ms: 179390
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 11
capture_uptime_ms: 137726
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 12
capture_uptime_ms: 96072
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 13
capture_uptime_ms: 294279
runout_state: absent
motion_state: stall
tangle_state: normal
---
frame_id: 14
capture_uptime_ms: 172664
runout_state: present
motion_state: moving
tangle_state: normal
---
frame_id: 15
capture_uptime_ms: 370871
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 16
capture_uptime_ms: 89352
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 17
capture_uptime_ms: 207604
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 18
capture_uptime_ms: 85989
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 19
capture_uptime_ms: 44334
runout_state: absent
motion_state: moving
tangle_state: normal
---
frame_id: 20
capture_uptime_ms: 82630
runout_state: absent
motion_state: moving
tangle_state: normal
---


### /printer1/vision/result
frame_id: 2
spaghetti_confidence: 0.23226743936538696
detection_valid: true
---
frame_id: 3
spaghetti_confidence: 0.44135910272598267
detection_valid: true
---
frame_id: 4
spaghetti_confidence: 0.1725441962480545
detection_valid: true
---
frame_id: 5
spaghetti_confidence: 0.179550901055336
detection_valid: true
---
frame_id: 6
spaghetti_confidence: 0.19688019156455994
detection_valid: true
---
frame_id: 7
spaghetti_confidence: 0.17916470766067505
detection_valid: true
---
frame_id: 8
spaghetti_confidence: 0.20676642656326294
detection_valid: true
---
frame_id: 9
spaghetti_confidence: 0.19525054097175598
detection_valid: true
---
frame_id: 10
spaghetti_confidence: 0.3052689731121063
detection_valid: true
---
frame_id: 11
spaghetti_confidence: 0.21893949806690216
detection_valid: true
---
frame_id: 12
spaghetti_confidence: 0.18495263159275055
detection_valid: true
---
frame_id: 13
spaghetti_confidence: 0.18217270076274872
detection_valid: true
---
frame_id: 14
spaghetti_confidence: 0.17667432129383087
detection_valid: true
---
frame_id: 15
spaghetti_confidence: 0.19395790994167328
detection_valid: true
---
frame_id: 16
spaghetti_confidence: 0.174192413687706
detection_valid: true
---
frame_id: 17
spaghetti_confidence: 0.18978244066238403
detection_valid: true
---
frame_id: 18
spaghetti_confidence: 0.20459629595279694
detection_valid: true
---
frame_id: 19
spaghetti_confidence: 0.20764018595218658
detection_valid: true
---
frame_id: 20
spaghetti_confidence: 0.17646390199661255
detection_valid: true
---


### /printer1/fault/event

device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---
device_id: '1'
spaghetti_detected: false
runout_detected: true
tangle_detected: false
stuck_detected: false
---


## analysis
noted the next:
1- capture uptime ms is still not monotonic (fixed it in the ESP32-CAM code)

2- there is no latency in the frame sending:
which means the system need strong wifi signal




