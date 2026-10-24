from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='fault_detector_nodes',
            namespace='printer1',
            executable='http_receiver',
            name='http_receiver',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer1',
            executable='vision_detector',
            name='vision_detector',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer1',
            executable='filament_monitor',
            name='filament_monitor',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer1',
            executable='printer_motion_detector',
            name='printer_motion_detector',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer1',
            executable='fault_manager',
            name='fault_manager',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer1',
            executable='alarm_manager',
            name='alarm_manager',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer1',
            executable='printer_controller',
            name='printer_controller',
        ),
])
