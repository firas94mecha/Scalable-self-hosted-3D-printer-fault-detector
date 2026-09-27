#include <Arduino.h>
#include "esp_camera.h"
#include "board_config.h"
#include "config.h"
#include <WiFi.h>
#include <HTTPClient.h>

#include <lwip/sockets.h>
#include <lwip/inet.h>
#include <lwip/netdb.h>
#include <errno.h>

#define MOTION_POLL_INTERVAL_MS 100 // evaluates the tachometer state every 100 ms
#define RUNOUT_POLL_INTERVAL_MS 50 // evaluates the run-out state every 50 ms
#define TIMEOUT_MS 20000 // If no pulse has arrived for more than 20 seconds then there is no feed
#define MIN_PERIOD_US 3000 // A pules period below 3 ms is rejected. corresponds to a frequency above 333 p/s
#define MAX_PERIOD_US 30000000 // A pulse period greater than 30 seconds is treated as no feed.
#define FILAMENT_RUNOUT_PIN 14
#define FILAMENT_MOTION_PIN 13
#define FILAMENT_TANGLE_PIN 15
#define LED_1_PIN 2
#define LED_2_PIN 12
#define BUZZER_PIN 4


// volatile tells the compiler: This variable can change unexpectedly, so always read it from memory.
volatile unsigned long lastEdgeMicros = 0;
volatile unsigned long lastValidPulseMicros = 0;
volatile unsigned long pulsePeriodMicros = 0;
String bootId;

camera_fb_t* frame = nullptr;
uint32_t currentFrameId = 1;

WiFiClient networkClient;
HTTPClient http;
constexpr int32_t HTTP_CONNECT_TIMEOUT_MS = 3000;
constexpr uint16_t HTTP_IO_TIMEOUT_MS = 5000;

enum class RunoutSensorState {
  Unknown,
  FilamentPresent,
  FilamentAbsent
};
enum class MotionSensorState {
  Unknown,
  FilamentMoving,
  FilamentStopped
};
enum class TangleSensorState {
  Unknown,
  FilamentNormal,
  FilamentTangle
};

struct FilamentSensorStatus{
  RunoutSensorState runout = RunoutSensorState::Unknown;
  MotionSensorState motion = MotionSensorState::Unknown;
  TangleSensorState tangle = TangleSensorState::Unknown;
};

FilamentSensorStatus filamentStatus;

void setupCamera();
void captureAndReportFrame();
void runRepeatedCaptureTest(uint16_t captureCount);
void tachISR();
void getRunoutSensorReading();
void getMotionSensorReading();
void getTangleSensorReading();
void printFilamentStatus();
void setupWiFi();
const char* runoutStateToProtocol();
const char* motionStateToProtocol();
const char* tangleStateToProtocol();
bool sendFilamentMetadata(const FilamentSensorStatus& status, uint32_t frameId);
bool sendFullData(const FilamentSensorStatus& status, const camera_fb_t* frame, uint32_t frameId);
String generateBootId();
String url;


void setup() {
  Serial.begin(115200);
  delay(100);
  Serial.println();
  Serial.println("=== ESP32 SYSTEM INFO ===");

  Serial.print("ESP-IDF SDK: ");
  Serial.println(ESP.getSdkVersion());

  Serial.print("Chip model: ");
  Serial.println(ESP.getChipModel());

  Serial.print("Chip revision: ");
  Serial.println(ESP.getChipRevision());

  Serial.print("Arduino ESP32 core: ");
  Serial.println(ESP_ARDUINO_VERSION_STR);

  Serial.println("=========================");

  Serial.println("STARTING SERIAL INITIALIZATION TEST");
  Serial.setDebugOutput(true);
  Serial.println();
  setupWiFi();

  // construct the URL
  url = "http://" + String(SERVER_HOST) + ":" + String(SERVER_PORT) + String(FRAME_ENDPOINT);

  bootId =  generateBootId();
  Serial.print("Boot ID: ");
  Serial.println(bootId);

  pinMode(FILAMENT_RUNOUT_PIN, INPUT);
  pinMode(FILAMENT_MOTION_PIN, INPUT);
  pinMode(FILAMENT_TANGLE_PIN, INPUT_PULLDOWN);
  pinMode(LED_1_PIN, OUTPUT);
  pinMode(LED_2_PIN, OUTPUT);
  attachInterrupt(digitalPinToInterrupt(FILAMENT_MOTION_PIN), tachISR, RISING);

  setupCamera();
  digitalWrite(LED_1_PIN, HIGH);
  digitalWrite(LED_2_PIN, HIGH);
  delay(1000);
}

