# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, OpaqueFunction, RegisterEventHandler, EmitEvent
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.parameter_descriptions import ParameterValue
import json
from pathlib import Path

from fault_detector_nodes.management import ConfigManager


def launch_setup(context, *args, **kwargs):
    config_path = LaunchConfiguration("config_file").perform(context)
    secrets_path = LaunchConfiguration("secrets_file").perform(context)
    credentials_path = LaunchConfiguration("device_credentials_file").perform(context)
    config_manager = ConfigManager(config_path)
    config = config_manager.load()

    device_to_monitor = {device_id: device_config["monitor_id"] for device_id, device_config in config["devices"].items()}
    registry_json = json.dumps(device_to_monitor)
    
    monitor_to_device = {monitor_id: device_id for device_id, monitor_id in device_to_monitor.items()}

    printer_monitors = [
        monitor_id
        for monitor_id, monitor_config in config["monitors"].items()
        if (
                monitor_config["printer_id"] is not None
                and config["printers"][monitor_config["printer_id"]]["backend"] != "none"
        )
    ]


    alarm_settings = {monitor_id: monitor_config["alarms"]for monitor_id, monitor_config in config["monitors"].items()}
    alarm_settings_json = json.dumps(alarm_settings)

    actions = []

    # Create global nodes.
    actions.append(
        Node(
            package="fault_detector_nodes",
            executable='http_receiver',
            name='http_receiver',
            namespace='/',
            parameters=[{
                "device_registry": ParameterValue(registry_json, value_type=str),
                "host": config["server"]["receiver"]["host"],
                "port": config["server"]["receiver"]["port"],
                "device_credentials_file": credentials_path,
                "printer_monitors": ParameterValue(
                    json.dumps(printer_monitors),
                    value_type=str
                ),
            }]
        )
    )
    actions.append(
        Node(
            package="fault_detector_nodes",
            executable='alarm_manager',
            name='alarm_manager',
            namespace='/',
            parameters=[{
                "device_registry": ParameterValue(registry_json, value_type=str),
                "alarm_settings": ParameterValue(alarm_settings_json, value_type=str),
                "secrets_file": secrets_path,
            }]
        )
    )
    # Create printer-specific nodes.
    for monitor_id, monitor_config in config["monitors"].items():
        node_parameters = {
            "filament_monitor": {
                "filament_motion_timeout_ms":
                    monitor_config["detection"]["filament"]["filament_motion_timeout_ms"],
                "preparation_timeout_ms":
                    monitor_config["detection"]["filament"].get("preparation_timeout_ms", 600000)
            },

            "fault_manager": {
                **monitor_config["detection"]["spaghetti"],
                "device_id": ParameterValue(monitor_to_device.get(monitor_id, ""), value_type=str)
            }
        }
        for executable in (
            "vision_detector",
            "filament_monitor",
            "printer_motion_detector",
            "fault_manager",
        ):
            actions.append(
                Node(
                    package="fault_detector_nodes",
                    executable=executable,
                    name=executable,
                    namespace=monitor_id,
                    parameters=[node_parameters.get(executable, {})]
                )
            )

        if monitor_config["printer_id"] is None:
            continue
    
        printer_config = config["printers"][monitor_config["printer_id"]]
        backend = printer_config["backend"]  
        if backend == "none":
            continue
        
        controller_params = {"backend": backend}
        if backend == "marlin":
            controller_params.update(printer_config["connection"])
        actions.append(
            Node(
                package="fault_detector_nodes",
                executable='printer_controller',
                name='printer_controller',
                namespace=monitor_id,
                parameters=[controller_params]
            )
        )

    # If any required child exits, do not leave a partially running detector.
    handlers = [RegisterEventHandler(OnProcessExit(target_action=node,
                on_exit=[EmitEvent(event=Shutdown(reason="A monitoring node exited"))]))
                for node in actions]
    return handlers + actions


def generate_launch_description():

    config_dir = Path.home() / ".config" / "fault-detector"

    config_file = config_dir / "config.yaml"
    secrets_file = config_dir / "secrets.yaml"
    credentials_file = config_dir / "device_credentials.json"
    return LaunchDescription([
        DeclareLaunchArgument(
            "config_file",
            default_value=str(config_file),
            description="Path to system configuration file"
        ),
        DeclareLaunchArgument(
            "secrets_file",
            default_value=str(secrets_file),
            description="Path to protected secrets.yaml"
        ),
        DeclareLaunchArgument(
            "device_credentials_file",
            default_value=str(credentials_file),
            description="Path to device credentials.json"
        ),
        OpaqueFunction(function=launch_setup),
    ])
