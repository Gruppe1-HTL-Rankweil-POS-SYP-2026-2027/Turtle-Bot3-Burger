from gi.overrides.keysyms import value
from mpmath.calculus.calculus import defun

import rclpy
from launch.conditions import LaunchConfigurationNotEquals
from rclpy.node import Node
from rclpy.clock import Clock
from geometry_msgs.msg import Twist, TwistStamped

import os, select, sys, termios, tty

class MotorController(Node):
    def __init__(self):
        super().__init__('motor_controller')
        self.declare_parameter('max_linear', 0.22) # Default Value
        self.declare_parameter('max_angular', 2.84) # Default Value
        self.declare_parameter('timeout', 0.5) # Default Value

        self.subscription = self.create_subscription(
            Twist, '/cmd_vel_key', self.listener_callback, 10)
        self.publisher_ = self.create_publisher(TwistStamped, '/cmd_vel', 10)

    def listener_callback(self, msg):
        self.get_logger().info(f'I heard: linear x:"{msg.linear.x} angular z: {msg.angular.z}"')
        msg = TwistStamped()
        msg.header.stamp = Clock().now().to_msg()
        msg.header.frame_id = ''
        msg.twist.linear.x = self.get_parameter('max_linear').value if msg.linear.x > self.get_parameter('max_linear').value else msg.linear.x
        msg.twist.angular.z = self.get_parameter('max_angular').value if msg.angular.z > self.get_parameter('max_angular').value else msg.angular.z
        self.publisher_.publish(msg)
        # TODO: 10hz publishing

def main(args=None):
    rclpy.init(args=args)
    node = MotorController()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()