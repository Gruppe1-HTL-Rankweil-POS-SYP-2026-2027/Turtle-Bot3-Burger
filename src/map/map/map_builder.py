import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from nav_msgs.msg import OccupancyGrid, Odometry
from sensor_msgs.msg import LaserScan
from transforms3d.euler import quat2euler


class MapBuilder(Node):
    def __init__(self):
        super().__init__('map_builder')

        # .1 = 10Hz wie oft pro Sekunde
        self.declare_parameter('sende_intervall', .1)
        # Kaestchensize in m
        self.declare_parameter('resolution', 0.05)
        # Kartensize in kästchen
        self.declare_parameter('width', 400)
        self.declare_parameter('height', 400)
        # max hinderniss abstand
        self.declare_parameter('max_range', 3.5)
        # lidar 3,2 cm hinter der Mitte
        self.declare_parameter('lidar_x', -0.032)

        def param(name):
            return self.get_parameter(name).value

        self.res = param('resolution')
        self.width = param('width')
        self.height = param('height')
        self.origin_x = param('origin_x')
        self.origin_y = param('origin_y')
        self.max_range = param('max_range')
        self.lidar_x = param('lidar_x')
        self.rate = param('sende_intervall')

        # so map array eine mit wert wie wharscheinlich was dort isch
        # andere ob roboter des feld schonmal angeschaut hat
        self.map = np.zeros((self.height, self.width), dtype=np.float32)
        self.seen = np.zeros((self.height, self.width), dtype=bool)
        # position von roboter
        self.pose = None

        # subscriber fuer scan und odom
        self.subscription_scan = self.create_subscription(
            LaserScan, '/scan', self.scan_callback, qos_profile_sensor_data)
        self.subscription_odom = self.create_subscription(
            Odometry, '/odom', self.odom_callback, 10)

        # es gibt so RELIABLE und TRANSIENT_LOCAL
        # des wie so regeln von absänder und empfänger
        # empfänger muss mindestens so genau sein wie absämnder des will
        # kann aber auch genauer sein
        # zB publisher ist BEST_EFFORT dan kann sender mit
        # BEST_EFFORT krega oder mit RELIABLE
        # wenn publisher RELIABLE kriegt subscriber mit BEST_EFFORT nix
        # reliability:
        # BEST_EFFORT isch so wie UDP basically und
        # RELIABLE wie TCP verlorene pakete werden wiederholt
        # durability:
        # VOLATILE macht nix
        # TRANSIENT_LOCAL speichert letzter wert lokal für spätere subscriber
        # macht bei karten beides sin weil ma will net das infos verloren gehen
        # und wenn jemand des später braucht hot ma karte immernoch
        map_qos = QoSProfile(depth=1,
                             reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.publisher_ = self.create_publisher(
            OccupancyGrid, '/map_baseline', map_qos)

        self.create_timer(1.0 * rate, self.timer_callback)

    def odom_callback(self, msg):
        p = msg.pose.pose.position
        roll, pitch, yaw = quat2euler(msg.pose.pose.orientation)
        self.pose = (p.x, p.y, yaw)

    def scan_callback(self, msg):
        # kann nur mit odometrie daten berechnet werden wenn noch net bekommen abbruch
        if self.pose is None:
            return

        rx, ry, yaw = self.pose

        # oha numpy bechti isch safe stolz uf mi jz
        ranges = np.asarray(msg.ranges, dtype=float)
        # angle_min ist anfangswinkel
        # dann hat jeder messwert ein gewissen winkel abstand zum nächsten das angle_increment
        # wird mit dem index vom messwert multiplizier um
        # liste mit winkel von jedem wert zu kriegen
        angles = msg.angle_min + np.arange(len(ranges)) * msg.angle_increment

        # das einfach und kb jz um 1 Uhr Nachts so vile comments zu schreiben
        max_r = min(msg.range_max, self.max_range)
        # boolean maske oder wie ma des nent
        # isfinite ob net infinite und net NULL
        # und halt ob in range
        valid = np.isfinite(ranges) & (ranges >= msg.range_min) & (
            ranges <= max_r)

        # i bin bechtold so dankbar ohne ihn hät i mi bei dem task erschießen können
        r, a = ranges[valid], angles[valid]

        # des voll ez eig aber checkt ma mit text net
        # also schaut skitze "doc/map/map_builder/images/lidar_to_xy.png"
        # und i hob di skitze safe net macha müssa weil i nüm gwusst hob
        # was sin cos und tang isch jo safe net nur für wen o immer des
        # do liest ;D aka ich in 15min oder vladi. tobi und alexei checken sowieso
        lx = self.lidar_x + r * np.cos(a)
        ly = r * np.sin(a)

        # jz nurnoch us x und y abständen relativ zu roboter absolute positionen in karte macha
        # haha bin so motiviert
        # link zu neuer zeichnung sobald fertig >-<
        # doc/map/map_builder/images/local_to_global.png
        # also des nur problem bei der skitze
        # props gehen an minen dad der random buch us sinem schrank
        # zoga hot wo genau des was i bruch dinna stoht
        # doc/map/map_builder/images/Koordinatentransformationen.png

        # also als erstes drehen damit i nachher parallel ursprung verschieben kann
        # für weniger rechnungen cosyaw und sinyaw als variable schreiben
        cos_yaw = np.cos(yaw)
        sin_yaw = np.sin(yaw)

        x = lx * cos_yaw - ly * sin_yaw
        y = lx * sin_yaw + ly * cos_yaw
        # achso hob i irg an plan wie des funktioniert
        # NEIN
        # aber es steht in dem fetten uni mathe buch drin
        # also muss richtig sein

        # jz entspannt parallel zum globalen koordinatensystem verschieben
        x += rx
        y += ry

        # was wolt i eig machen aber mit dera funktion?
        # in die map schreiben entlich
        # karte hat fixe kaestchengröße hmmm mach i morgen kb jz

    def timer_callback(self):
        msg = String()
        msg.data = f'work in progress'
        self.publisher_.publish(msg)
        self.get_logger().info(f'Publishing: "{msg.data}"')


def main(args=None):
    rclpy.init(args=args)
    node = MapBuilder()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
