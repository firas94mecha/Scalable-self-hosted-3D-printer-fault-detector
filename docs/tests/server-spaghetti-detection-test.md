# Server Spaghetti Detection Pipeline Test

## Purpose
check the image capture -> HTTP POST -> server receiving -> spaghetti detection.

## Tested Commit: 152481635c788af9bbeac22691333ce9e175a1c1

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

### Windows
- Edition	Windows 10 Pro
- Version	22H2
- Architecture: x86_64
- Python: 3.12.3
- Flask: 3.1.3
- Ultralytics: 8.4.116
- numpy==2.5.1
- Receiver port: 8080

## Model Configuration

- Model: Yolov26.pt
- Classes: OK: "0", Spaghetti: "1"
- Input size: 640x640
- Confidence threshold: 0.8

## Pipeline Under Test

JPEG bytes
→ decode
→ YOLO inference
→ detection extraction
→ spaghetti decision


## 20 No-Spaghetti images test

start the server: see software\server\README.md

### Results

| Image | Expected | Detected | Confidence | Inference ms |
|-------|----------|----------|------------|--------------|
|1	|0	   |0	      |0.91        |70.7ms              |
|2	|0	   |0	      |0.91        |20.1ms              |
|3	|0	   |0	      |0.88        |21.1ms              |
|4	|0	   |0	      |0.99        |20.4ms              |
|5	|0	   |0	      |0.94        |20.1ms              |
|6	|0	   |0	      |0.93        |20.4ms              |
|7	|0	   |0	      |0.95        |20.4ms              |
|8	|0	   |0	      |0.91        |20.4ms              |
|9	|0	   |0	      |0.97        |20.7ms              |
|10	|0	   |0	      |0.95        |20.7ms              |
|11	|0	   |0	      |0.91        |20.7ms              |
|12	|0	   |0	      |0.96        |20.7ms              |
|13	|0	   |0	      |0.92        |20.7ms              |
|14	|0	   |0	      |0.92        |20.7ms              |
|15	|0	   |0	      |0.91        |20.7ms              |
|16	|0	   |0	      |0.91        |20.7ms              |
|17	|0	   |0	      |0.97        |20.7ms              |
|18	|0	   |0	      |0.93        |20.7ms              |
|19	|0	   |0	      |0.94        |20.7ms              |
|20	|0	   |0	      |1.00        |20.7ms              |

- Overall result: `PASS` 

## 20 Spaghetti images test

start the server: see software\server\README.md

### Results

| Image | Expected | Detected | Confidence | Inference ms |
|-------|----------|----------|------------|--------------|
|1	|1	   |0	      |0.56        |29.7ms        |
|2	|1	   |0	      |0.79        |20.1ms        |
|3	|1	   |1	      |0.92        |21.1ms              |
|4	|1	   |1	      |0.81        |20.4ms              |
|5	|1	   |1	      |0.94        |20.1ms              |
|6	|1	   |1	      |1.00        |20.4ms              |
|7	|1	   |1	      |0.99        |20.4ms              |
|8	|1	   |1	      |0.81        |20.4ms              |
|9	|1	   |1	      |0.94        |20.7ms              |
|10	|1	   |1	      |0.97        |20.7ms              |
|11	|1	   |0	      |0.78        |20.7ms              |
|12	|1	   |0	      |0.09        |20.7ms              |
|13	|1	   |0	      |0.77        |20.7ms              |
|14	|1	   |1	      |0.98        |20.7ms              |
|15	|1	   |1	      |0.88        |20.7ms              |
|16	|1	   |0	      |0.01        |20.7ms              |
|17	|1	   |1	      |0.99        |20.7ms              |
|18	|1	   |1	      |0.94        |20.7ms              |
|19	|1	   |1	      |0.94        |20.7ms              |
|20	|1	   |1	      |0.87        |20.7ms              |

- Overall result: `PASS` 
### summary 
- Average decode time: 21 ms
- False Positives: 0
- False Negatives: 6

## Limitations
can't detect spaghetti on disctance more than 35 cm.

## Conclusion
need to revize:
- yolo model
- camera configuration: exposure time, gain.
- image quality and size

