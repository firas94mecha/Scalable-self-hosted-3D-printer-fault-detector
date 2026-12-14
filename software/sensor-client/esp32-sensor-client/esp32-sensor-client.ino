// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

#include <Arduino.h>
#include "esp_camera.h"
#include "board_config.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include <atomic>
#include <esp_timer.h>
#include <inttypes.h>
#include "tachometer_state.h"
#include "device_config.h"
#include "serial_provisioning.h"

std::atomic<bool> buzzerEnabled{false};

// #define MOTION_POLL_INTERVAL_MS 100 // evaluates the tachometer state every 100 ms
// #define RUNOUT_POLL_INTERVAL_MS 50 // evaluates the run-out state every 50 ms
// #define TIMEOUT_MS 20000 // If no pulse has arrived for more than 20 seconds then there is no feed
#define MIN_PERIOD_US 3000 // A pules period below 3 ms is rejected. corresponds to a frequency above 333 p/s
#define MAX_PERIOD_US 30000000 // A pulse period greater than 30 seconds is treated as no feed.
#define FILAMENT_RUNOUT_PIN 14
#define FILAMENT_MOTION_PIN 13
#define FILAMENT_TANGLE_PIN 15
#define LED_PIN 12
#define BUZZER_PIN 4
#define ALARM_RESET_PIN 2

#define FRAME_SIZE FRAMESIZE_XGA // for the bad ESP use  FRAMESIZE_VGA , for he good use FRAMESIZE_XGA
#define FB_LOCATION  CAMERA_FB_IN_PSRAM //for good ESP CAMERA_FB_IN_PSRAM; for bad ESP CAMERA_FB_IN_DRAM

// experiment variables
// inline constexpr char RESULT_ENDPOINT[] = "/api/v1/exp_data"; // "/api/v1/frames";
// constexpr uint32_t maxFrameNumber = 500;
// uint32_t framesIDs[maxFrameNumber]; 
// unsigned long framesAcquiringTimes[maxFrameNumber];
// unsigned long httpPostingTimes[maxFrameNumber]; 
// bool sendResultData(const uint32_t* framesIDs, const unsigned long* framesAcquiringTimes, 
//                     const unsigned long* httpPostingTimes, uint32_t frameCount);
// const uint32_t et = 600; //{400, 300, 200, 100};
// const uint32_t gain = 0; //{1, 2, 3, 4};
inline constexpr char FRAME_ENDPOINT[] = "/api/v1/frames"; // "/api/v1/frames";
DeviceConfig deviceConfig;
DeviceConfig pendingConfig;
bool configLoaded = false;

// Serialize the ISR and task snapshot; volatile alone cannot protect 64-bit state.
static portMUX_TYPE tachometerMux = portMUX_INITIALIZER_UNLOCKED;
static TachometerState tachometer(MIN_PERIOD_US, MAX_PERIOD_US);

unsigned long capture_up_time_Ms = 0;
uint32_t lastSendMillis = 0;
constexpr uint32_t POST_EVERY_MS = 3000;

constexpr uint32_t POLL_EVERY_MS = 2000;
uint32_t lastPollMillis = 0;
bool monitoringActive = false;
String monitoringUrl;

String bootId;

camera_fb_t* frame = nullptr;
uint32_t currentFrameId = 1;

WiFiClient networkClient;
HTTPClient http;
constexpr int32_t HTTP_CONNECT_TIMEOUT_MS = 3000;
constexpr uint16_t HTTP_IO_TIMEOUT_MS = 5000;
String url;

// volatile bool alarmActive = false; // to controll the buzzer work
// volatile bool alarmAcknowledgeHeader = false; 

TaskHandle_t buzzerTaskHandle = nullptr;
volatile bool alarmAcknowledged = false;

enum class RunoutSensorState {
  Unknown,
  FilamentPresent,
  FilamentAbsent
};

enum class TangleSensorState {
  Unknown,
  FilamentNormal,
  FilamentTangle
};

