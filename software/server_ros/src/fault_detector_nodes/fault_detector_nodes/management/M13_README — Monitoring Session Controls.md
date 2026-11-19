## Monitoring Session Controls

The Web UI provides independent Start and End Monitoring controls for each registered ESP32-CAM device.

Monitoring sessions are managed by the server and controlled through ROS 2 services.

### Starting Monitoring

1. Power on the ESP32-CAM and ensure it is connected to the server.
2. Open the Web UI dashboard.
3. Wait until the device reports `Connected (idle)`.
4. Click **Start Monitoring**.

The ESP32-CAM begins capturing and transmitting camera frames and filament sensor telemetry.

The dashboard displays **MONITORING ACTIVE**.

The Start button is disabled when the device is offline, its monitoring session is already active, or the monitoring service is unavailable.

### Ending Monitoring

Click **End Monitoring** on the corresponding monitor card.

The server:

1. Changes the monitoring state to `INACTIVE`.
2. Stops accepting new frames from that device.
3. Requests a fault reset through the existing ROS 2 `ResetFault` service.
4. Clears existing fault states and detection history.
5. Clears associated alarms through the existing fault-event mechanism.

The ESP32-CAM stops transmitting frames after receiving the updated monitoring state.

**Ending monitoring does not cancel or resume the physical printer.**

Fault reset is asynchronous. Previously queued ROS messages may still be processed after monitoring is stopped.

### ESP32-CAM Communication

Each ESP32-CAM periodically checks its monitoring state using an authenticated HTTP request:

```http
GET /api/v1/devices/<device_id>/monitoring
X-Authorization: Bearer <device_token>
```

Example response:

```json
{
  "monitoring": "inactive",
  "poll_interval_ms": 2000,
  "buzzer": "OFF"
}
```

The client polls approximately every 2 seconds.

When monitoring is active, it transmits camera frames and filament sensor telemetry approximately every 3 seconds.

### Device Availability

The server uses authenticated monitoring requests as a heartbeat, even when monitoring is inactive.

| Device status | Description |
|---|---|
| Receiving | Connected and transmitting recent frames |
| Connected (idle) | Connected and polling, without transmitting frames |
| Offline | No recent authenticated heartbeat |
| Never seen | No authenticated communication received |

The dashboard uses device availability to control the Start button.

An active monitoring session can still be ended if the device disconnects.

### Multi-Client Support

Each registered monitor has an independent monitoring state.

Starting or ending one monitoring session does not change another monitor's state.

Monitoring sessions are stored in server memory and default to `INACTIVE` after a server restart.

### ROS 2 Services

Each monitor exposes three services:

| Service | Type |
|---|---|
| `/<monitor_id>/monitoring/start` | `std_srvs/srv/Trigger` |
| `/<monitor_id>/monitoring/end` | `std_srvs/srv/Trigger` |
| `/<monitor_id>/monitoring/status` | `fault_detector_interfaces/srv/GetMonitoringStatus` |

For example, to start monitoring:

```bash
ros2 service call /monitor01/monitoring/start \
std_srvs/srv/Trigger '{}'
```

To end monitoring:

```bash
ros2 service call /monitor01/monitoring/end \
std_srvs/srv/Trigger '{}'
```

To check monitoring status:

```bash
ros2 service call /monitor01/monitoring/status \
fault_detector_interfaces/srv/GetMonitoringStatus '{}'
```

### Safety Considerations

- Monitoring defaults to inactive after server startup.
- Clients stop transmitting when monitoring authorization cannot be refreshed.
- Ending monitoring does not automatically resume or cancel a print.
- Stopping monitoring is not an emergency-stop mechanism.
- Previously queued ROS messages and asynchronous reset operations may briefly outlive the End request.
- Always verify the physical printer's condition before resuming a print.