# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from setuptools import find_packages, setup

package_name = 'fault_detector_nodes'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    package_data={
        'fault_detector_nodes.vision': ['best.pt'],
        "fault_detector_nodes.management": [
        "web_ui/templates/*.html",
        "web_ui/static/css/*.css",
        "web_ui/static/js/*.js",
        ],
        
    },
    # include_package_data=True
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch',
        ['launch/launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='fir',
    maintainer_email='fir@todo.todo',
    description='TODO: Package description',
    license='AGPL-3.0-only',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'http_receiver = fault_detector_nodes.http_receiver:main',
            'vision_detector = fault_detector_nodes.vision_detector:main',
            'filament_monitor = fault_detector_nodes.filament_monitor:main',
            'fault_manager = fault_detector_nodes.fault_manager:main',
            'printer_motion_detector = fault_detector_nodes.printer_motion_srv:main',
            'alarm_manager = fault_detector_nodes.alarm_manager:main',
            'printer_controller = fault_detector_nodes.printer_controller:main',
        ],
    },
)
