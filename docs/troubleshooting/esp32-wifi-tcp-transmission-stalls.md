# ESP32 Wi-Fi/TCP Transmission Stalls

> Historical development record. Current installation, configuration and detection behavior are described in the Community Edition [operation guide](../m13-user-guide.md). Historical values and results below are retained as evidence, not current setup instructions.

## 1. Problem

The ESP32-CAM intermittently experienced multi-second delays while transmitting JPEG frames to an Ubuntu server over HTTP/TCP.

The camera normally produces JPEG images of approximately 1600 × 1200 pixels at JPEG quality 12. The compressed JPEG size is typically around 52–60 KB, although the exact size varies with image content.

The communication path is:

```text
ESP32-CAM
    ↓
Wi-Fi
    ↓
TCP
    ↓
HTTP POST
    ↓
Flask receiver on Ubuntu
```

The main symptom was an unusually long `HTTPClient::POST()` execution time, sometimes reaching several seconds even though the TCP connection remained established and the server continued to respond normally.

---

# 2. Troubleshooting History

## 2.1 Repeated TCP Connections

The initial implementation established a new TCP/HTTP connection for individual frames.

Testing showed that connection establishment could occasionally take several seconds despite:

* stable Wi-Fi connectivity;
* good RSSI;
* the Ubuntu server being reachable;
* the server itself responding normally.

TCP captures showed cases where Ubuntu sent the SYN-ACK immediately, while the ESP32 delayed completion of the TCP handshake.

The implementation was therefore changed to use a **persistent HTTP/TCP connection**.

After this change, many consecutive HTTP requests could use the same TCP connection without repeating the handshake.

This significantly reduced the connection-establishment problem.

The investigation therefore separated two different behaviors:

```text
Repeated connection establishment
        ↓
Significantly improved by persistent TCP
```

and:

```text
Persistent TCP connection
        ↓
Occasional transmission delays remained
```

Therefore, TCP connection creation is no longer considered the primary explanation for the remaining transmission stalls.

---

# 3. Unsafe GPIO Wiring Discovered

During hardware investigation, it was discovered that the filament runout button had been connected directly between **GPIO14 and 5 V**.

This was electrically unsafe because ESP32 GPIOs operate at 3.3 V logic.

The runout and tangle inputs were subsequently changed to active-low inputs using internal pull-ups:

```cpp
pinMode(FILAMENT_RUNOUT_PIN, INPUT_PULLUP);
pinMode(FILAMENT_TANGLE_PIN, INPUT_PULLUP);
```

The sensors are now connected to GND when active.

This removed the direct 5 V connection from the ESP32 GPIO.

The discovery is important because the project had previously experienced unexplained resets and instability. However, the available evidence does **not** establish that the 5 V GPIO connection was the direct cause of the TCP transmission stalls.

It should therefore be treated as:

1. a necessary electrical safety correction;
2. a possible contributor to previous instability;
3. but not a confirmed explanation for the network delays.

---

# 4. Persistent TCP Operation

After switching to a persistent connection, packet captures confirmed that multiple HTTP requests could be transmitted over the same TCP connection.

The expected sequence became:

```text
TCP connection
      ↓
HTTP request
      ↓
HTTP response
      ↓
same TCP connection
      ↓
next HTTP request
```

Normal operation no longer involved a TCP handshake for every frame.

This also made it possible to distinguish connection-establishment delays from delays occurring during an already-established TCP connection.

The persistent connection remained stable across many consecutive frames.

---

# 5. Investigation of Arduino-ESP32 HTTP Transmission

The Arduino-ESP32 implementation of `HTTPClient::POST()` was inspected.

For a byte buffer, the relevant path is approximately:

```text
HTTPClient::POST()
        ↓
HTTPClient::sendRequest()
        ↓
NetworkClient::write()
        ↓
socket / lwIP
        ↓
Wi-Fi networking stack
```

`HTTPClient::POST()` eventually transmits the payload through:

```cpp
_client->write(...)
```

The relevant `NetworkClient::write()` implementation uses socket polling and retry behavior.

Important constants include:

```cpp
WIFI_CLIENT_MAX_WRITE_RETRY     10
WIFI_CLIENT_SELECT_TIMEOUT_US   1000000
```

Therefore, an individual `write()` operation can remain inside the networking layer for a significant amount of time when the socket does not make immediate transmission progress.

Instrumentation of the application showed that multi-second delays can occur during an individual `_client->write()` call.

This moved the investigation below the HTTP protocol layer.

