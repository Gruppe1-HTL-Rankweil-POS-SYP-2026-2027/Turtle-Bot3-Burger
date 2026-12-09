import math
from sensor_msgs.msg import LaserScan
from rclpy.node import Node
import rclpy
import numpy as np

class LidarMonitor(Node):
    def __init__(self):
        super().__init__('lidar_monitor')
        self.subscription = self.create_subscription(LaserScan, '/scan', self.listener_callback, 10)
        # self.subscription = self.create_subscription(LaserScan, '/odom', self.listener_callback, 10)

    def listener_callback(self, msg):
        self.get_logger().info(msg.ranges)
        

def main(args=None):
    rclpy.init(args=args)
    node = LidarMonitor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