struct FilamentSensorStatus{
  RunoutSensorState runout = RunoutSensorState::Unknown;
  uint32_t filamentPulseAgeMs = 0;
  uint64_t filamentPulseCount = 0;
  TangleSensorState tangle = TangleSensorState::Unknown;
};

FilamentSensorStatus filamentStatus;

void setupCamera();
void captureAndReportFrame();
void runRepeatedCaptureTest(uint16_t captureCount);
void tachISR();
void resetAlarm();
void getRunoutSensorReading();
void getMotionSensorReading();
void getTangleSensorReading();
void printFilamentStatus();
void setupWiFi();
const char* runoutStateToProtocol();
const char* tangleStateToProtocol();
bool sendFilamentMetadata(const FilamentSensorStatus& status, uint32_t frameId);
bool sendFullData(const FilamentSensorStatus& status, const camera_fb_t* frame, uint32_t frameId, unsigned long capture_up_time_Ms);
String generateBootId();
void setupHTTP(const String& url);
bool pollMonitoringState();


void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  Serial.begin(115200);
  delay(100);

  Serial.println("STARTING SERIAL INITIALIZATION TEST");
  Serial.setDebugOutput(true);
  Serial.println();

  configLoaded = loadDeviceConfig(deviceConfig);

  if (configLoaded) {
      Serial.println("Device configuration loaded from NVS.");
      Serial.println("Device ID: " + deviceConfig.device_id);
  } else {
      Serial.println("ERROR: No valid device configuration found.");
      return;
  }

  pendingConfig = deviceConfig;

  setupWiFi();

  // construct the URL
  url = "http://" + String(deviceConfig.server_host) + ":" + String(deviceConfig.server_port) + String(FRAME_ENDPOINT);
  monitoringUrl = "http://" + String(deviceConfig.server_host) + ":" + String(deviceConfig.server_port) + "/api/v1/devices/" + deviceConfig.device_id + "/monitoring";
  setupHTTP(url);

  bootId =  generateBootId();
  Serial.print("Boot ID: ");
  Serial.println(bootId);

  pinMode(FILAMENT_RUNOUT_PIN, INPUT_PULLUP);
  pinMode(FILAMENT_MOTION_PIN, INPUT);
  pinMode(FILAMENT_TANGLE_PIN, INPUT_PULLUP);
  pinMode(ALARM_RESET_PIN, INPUT_PULLUP);
  pinMode(BUZZER_PIN, OUTPUT);
  attachInterrupt(digitalPinToInterrupt(FILAMENT_MOTION_PIN), tachISR, RISING);
  attachInterrupt(digitalPinToInterrupt(ALARM_RESET_PIN), resetAlarm,  FALLING);

  setupCamera();
  digitalWrite(BUZZER_PIN, LOW);
  BaseType_t result = xTaskCreate(
    buzzerTask,          // Function executed by the task
    "BuzzerTask",        // Task name
    2048,                // Stack size in bytes on ESP32
    nullptr,             // No parameters
    1,                   // Task priority
    &buzzerTaskHandle    // Store the task handle
  );
  if (result == pdPASS){
    Serial.println("Buzzer task created");

    xTaskNotifyGive(buzzerTaskHandle);
  }
  else{
    Serial.println("Failed to create buzzer task");
  }
  delay(1000);

 
  for (int warmup = 0; warmup < 30; ++warmup) {
    frame = esp_camera_fb_get();

    if (frame) {
        esp_camera_fb_return(frame);
    }

    delay(100);
  }  
  lastSendMillis = millis();
  lastPollMillis = millis() - POLL_EVERY_MS;
}


