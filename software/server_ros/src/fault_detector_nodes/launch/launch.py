from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='fault_detector_nodes',
            namespace='/',
            executable='http_receiver',
            name='http_receiver',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer01',
            executable='vision_detector',
            name='vision_detector',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer02',
            executable='vision_detector',
            name='vision_detector',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer01',
            executable='filament_monitor',
            name='filament_monitor',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer02',
            executable='filament_monitor',
            name='filament_monitor',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer01',
            executable='printer_motion_detector',
            name='printer_motion_detector',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer02',
            executable='printer_motion_detector',
            name='printer_motion_detector',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer01',
            executable='fault_manager',
            name='fault_manager',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer02',
            executable='fault_manager',
            name='fault_manager',
        ),
        Node(
            package='fault_detector_nodes',
            namespace='/',
            executable='alarm_manager',
            name='alarm_manager',
        ),

        Node(
            package='fault_detector_nodes',
            namespace='printer01',
            executable='printer_controller',
            name='printer_controller',
            parameters=[{
                'backend': 'marlin',
                'serial_port': '/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0',
                'baud_rate': 250000,
            }]
        ),
        Node(
            package='fault_detector_nodes',
            namespace='printer02',
            executable='printer_controller',
            name='printer_controller',
            parameters=[{
                'backend': 'mock',
            }]
        )
])