void loop() {

  if (WiFi.status() != WL_CONNECTED){
    Serial.print("WiFi status code: ");
    Serial.println(WiFi.status());
    Serial.println("Frame send skipped: Wi-Fi disconnected");
    return;
  }
  unsigned long nowMillis = millis();

  static unsigned long lastSendMillis = 0;
  if (currentFrameId > 20){
    return;
  }
  if (nowMillis - lastSendMillis < 3000){
    return;
  }
  Serial.print("Frame: ");
  Serial.println(currentFrameId);

  lastSendMillis = nowMillis;

  getRunoutSensorReading();
  getMotionSensorReading();
  getTangleSensorReading();

  camera_fb_t* frame = esp_camera_fb_get();

  unsigned long capture_up_time_Ms = millis();
  if (!frame) // check if the pointer to the buffer is empty
  {
    Serial.println("Frame capture failed");
    return;
  }

  bool accepted = sendFullData(filamentStatus, frame, currentFrameId, capture_up_time_Ms);
  Serial.println(accepted ? "Request accepted" : "Request denied");

  esp_camera_fb_return(frame); // Tells the driver: I no longer need this buffer. You may reuse it for another image.
  frame = nullptr;
  ++currentFrameId;
}

String generateBootId()
{
    uint32_t a = esp_random();
    uint32_t b = esp_random();

    char id[17];
    snprintf(id, sizeof(id), "%08X%08X", a, b);

    
    return String(id);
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


  config.frame_size = FRAMESIZE_QQVGA; //FRAMESIZE_UXGA; // For the OV2640, UXGA means: 1600 × 1200
  // FRAMESIZE_VGA is: 640 × 480
  // FRAMESIZE_QQVGA 160x120 // FRAMESIZE_QVGA 320x240 // FRAMESIZE_HVGA 480x320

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

  config.fb_location = CAMERA_FB_IN_PSRAM;// CAMERA_FB_IN_PSRAM; CAMERA_FB_IN_DRAM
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
  if (filamentSignal){
    filamentStatus.runout = RunoutSensorState::FilamentPresent;
  } 
  else {
    filamentStatus.runout = RunoutSensorState::FilamentAbsent;
  }
}

void getTangleSensorReading(){
  int filamentSignal = digitalRead(FILAMENT_TANGLE_PIN);
  if (filamentSignal){
    filamentStatus.tangle = TangleSensorState::FilamentTangle;
  } 
  else {
    filamentStatus.tangle = TangleSensorState::FilamentNormal;
  }
}

void getMotionSensorReading(){
  unsigned long nowMicros = micros();

  // If no pulse timestamp exists, treat the sensor as timed out. Otherwise, calculate the time since the latest pulse in milliseconds.
  unsigned long ageMs = (nowMicros - lastValidPulseMicros) / 1000; //ageMs = lastValidPulseMicros == 0 ? TIMEOUT_MS + 1 : (nowMicros - lastValidPulseMicros) / 1000;

  if (ageMs > TIMEOUT_MS) { // if no pulse arrived the last TIMEOUT_MS then the filament is not moving.
    filamentStatus.motion = MotionSensorState::FilamentStopped;
  } else  {
    filamentStatus.motion = MotionSensorState::FilamentMoving;
  }
}