---

# 6. Application-Level Write Chunking

As a diagnostic experiment, the original implementation was modified to divide the JPEG payload into approximately 4 KB application-level writes.

This reduced the severity of the observed stalls.

However, the improvement was incomplete: an individual 4 KB write could still occasionally take several seconds.

This experiment demonstrated that the size of a single application-level write affects the observed behavior, but it did **not** identify the underlying cause.

Importantly, 4 KB chunking was a diagnostic experiment rather than the final explanation of the problem.

The later tests returned to the normal full-buffer `http.POST(frame->buf, frame->len)` path.

---

# 7. Camera-Independent Transmission Test

To determine whether the camera subsystem itself was required for the stalls, camera capture and JPEG generation were temporarily removed from the test.

A static buffer of approximately 53 KB was transmitted through the same persistent TCP connection.

The test demonstrated that multi-second delays could occur even without actively capturing a camera frame.

Some requests experienced delays of several seconds.

The server returned HTTP `400` because the static buffer was not a valid JPEG. This does not represent a network failure: the request reached the server and the server generated an HTTP response.

This experiment provided evidence that:

```text
Camera capture
JPEG encoding
Camera framebuffer
```

are not individually required for the transmission stalls to occur.

The investigation consequently shifted toward the ESP32 networking path.

---

# 8. Wi-Fi Power-Saving Investigation

Wi-Fi power saving was then disabled using:

```cpp
WiFi.setSleep(false);
```

The first tests continued to use a static payload so that camera processing would not affect the measurement.

Disabling Wi-Fi sleep substantially improved the behavior compared with the earlier configuration.

However, the improvement was not absolute.

A 100-frame static-payload test still contained several transmissions taking more than one second, including delays around:

```text
~1.9 s
~2.0 s
~2.3 s
~2.3 s
~6.1 s
```

Therefore:

```text
Wi-Fi sleep disabled
        ↓
large improvement
        ↓
but not complete elimination
```

The correct conclusion is that Wi-Fi power management is strongly associated with the observed behavior, but the available evidence does not establish it as the sole root cause.

---

# 9. Full Camera Test After Disabling Wi-Fi Sleep

A subsequent test used the real camera again while keeping Wi-Fi sleep disabled.

The ESP32 transmitted real JPEG frames through the persistent HTTP/TCP connection.

The test covered **200 frames**.

Results:

* all 200 requests returned HTTP `200`;
* the persistent TCP connection remained in use;
* no connection-establishment failures occurred;
* no reset or crash occurred during the run;
* no transmission was classified as a long transfer;
* normal POST times were generally around 100–200 ms;
* some frames took approximately 250–330 ms;
* JPEG sizes varied according to image content.

This is a significantly better result than the earlier static-payload experiments.

At this stage, the severe multi-second transmission problem appears to have been substantially mitigated by disabling Wi-Fi sleep.

However, this does not prove that Wi-Fi sleep was the only underlying factor.

---

# 10. TCP Capture Analysis

Earlier TCP captures contained genuine evidence of delayed or missing TCP data from the ESP32 side.

For example, previous captures showed situations where Ubuntu's ACK number remained behind the ESP32's transmitted sequence range until a missing segment arrived later.

This indicated that TCP data was not always arriving at Ubuntu in a continuous sequence.

Those earlier captures therefore supported an ESP32-side transmission problem rather than a Flask application problem.

However, the **latest tcpdump shows different behavior**.

In the latest capture, the ESP32 and Ubuntu exchanged TCP data with monotonically increasing sequence numbers and corresponding ACK advancement.

For example, the observed sequence progression follows the expected pattern:

```text
ESP32 → Ubuntu
1:283
283:1719
1719:3155
3155:4591
...
```

The Ubuntu ACKs advance correspondingly.

No obvious TCP out-of-order segment or retransmission is present in that latest capture.

This distinction is important:

```text
Earlier captures:
TCP transmission gaps / missing sequence ranges observed
```

versus:

```text
Latest capture:
ordered TCP transmission and advancing ACKs
```

Therefore, the earlier TCP-level anomaly is not reproduced in the latest capture.

Timestamp gaps between transmissions should not automatically be interpreted as packet misordering. A gap between packets can simply represent a period during which the ESP32 did not transmit anything.

---

# 11. Current Network Observations

The following observations have been consistent across the later tests:

