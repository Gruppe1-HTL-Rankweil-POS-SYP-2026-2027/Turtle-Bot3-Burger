from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from rclpy.node import Node
import rclpy
import numpy as np
import math

class LidarMonitor(Node):
    def __init__(self):
        super().__init__('lidar_monitor')

        # wenn ein LaserScan von /scan kommt wird listener_callback ausgeführt
        self.subscription = self.create_subscription(LaserScan, '/scan', self.listener_callback, 10)

        # wenn ein Odometry von /odom kommt wird on_odom ausgeführt
        self.subscription = self.create_subscription(Odometry, '/odom', self.on_odom, 10)
        self.last_pos = None
        self.distance = 0.0

    def listener_callback(self, msg):
        # 360 strecken (eine pro °)
        ranges = np.array(msg.ranges)
        angles = msg.angle_min + np.arange(len(ranges)) * msg.angle_increment

        # holt nur Reele Zahlen und Zahlen die in der Range sind
        valid = np.isfinite(ranges) & (ranges >= msg.range_min) & (ranges <= msg.range_max)

        # nur die gültigen Zahlen behalten
        ranges, angles = ranges[valid], angles[valid]

        # nur die Messungen in 15° vor dem Roboter (7.5° nach links und 7.5° nach rechts)
        diff = np.abs((angles + math.pi) % (2 * math.pi) - math.pi)
        ranges = ranges[diff <= math.radians(7.5)]

        # wenn es keine Strecken gibt, wird abgebrochen
        if ranges.size == 0:
            return

        print('\033[H\033[J', end='')
        print(f'Vorne: {np.min(ranges):5.2f} m |' + '#' * int(np.min(ranges) / 3.0 * 30))
        print(f"Gefahren: {self.distance:5.2f} m")
        # 5.2f heißt das es 5 Zeichen minimum gibt und davon sind 2 immer nach dem Komma
        # wenn eine Zahl weniger als 5 Zeichen hat wird sie aufgefüllt mit leeren Zeichen

        
    def on_odom(self, msg):
        # holt die aktuelle Position in p.x und p.y
        p = msg.pose.pose.position 

        # erste self.last_pos überspringen weil sie None ist
        if self.last_pos is not None: 

            # die Distanz vom letzten Punkt zum jetzigen und es wird zur Gesamtstrecke hinzugefügt
            self.distance += math.hypot(p.x - self.last_pos[0], p.y - self.last_pos[1]) 
            
        self.last_pos = (p.x, p.y) # den Punkt updaten


def main(args=None):
    rclpy.init(args=args)
    node = LidarMonitor()
    try:
        rclpy.spin(node)
    except:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()

if __name__ == '__main__':
    main()