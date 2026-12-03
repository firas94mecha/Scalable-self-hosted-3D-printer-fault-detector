# Troubleshooting ROS 2 discovery failures

## Symptoms

The monitoring backend starts, but the Dashboard or Quick Wizard reports:

```text
ROS readiness failed; stop or restart the managed unit.
```

Typical diagnostics include:

- The systemd monitoring unit is active (`unit_active: true`).
- The HTTP receiver responds successfully (`receiver_ready: true`).
- Expected ROS nodes and services are missing (`ready: false`).
- Restarting the backend may not help until the Web UI process is also restarted.
- The failure may occur after switching between a Wi-Fi hotspot and another network during ESP32 provisioning.

The systemd journal may also contain Cyclone DDS transport errors such as:

```text
ddsi_udp_conn_write to udp/192.0.2.1:17914 failed with retcode -1
```

The absence of these errors does not rule out a discovery problem.

## Cause

DDS uses network interfaces for ROS 2 discovery and communication. Changes to available interfaces or IP addresses can disrupt communication, even when all ROS nodes run on the same host.

This behavior was observed during integration testing on Ubuntu 24.04 with ROS 2 Jazzy. Explicitly restricting Cyclone DDS to the loopback interface resolved the reproduced readiness failure, including after reverting the experimental Web UI lifecycle patches. The precise internal DDS failure mechanism was not established.

The ESP32 clients communicate with the server using HTTP, not DDS. In a single-host server deployment, ROS communication can therefore be restricted to loopback without preventing ESP32 clients from reaching the HTTP receiver over the network.

## Initial checks

From the repository root, load the same ROS environment used by the Web UI launcher:

```bash
source software/server_ros/launcher/load_environment.sh
```

Check the monitoring unit, receiver and ROS graph:

```bash
systemctl --user status fault-detector-monitoring.service --no-pager
curl -fsS http://127.0.0.1:8080/health
ros2 node list --no-daemon --spin-time 5
journalctl --user -u fault-detector-monitoring.service -n 80 --no-pager
```

Adjust the receiver port if it differs from the default `8080`. If the receiver is unavailable, the monitoring unit has crashed, or a required node fails to initialize, investigate those errors first. This workaround is intended for discovery failures, not every readiness failure.

An offline ESP32 may prevent device connectivity verification, but it should not prevent the monitoring backend itself from becoming ready.

## Optional workaround: Cyclone DDS over loopback

> **Scope:** Use this workaround only on affected single-host deployments. It is not a mandatory installation step. Do not apply it to a working installation or a deployment that requires ROS communication across multiple computers.

### 1. Stop the monitoring backend and Web UI

Ensure that interrupting fault monitoring is safe before proceeding. Stopping monitoring does not pause or cancel a physical print.

```bash
systemctl --user stop fault-detector-monitoring.service
pgrep -af web_ui_manager.py
```

Prefer stopping the backend through Dashboard when it is available. If the Web UI was started in a foreground terminal, stop it with `Ctrl+C`. For a background process, verify the PID and its command and workspace (for example `ps -p PID -o pid,args` and `readlink -f /proc/PID/cwd`, replacing `PID` with the actual number), then send `kill -TERM PID` only to that verified process. Do not use a broad process-name kill. Confirm that both components are stopped before continuing:

```bash
systemctl --user is-active fault-detector-monitoring.service
pgrep -af web_ui_manager.py
```

### 2. Install Cyclone DDS for ROS 2 Jazzy

```bash
sudo apt update
sudo apt install ros-jazzy-rmw-cyclonedds-cpp
```

Skip this step if the middleware is already installed. No ROS workspace rebuild is required.

### 3. Create a local DDS configuration

Create `~/.config/fault-detector/cyclonedds-local.xml`:

```bash
mkdir -p ~/.config/fault-detector
nano ~/.config/fault-detector/cyclonedds-local.xml
```