void loop() {
  handleSerialCommands(pendingConfig);
  if (!configLoaded) {
    return;
  }
  if (WiFi.status() != WL_CONNECTED){
    Serial.print("WiFi status code: ");
    Serial.println(WiFi.status());
    Serial.println("Frame send skipped: Wi-Fi disconnected");
    monitoringActive = false;
    digitalWrite(LED_PIN, LOW);
    buzzerEnabled.store(false);
    setupWiFi();
    lastPollMillis = millis() - POLL_EVERY_MS;
    return;
  }

  if (alarmAcknowledged) {
    buzzerEnabled.store(false);
  }

  if (millis() - lastPollMillis >= POLL_EVERY_MS) {
    lastPollMillis = millis();

    monitoringActive = pollMonitoringState();
    digitalWrite(LED_PIN, monitoringActive ? HIGH : LOW);

    if (!monitoringActive) {
        buzzerEnabled.store(false);
    }
  }

  // No JPEG capture or upload while inactive.
  if (!monitoringActive) {
      return;
  }

  if (millis() - lastSendMillis >= POST_EVERY_MS){
    
    lastSendMillis = millis();

    getRunoutSensorReading();
    getMotionSensorReading();
    getTangleSensorReading();

    // unsigned long captureStart = micros();
    frame = esp_camera_fb_get();
    // unsigned long frameCapturingTime = micros() - captureStart;

    capture_up_time_Ms = millis();
    if (!frame) // check if the pointer to the buffer is empty
    {
      Serial.println("Frame capture failed");
      return;
    }

    bool accepted = sendFullData(filamentStatus, frame, currentFrameId, capture_up_time_Ms);

    esp_camera_fb_return(frame); // Tells the driver: I no longer need this buffer. You may reuse it for another image.
    frame = nullptr;
    Serial.print("Frame returned at: ");
    Serial.println(millis());
    ++currentFrameId;
  } 
}

String generateBootId(){
  uint32_t a = esp_random();
  uint32_t b = esp_random();

  char id[17];
  snprintf(id, sizeof(id), "%08X%08X", a, b);
  
  return String(id);
}

void setupHTTP(const String& url){
  http.begin(networkClient, url);
  http.setReuse(true);
  http.setConnectTimeout(HTTP_CONNECT_TIMEOUT_MS);
  http.setTimeout(HTTP_IO_TIMEOUT_MS);
}


bool pollMonitoringState() {
  if (WiFi.status() != WL_CONNECTED) {
    return false;
  }

  // Separate client: do not interfere with the existing JPEG POST client.
  WiFiClient pollingClient;
  HTTPClient pollingHttp;

  if (!pollingHttp.begin(pollingClient, monitoringUrl)) {
    Serial.println("Cannot initialize monitoring request");
    return false;
  }

  pollingHttp.setConnectTimeout(HTTP_CONNECT_TIMEOUT_MS);
  pollingHttp.setTimeout(HTTP_IO_TIMEOUT_MS);
  pollingHttp.setReuse(false);

  const char* responseHeaders[] = {"X-Monitoring"};
  pollingHttp.collectHeaders(responseHeaders, 1);

  pollingHttp.addHeader(
    "X-Authorization",
    "Bearer " + deviceConfig.auth_token
  );

  int httpCode = pollingHttp.GET();

  // Read the header before closing the request.
  String state;
  if (httpCode == HTTP_CODE_OK) {
    state = pollingHttp.header("X-Monitoring");
  }

  pollingHttp.end();

  if (httpCode != HTTP_CODE_OK) {
    Serial.printf("Monitoring poll failed: HTTP %d\n", httpCode);
    return false;
  }

  if (state == "active") {
    Serial.println("Monitoring: ACTIVE");
    return true;
  }

  if (state == "inactive") {
    Serial.println("Monitoring: INACTIVE");
    return false;
  }

  Serial.println("Invalid monitoring response");
  return false;
}