* `WiFi.status() == WL_CONNECTED`;
* RSSI is generally around -50 to -60 dBm;
* the Ubuntu server is reachable;
* the HTTP receiver successfully processes requests;
* persistent TCP connections remain established;
* normal requests receive HTTP responses;
* the latest 200-frame real-camera test completed without a long transfer or reset.

This indicates that basic Wi-Fi connectivity and server availability are functioning correctly.

---

# 12. Current Localization of the Problem

The investigation can now be divided into two phases.

### Earlier phase

The strongest evidence pointed below the HTTP application layer:

```text
HTTPClient
    ↓
NetworkClient::write()
    ↓
lwIP / TCP socket
    ↓
ESP32 Wi-Fi networking
    ↓
Wi-Fi radio
```

Camera-independent tests demonstrated that the problem could occur without camera capture.

### Current phase

After disabling Wi-Fi sleep and returning to real camera frames, the severe stalls were no longer observed during the 200-frame test.

The latest TCP capture also does not reproduce the earlier TCP sequence anomalies.

Therefore, the current evidence supports the following interpretation:

```text
Wi-Fi power-management behavior
        +
ESP32 networking timing
        +
possibly other system-level interactions
```

were involved in the original intermittent behavior.

The exact mechanism responsible for the earlier multi-second stalls has not been isolated.

---

# 13. Current Mitigation

The current implementation uses:

1. **Persistent HTTP/TCP connection**
2. **Wi-Fi sleep disabled**
3. **Safe 3.3 V GPIO wiring using active-low inputs**
4. Normal full-buffer JPEG transmission through `HTTPClient::POST()`

The roles of these changes are different:

```text
Persistent TCP
    → removes repeated connection establishment

WiFi.setSleep(false)
    → substantially improves transmission stability

Safe GPIO wiring
    → removes unsafe 5 V input condition

Full-buffer POST
    → restores the intended application implementation
```

The earlier 4 KB write experiment demonstrated that smaller writes can influence the observed timing, but it is not currently required as the primary mitigation.

---

# 14. Remaining Issues

There are still several items that should be treated separately from the main transmission problem.

### GPIO ISR warning

The firmware reports:

```text
gpio_install_isr_service(...):
GPIO isr service already installed
```

This indicates that the GPIO interrupt service is being installed more than once.

It has not been established as the cause of the transmission stalls, but it should be cleaned up.

### ESP32 reset / boot behavior

Previous testing also produced:

```text
rst:0x1 (POWERON_RESET)
boot:0x3 (DOWNLOAD_BOOT...)
waiting for download
```

This is not an HTTP error.

The reset/boot behavior should be investigated separately, particularly because the unsafe 5 V GPIO connection was discovered during the same period.

If the reset no longer occurs with the corrected sensor wiring, that would provide useful evidence that the electrical configuration contributed to the earlier instability.

---

# 15. Current Conclusion

The investigation has progressively narrowed the original problem.

### Findings

```text
Repeated TCP connections
        ↓
Persistent TCP connection introduced
        ↓
Connection-establishment problem substantially reduced
```

```text
Unsafe 5 V GPIO input
        ↓
Sensors rewired to safe active-low 3.3 V configuration
        ↓
Electrical hazard removed
```

```text
Large application-level writes
        ↓
4 KB diagnostic experiment
        ↓
Stalls were reduced but not eliminated
```

```text
Wi-Fi sleep enabled
        ↓
Intermittent severe transmission stalls
```

```text
Wi-Fi sleep disabled
        ↓
Significant improvement
        ↓
200-frame real-camera test completed without long transfers
```

The latest evidence therefore indicates that **Wi-Fi power-saving behavior is an important factor in the original transmission instability**, while the exact mechanism of the earlier multi-second stalls remains unresolved.

The latest tcpdump also shows that the earlier TCP misordering/sequence-gap behavior is not present in the current capture.

The current state can therefore be summarized as:

```text
Original problem:
Intermittent multi-second ESP32 HTTP/TCP transmission stalls

Current result:
Severe stalls no longer reproduced in the 200-frame
real-camera test with Wi-Fi sleep disabled.

TCP capture:
Latest capture shows ordered transmission and advancing ACKs.

Root cause:
Not fully established.

Current practical mitigation:
Persistent TCP + Wi-Fi sleep disabled +
safe GPIO wiring.
```

Further investigation should now focus on **confirming long-term stability under realistic printer operation**, rather than repeatedly modifying the Flask receiver or HTTP protocol.

A remaining useful engineering question is whether the improved behavior persists when the complete system is running simultaneously: camera capture, filament interrupts, JPEG generation, HTTP transmission, and the printer itself.
