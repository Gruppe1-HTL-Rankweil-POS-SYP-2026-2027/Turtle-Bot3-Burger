from launch import LaunchDescription
from launch_ros.actions import Node

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
import launch_ros.actions
from launch_ros.substitutions import FindPackageShare

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import os, select, sys, termios, tty

def generate_launch_description():
    param_path = PathJoinSubstitution([
        FindPackageShare('robot_movement'),
        'config',
        ['config_', LaunchConfiguration('mode'), '.yaml']
    ])
    return LaunchDescription([
        DeclareLaunchArgument('mode', default_value='real', choices=['real', 'sim']),
        launch_ros.actions.Node(package='robot_movement', executable='keyboard_teleop', name='keyboard_teleop', prefix=['xterm -fullscreen -fa Monospace -fs 20 -e'], parameters=[param_path]),
        launch_ros.actions.Node(package='robot_movement', executable='motor_controller', name='motor_controller', parameters=[param_path])
        ]
    )