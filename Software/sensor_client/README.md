Purpose of the sensor client: get reading that is needed for the fault detector to make decision.
Current hardware: ESP32-CAM.
Current status: solved issue #1
Required board selection: AI THINKER ESP32-CAM
Serial baud rate: 115200
How to compile and upload: connect ESP32-CAM module to the programmer -> connect the programmer to COM port -> open the sketch "ESP32-CAM_first_image.ino" in Arduino IDE -> choose the AI THINKER ESP32-CAM board and COM port -> compile and upload.
P.S. the ESP32-CAM manual suggests to ground the IO0 when reseting  before flushing the program, I tried not to and it worked!
