## Equipment Removal

The Web UI supports removing registered ESP32-CAM devices and physical printers from the system configuration.

Equipment removal includes safeguards to prevent deleting devices that are still managed by running ROS 2 nodes.

### Remove a Device

1. Open **Configuration → Remove Equipment**.
2. Select the registered ESP32-CAM device.
3. Click **Remove Device** and confirm.
4. If the device's ROS monitoring nodes are running, stop the ROS 2 application and try again.

When a device is removed:

- Its registration is deleted from `config.yaml`.
- Its associated monitor configuration is deleted.
- Its authentication credentials are revoked.
- Any associated physical printer remains registered.
- Other devices, monitors, and printers are unaffected.

**Important:** Device removal does not stop, cancel, or resume a physical printer.

#### Runtime Protection

The server checks the ROS 2 runtime before permitting device removal.

| Condition | Result |
|---|---|
| Device's monitoring nodes are running | Deletion rejected |
| ROS runtime state cannot be verified | Deletion rejected |
| Device's monitoring nodes have stopped | Deletion permitted |
| Device does not exist | `404 Not Found` |

This prevents configuration changes from deleting equipment that is still in use by the running monitoring system.

### Remove a Printer

A printer can only be removed when no monitor is associated with it.

To remove an associated printer:

1. Open **Configuration → Remove Equipment**.
2. Select the monitor associated with the printer.
3. Click **Detach Printer**.
4. Select the printer.
5. Click **Remove Printer** and confirm.

Detaching a printer removes its association with the monitor without deleting either configuration.

Deleting the detached printer removes its entry from `config.yaml`.

Printer removal does not send commands to the physical printer.

### REST API

Equipment management is available through the authenticated Web UI API.

| Method | Endpoint | Description |
|---|---|---|
| `PATCH` | `/api/v1/monitors/<monitor_id>/printer` | Associate or detach a printer |
| `DELETE` | `/api/v1/devices/<device_id>` | Remove a device and its monitor |
| `DELETE` | `/api/v1/printers/<printer_id>` | Remove an unassociated printer |

To detach a printer, send:

```http
PATCH /api/v1/monitors/monitor01/printer
Content-Type: application/json
```

```json
{
  "printer_id": null
}
```

Mutating requests require administrator authentication and CSRF protection.

### Configuration Persistence

Equipment changes are saved to the server's configuration.

Default configuration location:

```text
~/.config/fault-detector/config.yaml
```

Device credentials are maintained separately:

```text
~/.config/fault-detector/device_credentials.json
```

The credential store must remain protected against unauthorized access.

Changes to the equipment registry require a ROS 2 restart before the running node topology reflects the updated configuration.

### Safety Considerations

- Device deletion is blocked while its monitoring nodes are active.
- Runtime verification failures prevent device deletion.
- Associated printers cannot be deleted.
- Device removal revokes its authentication credentials.
- Removing equipment does not automatically stop ROS nodes.
- Removing equipment does not send printer-control commands.

### Verification

Tested on:

- Windows — configuration management, Flask API and frontend tests.
- Ubuntu 24.04 LTS — ROS 2 Jazzy integration.

Verified behavior includes:

- Active-device deletion protection.
- Successful device removal after ROS shutdown.
- Associated monitor removal.
- Device credential revocation.
- Associated-printer deletion protection.
- Printer detachment and deletion.
- Preservation of unrelated equipment.
- Successful ROS restart without deleted equipment.
