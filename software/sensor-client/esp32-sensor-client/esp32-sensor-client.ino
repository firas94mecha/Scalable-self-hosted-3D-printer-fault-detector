#include <Arduino.h>
#include "esp_camera.h"
#include "board_config.h"
#include "esp_camera.h"

constexpr uint8_t FILAMENT_RUNOUT_PIN = 14;

void setupCamera();
void captureAndReportFrame();
void runRepeatedCaptureTest(uint16_t captureCount);
bool configureFilamentRunoutSensor(uint16_t pinNumber);

void setup() {
  Serial.begin(115200);
  delay(100);
  Serial.println("STARTING SERIAL INITIALIZATION TEST");
  Serial.setDebugOutput(true);
  Serial.println();

  pinMode(FILAMENT_RUNOUT_PIN, INPUT);
  

  // uint16_t numTestCapture = 100;
  // setupCamera();
  // captureAndReportFrame();
  // runRepeatedCaptureTest(numTestCapture);

}

void loop() {
  // put your main code here, to run repeatedly:
  int filamentSignal = digitalRead(FILAMENT_RUNOUT_PIN);
  // bool reading = configureFilamentRunoutSensor(16);
  Serial.print("runout sensor reading: ");
  Serial.println(filamentSignal);
  delay(100);

}

void setupCamera(){
  camera_config_t config; 

  // The ESP32 camera driver uses the LEDC hardware peripheral to generate the camera’s external clock, called XCLK. 
  // The camera_config_t structure explicitly identifies the LEDC timer and channel used for this clock.
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;

  // The camera sends each pixel over an 8-bit parallel bus
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;

  config.pin_xclk = XCLK_GPIO_NUM;
  config.xclk_freq_hz = 20000000; // The ESP32 generates a 20 MHz clock on GPIO 0. 
  //The camera sensor requires this clock to operate.

  config.pin_pclk = PCLK_GPIO_NUM; // The camera generates the pixel clock. 
  //The ESP32 uses its transitions to know when each byte of image data is available.
  
  config.pin_vsync = VSYNC_GPIO_NUM; // VSYNC indicates frame boundaries—conceptually, 
  // where one complete image begins or ends.

  config.pin_href = HREF_GPIO_NUM; // HREF indicates when the data bus contains valid pixels for a row of the image.
  /*
    VSYNC → new frame
    HREF  → valid image row
    PCLK  → sample next pixel byte
    D0–D7 → pixel data
  */

  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  /*
    SCCB is the camera-control bus used to configure sensor registers. 
    It is similar in purpose and behavior to I²C.
    The image itself does not travel over SCCB. SCCB is used for control operations such as:
    Detecting the sensor; Selecting resolution; Setting JPEG mode; Brightness; Exposure; Gain; White balance
  */

  config.pin_pwdn = PWDN_GPIO_NUM;

  config.pin_reset = RESET_GPIO_NUM; // The reset member is disabled 
  // because the board does not use a separately controlled reset line.


  config.frame_size = FRAMESIZE_UXGA; // For the OV2640, UXGA means: 1600 × 1200
  // FRAMESIZE_VGA is: 640 × 480

  config.pixel_format = PIXFORMAT_JPEG;  // for streaming
  //config.pixel_format = PIXFORMAT_RGB565; // for face detection/recognition

  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  /*
    CAMERA_GRAB_WHEN_EMPTY
    Fill an empty buffer
    Wait until it is returned
    Fill it again

    CAMERA_GRAB_LATEST
    Camera captures continuously
    Queue contains recent frames
    Application retrieves a recent frame

    This is useful for video streaming 
    because the application usually prefers the newest image rather than an older queued frame. 
    The official camera header defines these two behaviors.
  */

  config.fb_location = CAMERA_FB_IN_PSRAM;
  // The AI-Thinker module normally has external PSRAM, 
  //which provides substantially more storage for images than internal ESP32 RAM.

  config.jpeg_quality = 12; // The camera library uses values from 0 to 63, 
  // where: A lower number means higher JPEG quality.
  // The camera library supports: CAMERA_FB_IN_PSRAM, CAMERA_FB_IN_DRAM

  config.fb_count = 1; // A frame buffer is memory where one captured image is stored.

// camera init
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x", err);
    return;
  }

  Serial.println("Camera initialized successfully!");
  sensor_t *s = esp_camera_sensor_get(); // This returns a pointer to a sensor-control structure.
  // initial sensors are flipped vertically and colors are a bit saturated
}
void captureAndReportFrame(){
  // capturing a frame
    camera_fb_t* frame = esp_camera_fb_get(); 
    /*define a pointer to the structure type representing one captured camera frame.
      esp_camera_fb_get() defined as returning a pointer to a frame buffer.
      esp_camera_fb_return() defined as returning that buffer for reuse.
      Camera hardware captures continuously in the background
      ↓
      Driver places completed image in a frame buffer
      ↓
      esp_camera_fb_get() gives your code an available buffer
      for a configuration 
      config.fb_count = 1;
      config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
      the behavior is approximately:
        One buffer is empty
        Camera fills it
        Your code obtains it
        No empty camera buffer remains
        Your code returns it
        Camera can fill it again
    */
    if (!frame) // check if the pointer to the buffer is empty
    {
      Serial.println("Frame capture failed");
      return;
    }

    Serial.print("image size: ");
    Serial.println(frame->len); // may also use (-frame).len instead of frame->len
    Serial.print("image widthe: ");
    Serial.println(frame->width);
    Serial.print("image height: ");
    Serial.println(frame->height);
    Serial.print("image format: ");
    Serial.println(frame->format);
    Serial.print("image timestamp: ");
    Serial.println(frame->timestamp.tv_sec);
    if (frame->len >= 2)
  {
      Serial.printf(
          "First bytes: %02X %02X\n",
          frame->buf[0],
          frame->buf[1]
      );

      Serial.printf(
          "Last bytes: %02X %02X\n",
          frame->buf[frame->len - 2],
          frame->buf[frame->len - 1]
      );
  }

  esp_camera_fb_return(frame); // Tells the driver: I no longer need this buffer. You may reuse it for another image.
  frame = nullptr;
  Serial.println("Frame returned");
}

void runRepeatedCaptureTest(uint16_t captureCount){
  for (int i=0; i<captureCount; ++i){
    captureAndReportFrame();
    delay(100);
  }
}

bool configureFilamentRunoutSensor(uint16_t pinNumber){
  pinMode(pinNumber, INPUT);
  return  digitalRead(pinNumber); 
}

