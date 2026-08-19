# Server Spaghetti Detection Pipeline Test

## Purpose
check the image capture -> HTTP POST -> server receiving -> filament state.

## Tested Commit: 514b72d

## Test environment
### ESP32 hardware
Board: AI-Thinker ESP32-CAM
Camera sensor: OV2640
Power supply: 5 v USB
Camera format: JPEG
Resolution: VGA 640×480
Send interval: 3000 ms

#### Camera configuration
config.pixel_format = PIXFORMAT_JPEG;
config.frame_size = FRAMESIZE_VGA;
config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
config.jpeg_quality = 12;
config.fb_count = 1;

### Ubuntu
- Edition	Ubuntu 24.04.4 LTS
- Architecture: x86_64
- Python: 3.12.3
- Flask: 3.1.3
- Ultralytics: 8.4.116
- numpy==2.5.1
- opencv-python==5.0.0.93
- Receiver port: 8080


## Pipeline Under Test

JPEG bytes
filament states
→ decode
→ if filament is absent raise Warning otherwise do nothing
→ if filament is not moving check JPEG images 
→ find ArUco and determine if it was moving or not
→ if not moving then everything is okay, if it is moving raise warning.


## 20 No-filament-problems test

start the server: see software\server\README.md

### Results

| Post | Expected/Detected filament presence state | Expected/Detected filament movment state  | Inference ms |
|-------|----------|----------|------------|--------------|
|1	    |present/present    |moving/moving  | 2.57e-05 ms |
|2	    |present/present    |moving/moving  | 2.62e-05 ms |
|3	    |present/present    |moving/moving  | 2.47e-05 ms |
|4	    |present/present    |moving/moving  | 2.74e-05 ms |
|5	    |present/present    |moving/moving  | 2.77e-05 ms |
|6	    |present/present    |moving/moving  | 1.97e-05 ms |
|7	    |present/present    |moving/moving  | 2.60e-05 ms |
|8	    |present/present    |moving/moving  | 2.86e-05 ms |
|9	    |present/present    |moving/moving  | 2.67e-05 ms |
|10	    |present/present    |moving/moving  | 2.76e-05 ms |
|11 	|present/present    |moving/moving  | 2.76e-05 ms |
|12	    |present/present    |moving/moving  | 2.57e-05 ms |
|13	    |present/present    |moving/moving  | 2.81e-05 ms |
|14	    |present/present    |moving/moving  | 4.14e-05 ms |
|15	    |present/present    |moving/moving  | 2.67e-05 ms |
|16	    |present/present    |moving/moving  | 2.81e-05 ms |
|17	    |present/present    |moving/moving  | 2.45e-05 ms |
|18	    |present/present    |moving/moving  | 2.71e-05 ms |
|19	    |present/present    |moving/moving  | 2.74e-05 ms |
|20	    |present/present    |moving/moving  | 2.33e-05 ms |

- Overall result: `PASS` 

## 20 filament absent state test

start the server: see software\server\README.md

### Results

| Post | Expected/Detected filament presence state  | Inference ms |
|-------|----------|----------|--------------|
|1	    |absent/absent     | 0.37ms |
|2	    |absent/absent     | 2.98e-05ms |
|3	    |absent/absent      | 4.33e-05ms |
|4	    |absent/absent     | 4.19e-05ms |
|5	    |absent/absent      | 3.12e-05ms |
|6	    |absent/absent      | 2.71e-05ms |
|7	    |absent/absent     | 2.59e-05ms |
|8	    |absent/absent     | 2.24e-05ms |
|9	    |absent/absent    | 3.36e-05ms |
|10	    |absent/absent     | 2.78e-05ms |
|11 	|absent/absent    | 2.93e-05ms |
|12	    |absent/absent     | 2.90e-05ms |
|13	    |absent/absent     | 3.00e-05ms |
|14	    |absent/absent      | 2.98e-05ms |
|15	    |absent/absent     | 2.71e-05ms |
|16	    |absent/absent     | 2.76e-05ms |
|17	    |absent/absent     | 2.81e-05ms |
|18	    |absent/absent     | 2.24e-05ms |
|19	    |absent/absent     | 2.74e-05ms |
|20	    |absent/absent     | 2.98e-05ms |

- Overall result: `PASS` 

## 20 filament stall state test

start the server: see software\server\README.md

### Results

| Post | Expected/Detected filament presence state | Expected/Detected filament movment state  | Inference ms |
|-------|----------|----------|------------|--------------|
|1	    |present/present    |moving/moving  | 3.26e-05 ms |
|2	    |present/present    |moving/moving  | 5.26e-05ms |
|3	    |present/present    |moving/moving  | 2.80e-05ms |
|4	    |present/present    |moving/moving  | 2.62e-05ms |
|5	    |present/present    |moving/moving  | 3.60e-05ms |
|6	    |present/present    |moving/moving  | 2.80e-05ms |
|7	    |present/present    |moving/moving  | 2.82e-05ms |
|8	    |present/present    |stall/stall  | 0.39ms |
|9	    |present/present    |stall/stall  | 0.37ms |
|10	    |present/present    |stall/stall  | 0.38ms |
|11 	|present/present    |stall/stall  | 0.39ms |
|12	    |present/present    |stall/stall  | 0.37ms |
|13	    |present/present    |stall/stall  | 0.37ms |
|14	    |present/present    |stall/stall  | 0.39ms |
|15	    |present/present    |stall/stall  | 0.38ms |
|16	    |present/present    |stall/stall  | 0.38ms |
|17	    |present/present    |stall/stall  | 0.37ms |
|18	    |present/present    |stall/stall  | 0.37ms |
|19	    |present/present    |stall/stall  | 0.38ms |
|20	    |present/present    |stall/stall  | 0.39ms |

- Overall result: `PASS` 
the reason we expect 7 posts of moving filament state (while in reality it is stall) is the sensor does not change it's state to stall till 20 seconds of stall is detected (the posting frequency is 1/3 frame/second hence the 7 moving posts).
### summary 
- Average detecting time when no problems: 2.62e-05 ms
- Average detecting time when filament runout: 2.62e-05 ms
- Average detecting time when filament stall: 0.37 ms
- False Positives: 0
- False Negatives: 0

## Limitations
need strong WiFi connection (>-50)

## Conclusion
need to better define:
- filament problems logic (when filament runs-out no need to detect it's movement anymore).
- camera configuration: exposure time, gain.
- define aruco detection distance.