void captureAndReportFrame(){
  // capturing a frame
  unsigned long now = micros();
  camera_fb_t* frame = esp_camera_fb_get(); 
  unsigned long later = micros() - now;
  Serial.print("Frame capture time: ");
  Serial.println(later);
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
  Serial.print("image width: ");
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

void getRunoutSensorReading(){
  // unsigned long now = micros();
  int filamentSignal = digitalRead(FILAMENT_RUNOUT_PIN);
  if (!filamentSignal){
    filamentStatus.runout = RunoutSensorState::FilamentPresent;
  } 
  else {
    filamentStatus.runout = RunoutSensorState::FilamentAbsent;
  }
}

void getTangleSensorReading(){
  int filamentSignal = digitalRead(FILAMENT_TANGLE_PIN);
  if (!filamentSignal){
    filamentStatus.tangle = TangleSensorState::FilamentTangle;
  } 
  else {
    filamentStatus.tangle = TangleSensorState::FilamentNormal;
  }
}

void getMotionSensorReading(){
  // Read time and measurement state under the same lock as the ISR.
  portENTER_CRITICAL(&tachometerMux);
  const auto sample = tachometer.snapshot(static_cast<uint64_t>(esp_timer_get_time()));
  portEXIT_CRITICAL(&tachometerMux);

  filamentStatus.filamentPulseAgeMs = sample.pulseAgeMs();
  filamentStatus.filamentPulseCount = sample.validPulseCount;
  Serial.printf("Filament pulse count=%" PRIu64 " age_ms=%" PRIu32 "\n",
                filamentStatus.filamentPulseCount, filamentStatus.filamentPulseAgeMs);
}

void printFilamentStatus(){
  Serial.print("filamet run-out sensor reading: ");
  Serial.print(static_cast<int>(filamentStatus.runout));
  Serial.print(" filamet motion sensor reading: ");
  // Serial.println(static_cast<int>(filamentStatus.motion));
  Serial.println(filamentStatus.filamentPulseAgeMs);
  Serial.print(" filamet tangle sensor reading: ");
  Serial.println(static_cast<int>(filamentStatus.tangle));
}
void tachISR() {
  portENTER_CRITICAL_ISR(&tachometerMux);
  tachometer.observeEdge(static_cast<uint64_t>(esp_timer_get_time()));
  portEXIT_CRITICAL_ISR(&tachometerMux);
}

void buzzerTask(void *parameter)
{
  while (true){
    // Sleep until another task activates the buzzer
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    while (buzzerEnabled.load()) {
      for (uint8_t i=1; i <=3; ++i){
        digitalWrite(BUZZER_PIN, HIGH);
        vTaskDelay(pdMS_TO_TICKS(200));
        digitalWrite(BUZZER_PIN, LOW);
        if (!buzzerEnabled.load()) {
          break;
        }
        vTaskDelay(pdMS_TO_TICKS(200));
      }
      for (int i = 0; i < 20 && buzzerEnabled.load(); i++) {
        vTaskDelay(pdMS_TO_TICKS(50));
      }
    }
    digitalWrite(BUZZER_PIN, LOW);
  }
}

void setupWiFi()
{
  Serial.println("Scanning Wi-Fi networks...");

  int networkCount = WiFi.scanNetworks();

  for (int i = 0; i < networkCount; ++i)
  {
      Serial.print(i);
      Serial.print(": ");
      Serial.print(WiFi.SSID(i));

      Serial.print(" RSSI=");
      Serial.println(WiFi.RSSI(i));
  }
  
  WiFi.mode(WIFI_STA);

  WiFi.setAutoReconnect(true);

  Serial.print("WiFi connecting");
  if (!configLoaded) {
    Serial.println("ERROR: Device not configured.");
    return;
  }
  WiFi.begin(
    deviceConfig.wifi_ssid.c_str(),
    deviceConfig.wifi_password.c_str()
  );

  const uint32_t startMs = millis();

  while (WiFi.status() != WL_CONNECTED && millis() - startMs < 10000)
  {
    delay(100);
    Serial.print(".");
  }

  WiFi.setSleep(false); // very important! otherwise HTTP requests will be late

  if (WiFi.status() == WL_CONNECTED)
  {
    Serial.println();
    Serial.println("WiFi connected");

    Serial.print("IP: ");
    Serial.println(WiFi.localIP());
  }
  else
  {
    Serial.println();
    Serial.println("Initial Wi-Fi connection not established");
  }
}

const char* runoutStateToProtocol(RunoutSensorState state){
  switch (state){
    case RunoutSensorState::Unknown:
      return "unknown";

    case RunoutSensorState::FilamentAbsent:
      return "absent";

    case RunoutSensorState::FilamentPresent:
      return "present";

  }
  return "unknown";
}


const char* tangleStateToProtocol(TangleSensorState state){
  switch (state){
    case TangleSensorState::Unknown:
      return "unknown";

    case TangleSensorState::FilamentTangle:
      return "tangle";

    case TangleSensorState::FilamentNormal:
      return "normal";

  }
  return "unknown";
}
void IRAM_ATTR resetAlarm(){
  alarmAcknowledged = true;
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


  config.frame_size = FRAME_SIZE; // for the bad ESP use  FRAMESIZE_VGA , for he good use FRAMESIZE_XGA
  //FRAMESIZE_UXGA 1600×1200
  // FRAMESIZE_SXGA 1280×1024 
  // FRAMESIZE_XGA 1024×768
  // FRAMESIZE_SVGA 800×600
  // FRAMESIZE_VGA 640× 480
  // FRAMESIZE_HVGA 480×320 
  // FRAMESIZE_QVGA 320×240 
  // FRAMESIZE_QQVGA 160×120 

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

  config.fb_location = FB_LOCATION;//for good ESP CAMERA_FB_IN_PSRAM; for bad ESP CAMERA_FB_IN_DRAM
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

bool sendFullData(
    const FilamentSensorStatus& status,
    const camera_fb_t* frame,
    uint32_t frameId,
    unsigned long capture_up_time_Ms){
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("Wi-Fi disconnected");
        return false;
    }

    // Request-specific headers.
    http.addHeader("Content-Type", "image/jpeg");
    http.addHeader("X-Device-ID", deviceConfig.device_id);
    http.addHeader("X-Authorization", "Bearer " + deviceConfig.auth_token);
    http.addHeader("X-Boot-ID", bootId);
    http.addHeader("X-Frame-ID", String(frameId));
    http.addHeader("X-Capture-Uptime-Ms", String(capture_up_time_Ms));
    http.addHeader("X-Runout-State", runoutStateToProtocol(status.runout));
    http.addHeader("X-Filament-Pulse-Age-Ms", String(status.filamentPulseAgeMs));
    // Avoid narrowing the boot-scoped 64-bit count through Arduino String overloads.
    char pulseCountText[21];
    snprintf(pulseCountText, sizeof(pulseCountText), "%" PRIu64, status.filamentPulseCount);
    http.addHeader("X-Filament-Pulse-Count", pulseCountText);
    http.addHeader("X-Tangle-State", tangleStateToProtocol(status.tangle));
    http.addHeader("X-alarm-acknowledged", alarmAcknowledged ? "true" : "false");

    const char* responseHeaders[] = {"X-Buzzer"};
    http.collectHeaders(responseHeaders, 1);

    int httpCode = http.POST(frame->buf, frame->len);


    if (httpCode <= 0) {
      Serial.print("HTTP transport error: ");
      Serial.println(http.errorToString(httpCode));

      http.end();
      delay(100);
      setupHTTP(url);

      return false;
    }

    if (httpCode == 401) {
      Serial.print("Authentication failed: ");
      Serial.println(http.errorToString(httpCode));

      http.end();
      delay(100);
      setupHTTP(url);

      return false;
    }

    if (httpCode == 503) {
      Serial.print("Authentication service temporarily unavailable: ");
      Serial.println(http.errorToString(httpCode));

      http.end();
      delay(100);
      setupHTTP(url);

      return false;
    }

    if (httpCode != 200) {
      Serial.print("Unexpected HTTP code: ");
      Serial.println(http.errorToString(httpCode));

      http.end();
      delay(100);
      setupHTTP(url);

      return false;
    }
    String buzzerCommand = http.header("X-Buzzer");

    Serial.print("Server buzzer command: ");
    Serial.println(buzzerCommand);
    if (buzzerCommand == "ON" && !alarmAcknowledged) {
      bool wasEnabled = buzzerEnabled.exchange(true);
      if (!wasEnabled && buzzerTaskHandle != nullptr) {
        xTaskNotifyGive(buzzerTaskHandle);
      }
    }
    else if (buzzerCommand == "OFF") {
      buzzerEnabled.store(false);
      if (alarmAcknowledged){
        alarmAcknowledged = false;
      }  
    }
    return httpCode == HTTP_CODE_OK;
}



