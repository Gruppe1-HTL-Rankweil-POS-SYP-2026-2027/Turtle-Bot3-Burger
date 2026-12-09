from launch import LaunchDescription
from launch_ros.actions import Node

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
import launch_ros.actions

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import os, select, sys, termios, tty

def generate_launch_description():
    default = os.path.join(get_package_share_directory('robot_movement'), 'config.yaml')
    params = LaunchConfiguration('params_file')
    return LaunchDescription([DeclareLaunchArgument('params_file', default_value=default), launch_ros.actions.Node(package='robot_movement', executable='motor_controller', name='motor_controller', parameters=[params])])