void printFilamentStatus(){
  Serial.print("filamet run-out sensor reading: ");
  Serial.print(static_cast<int>(filamentStatus.runout));
  Serial.print(" filamet motion sensor reading: ");
  Serial.println(static_cast<int>(filamentStatus.motion));
  Serial.print(" filamet tangle sensor reading: ");
  Serial.println(static_cast<int>(filamentStatus.tangle));
}
void tachISR() {  
  unsigned long now = micros();
  if (lastEdgeMicros == 0){
    // First edge establishes the starting timestamp.
    lastEdgeMicros = now;
    return;
  }
  unsigned long candidatePeriod = now - lastEdgeMicros;
  lastEdgeMicros = now;

  if (candidatePeriod < MIN_PERIOD_US || candidatePeriod > MAX_PERIOD_US) {
    // Invalid edge: do not update the valid-pulse timestamp.
    return;
  }
  pulsePeriodMicros = candidatePeriod; // this variable is not important and can be discarded
  lastValidPulseMicros  = now;
  // unsigned long later = micros() - now; // code for checking interrupt execution time
  // Serial.print("interrupt function time: ");
  // Serial.println(later);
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

  WiFi.begin(
      WIFI_SSID,
      WIFI_PASSWORD
  );

  const uint32_t startMs = millis();

  while (WiFi.status() != WL_CONNECTED && millis() - startMs < 10000)
  {
    delay(100);
    Serial.print(".");
  }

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

const char* motionStateToProtocol(MotionSensorState state){
  switch (state){
    case MotionSensorState::Unknown:
      return "unknown";

    case MotionSensorState::FilamentMoving:
      return "moving";

    case MotionSensorState::FilamentStopped:
      return "stall";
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

bool sendFilamentMetadata(const FilamentSensorStatus& status, uint32_t frameId){

  if (WiFi.status() != WL_CONNECTED){
    Serial.println(
        "Metadata send failed: Wi-Fi disconnected"
    );

    return false;
  }
  // construct the URL
  String url = "http://" + String(SERVER_HOST) + ":" + String(SERVER_PORT) + String(FRAME_ENDPOINT);
  Serial.print("Metadata URL: ");
  Serial.println(url);

  WiFiClient networkClient;
  HTTPClient http;
  if (!http.begin(networkClient, url)){
    Serial.println(
        "Metadata send failed: HTTP setup failed"
    );

    return false;
  }

  http.addHeader("Content-Type","text/plain");
  http.addHeader("X-Device-ID",DEVICE_ID);
  http.addHeader("X-Boot-ID",bootId);
  http.addHeader("X-Frame-ID",String(frameId));
  http.addHeader("X-Capture-Uptime-Ms",String(millis()));
  http.addHeader("X-Runout-State",runoutStateToProtocol(status.runout));
  http.addHeader("X-Motion-State",motionStateToProtocol(status.motion));
  http.addHeader("X-Tangle-State",tangleStateToProtocol(status.tangle));

  constexpr char TEST_BODY[] = "metadata-test";
  int httpCode = http.POST(TEST_BODY);

  if (httpCode <= 0){
    Serial.print(
        "HTTP transport error: "
    );

    Serial.println(
        http.errorToString(httpCode)
    );

    http.end();
    return false;
  }

  String responseBody = http.getString();
  Serial.print("Server response: ");
  Serial.println(responseBody);

  bool accepted = httpCode == HTTP_CODE_OK;

  http.end();

  return accepted;
}

bool sendFullData(
    const FilamentSensorStatus& status,
    const camera_fb_t* frame,
    uint32_t frameId,
    unsigned long capture_up_time_Ms)
{
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("Metadata send failed: Wi-Fi disconnected");
        return false;
    }

    // Establish the TCP/HTTP connection only if it is not already active.
    if (!networkClient.connected()) {

        if (http.connected()) {
            http.end();
        }

        unsigned long beginStart = micros();

        if (!http.begin(networkClient, url)) {
            Serial.println("Metadata send failed: HTTP setup failed");
            return false;
        }

        unsigned long beginTime = micros() - beginStart;

        Serial.print("HTTP begin time: ");
        Serial.print(beginTime);
        Serial.println(" us");

        http.setReuse(true);
        http.setConnectTimeout(HTTP_CONNECT_TIMEOUT_MS);
        http.setTimeout(HTTP_IO_TIMEOUT_MS);
    }

    http.addHeader("Content-Type", "image/jpeg");
    http.addHeader("X-Device-ID", DEVICE_ID);
    http.addHeader("X-Boot-ID", bootId);
    http.addHeader("X-Frame-ID", String(frameId));
    http.addHeader("X-Capture-Uptime-Ms", String(capture_up_time_Ms));
    http.addHeader("X-Runout-State", runoutStateToProtocol(status.runout));
    http.addHeader("X-Motion-State", motionStateToProtocol(status.motion));
    http.addHeader("X-Tangle-State", tangleStateToProtocol(status.tangle));

    Serial.print("Before POST: ");
    Serial.println(micros());

    int httpCode = http.POST(frame->buf, frame->len);

    Serial.print("After POST: ");
    Serial.println(micros());

    if (httpCode <= 0) {
        Serial.print("HTTP transport error: ");
        Serial.println(http.errorToString(httpCode));

        http.end();
        return false;
    }

    Serial.print("HTTP status code: ");
    Serial.println(httpCode);

    return httpCode == HTTP_CODE_OK;
}

// bool sendFullData(
//     const FilamentSensorStatus& status,
//     // const camera_fb_t* frame,
//     uint32_t frameId,
//     unsigned long capture_up_time_Ms
// ) {

//     if (WiFi.status() != WL_CONNECTED) {
//         Serial.println("Wi-Fi disconnected");
//         return false;
//     }

//     Serial.print("WiFi status before connect: ");
//     Serial.println(WiFi.status());

//     Serial.print("Local IP: ");
//     Serial.println(WiFi.localIP());

//     Serial.print("RSSI: ");
//     Serial.println(WiFi.RSSI());

//     Serial.print("Free heap: ");
//     Serial.println(ESP.getFreeHeap());

//     Serial.print("Free PSRAM: ");
//     Serial.println(ESP.getFreePsram());

//     Serial.print("Channel: ");
//     Serial.println(WiFi.channel());

//     Serial.print("BSSID: ");
//     Serial.println(WiFi.BSSIDstr());

//     unsigned long start = micros();

    
//     while(!client.connected()) {
//         client.connect(SERVER_HOST, SERVER_PORT);
//     }


//     Serial.print("client.connected() = ");
//     Serial.println(client.connected());

//     unsigned long elapsed = micros() - start;

//     Serial.print("TCP connect time: ");
//     Serial.print(elapsed);
//     Serial.println(" us");

//     Serial.print("Local port: ");
//     Serial.println(client.localPort());

//     Serial.print("Client connected(): ");
//     Serial.println(client.connected() ? "true" : "false");

//     if (!client.connected()) {
//         Serial.println("TCP connection failed");
//         return false;
//     }

//     Serial.println("TCP connection successful");

//     delay(1000);

//     return true;
// }

// bool sendFullData(
//     const FilamentSensorStatus& status,
//     // const camera_fb_t* frame,
//     uint32_t frameId,
//     unsigned long capture_up_time_Ms
// ) {
//     if (WiFi.status() != WL_CONNECTED) {
//         Serial.println("Wi-Fi disconnected");
//         return false;
//     }

//     Serial.print("WiFi status: ");
//     Serial.println(WiFi.status());

//     Serial.print("IP: ");
//     Serial.println(WiFi.localIP());

//     Serial.print("RSSI: ");
//     Serial.println(WiFi.RSSI());

//     int sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);

//     if (sock < 0) {
//         Serial.println("socket() failed");
//         Serial.print("errno: ");
//         Serial.println(errno);
//         return false;
//     }

//     struct sockaddr_in serverAddr;
//     memset(&serverAddr, 0, sizeof(serverAddr));

//     serverAddr.sin_family = AF_INET;
//     serverAddr.sin_port = htons(SERVER_PORT);

//     if (inet_pton(AF_INET, SERVER_HOST, &serverAddr.sin_addr) != 1) {
//         Serial.println("Invalid server IP");

//         close(sock);
//         return false;
//     }

//     unsigned long start = micros();

//     Serial.println("Before native connect()");

//     int result = connect(
//         sock,
//         (struct sockaddr*)&serverAddr,
//         sizeof(serverAddr)
//     );

//     unsigned long elapsed = micros() - start;

//     Serial.println("After native connect()");

//     Serial.print("connect result: ");
//     Serial.println(result);

//     Serial.print("TCP connect time: ");
//     Serial.print(elapsed);
//     Serial.println(" us");

//     if (result < 0) {
//         Serial.println("TCP connection failed");

//         Serial.print("errno: ");
//         Serial.println(errno);

//         close(sock);
//         return false;
//     }

//     Serial.println("TCP connection successful");

//     delay(1000);

//     close(sock);

//     return true;
// }