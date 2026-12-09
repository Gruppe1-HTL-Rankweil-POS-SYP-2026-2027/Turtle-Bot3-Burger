import rclpy
from launch.conditions import LaunchConfigurationNotEquals
from rclpy.node import Node
from rclpy.clock import Clock
from geometry_msgs.msg import Twist, TwistStamped
from sensor_msgs.msg import LaserScan
import numpy as np
import math
from rclpy.qos import qos_profile_sensor_data

import os, select, sys, termios, tty

class MotorController(Node):
    def __init__(self):
        super().__init__('motor_controller')
        self.declare_parameter('max_linear', 0.22) # Default Value
        self.declare_parameter('max_angular', 2.84) # Default Value
        self.declare_parameter('timeout', 0.5) # Default Value
        self.declare_parameter('min_space', 0.25) # Default Value

        self.linear = 0.0
        self.angular = 0.0
        self.last_message_time = None

        self.to_close_to_wall = False

        self.subscription = self.create_subscription(
            Twist, '/cmd_vel_key', self.listener_callback, 10)
        self.subscription_scan = self.create_subscription(
            LaserScan, '/scan', self.listener_callback_scan, qos_profile_sensor_data)
        self.publisher_ = self.create_publisher(TwistStamped, '/cmd_vel', 10)
        self.timer = self.create_timer(0.1, self.timer_callback)

    def listener_callback(self, msg):
        self.get_logger().info(f'I heard: linear x:"{msg.linear.x} angular z: {msg.angular.z}"')

        self.last_message_time = self.get_clock().now()

        self.linear = self.get_parameter('max_linear').value if msg.linear.x > self.get_parameter('max_linear').value else -self.get_parameter('max_linear').value if msg.linear.x < -self.get_parameter('max_linear').value else msg.linear.x
        self.angular =  self.get_parameter('max_angular').value if msg.angular.z > self.get_parameter('max_angular').value else -self.get_parameter('max_angular').value if msg.angular.z < -self.get_parameter('max_angular').value else msg.angular.z

    def listener_callback_scan(self, msg):
        ranges = np.array(msg.ranges)
        angles = msg.angle_min + np.arange(len(ranges)) * msg.angle_increment

        valid = np.isfinite(ranges) & (ranges >= msg.range_min) & (ranges <= msg.range_max)
        ranges, angles = ranges[valid], angles[valid]

        mask = angle_diff(angles, math.radians(0.0)) <= math.radians(30.0)
        front = ranges[mask]
        front_min = float(front.min()) if front.size else float('inf')

        self.to_close_to_wall = False if front_min >= self.get_parameter('min_space').value else True


    def timer_callback(self):
        msg = TwistStamped()
        msg.header.stamp = Clock().now().to_msg()
        msg.header.frame_id = ''
        if self.last_message_time is not None and (self.get_clock().now() - self.last_message_time).nanoseconds/1e9 > self.get_parameter('timeout').value:
            msg.twist.linear.x = 0.0
            msg.twist.angular.z = 0.0
        elif self.to_close_to_wall and self.linear > 0.0:
            msg.twist.linear.x = 0.0
            msg.twist.angular.z = self.angular
        else:
            msg.twist.linear.x = self.linear
            msg.twist.angular.z = self.angular
        self.publisher_.publish(msg)



def main(args=None):
    rclpy.init(args=args)
    node = MotorController()
    try:
        rclpy.spin(node)
    except:
        pass
    finally:
        if rclpy.ok():
            msg = TwistStamped()
            msg.header.stamp = Clock().now().to_msg()
            msg.header.frame_id = ''
            msg.twist.linear.x = 0.0
            msg.twist.angular.z = 0.0
            node.publisher_.publish(msg)
        node.destroy_node()
        rclpy.try_shutdown()

def angle_diff(a, b):
    return np.abs((a - b + math.pi) % (2 * math.pi) - math.pi)  # Ergebnis 0 ... π

if __name__ == '__main__':
    main()