Use the following configuration:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<CycloneDDS>
    <Domain Id="any">
        <General>
            <Interfaces>
                <NetworkInterface name="lo"/>
            </Interfaces>
            <AllowMulticast>false</AllowMulticast>
        </General>
        <Discovery>
            <ParticipantIndex>auto</ParticipantIndex>
            <Peers>
                <Peer Address="127.0.0.1"/>
            </Peers>
        </Discovery>
    </Domain>
</CycloneDDS>
```

This configuration selects the loopback interface explicitly, disables multicast, and enables local unicast discovery using automatically assigned participant indices.

### 4. Configure the launcher environment

Back up the existing environment file and edit it. If the backup already exists, preserve it and choose a new backup name before proceeding. Keep the private file permissions intact:

```bash
cp -pi ~/.config/fault-detector/web.env ~/.config/fault-detector/web.env.before-dds
nano ~/.config/fault-detector/web.env
```

Add or update these variables, preserving all other settings:

```bash
RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
ROS_DOMAIN_ID=42
ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
CYCLONEDDS_URI='file:///home/YOUR_USERNAME/.config/fault-detector/cyclonedds-local.xml'
```

Replace `/home/YOUR_USERNAME` with your actual absolute home directory. Domain `42` is the value used in the verified setup; it is not required by the fault detector. You may retain another domain ID if all participating ROS processes use the same value.

The Web UI, managed ROS backend and diagnostic ROS CLI must use a consistent DDS configuration. Keep these machine-specific settings outside the repository. Do not commit `web.env`, credentials or secrets.

### 5. Relaunch the Web UI

From the repository root:

```bash
./software/server_ros/launcher/launch_web_ui.sh
```

Start the monitoring backend from the Dashboard. It should report **Ready** once all required ROS nodes, services and the receiver are available.

## Verification

In a separate terminal, from the repository root, load the updated environment and stop any old ROS CLI daemon before checking discovery:

```bash
source software/server_ros/launcher/load_environment.sh
ros2 daemon stop
ros2 node list --no-daemon --spin-time 5
ros2 service list
```

Verify the following with no active print at risk:

- The Dashboard can start, stop and restart the backend.
- The ROS graph contains all expected nodes for the saved monitor configuration.
- The Quick Wizard can register and provision an ESP32 client.
- The backend becomes ready after the normal hotspot/Wi-Fi transition.
- With the ESP32 connected and correctly configured, **Verify connection** and **Finish** succeed.
- The receiver remains reachable by ESP32 clients at the server's current LAN address and configured HTTP port.

Loopback isolation does not change the receiver's HTTP bind address. It also does not automatically update the server address stored on an ESP32 when the server's LAN address changes.

For larger deployments, check Cyclone DDS participant-index limits if logs report that no free participant index is available. The tested configuration is not a scalability guarantee.

## Rollback

If the workaround is unsuitable, stop the backend and Web UI as described above, then restore the saved environment (provided no other necessary settings have changed since the backup):

```bash
cp -p ~/.config/fault-detector/web.env.before-dds ~/.config/fault-detector/web.env
```

Alternatively, restore only the four DDS-related variables to their previous values. The XML file and installed Cyclone DDS package can remain in place; the file is inactive when it is no longer referenced by `CYCLONEDDS_URI`.

Load the restored environment in diagnostic terminals, stop the ROS CLI daemon, and relaunch the Web UI.

## References

- [ROS 2: RMW implementation — Cyclone DDS (Jazzy)](https://docs.ros.org/en/jazzy/Installation/RMW-Implementations/DDS-Implementations/Working-with-Eclipse-CycloneDDS.html)
- [Cyclone DDS: Networking interfaces](https://cyclonedds.io/docs/cyclonedds/latest/config/network_interfaces.html)
- [Cyclone DDS: Configuration file reference](https://cyclonedds.io/docs/cyclonedds/latest/config/config_file_reference.html)
- [Related upstream report: ROS 2 communication stopped between nodes on the same machine when network is down (rmw_cyclonedds #483)](https://github.com/ros2/rmw_cyclonedds/issues/483)

The upstream report describes a related failure mode; it is not proof that the fault detector encountered the identical internal middleware defect.
