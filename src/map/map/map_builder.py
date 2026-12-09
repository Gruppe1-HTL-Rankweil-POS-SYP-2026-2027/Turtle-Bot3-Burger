import rclpy
import numpy as np
import datetime
import tty
import os
import select
import sys
from typing import Any
from rclpy.qos import DurabilityPolicy, qos_profile_sensor_data, QoSProfile, ReliabilityPolicy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from nav_msgs.msg import OccupancyGrid, Odometry
from sensor_msgs.msg import LaserScan
from std_srvs.srv import Trigger
from transforms3d.euler import quat2euler
from PIL import Image, ImageDraw


class MapBuilder(Node):
    def __init__(self):
        super().__init__('map_builder')
        # von tobis keyboard input stebitzt
        self.fd = sys.stdin.fileno()

        # .1 = 10Hz wie oft pro Sekunde
        self.declare_parameter('sende_intervall', .1)
        # Kaestchensize in m
        self.declare_parameter('resolution', 0.05)
        # Kartensize in kästchen
        self.declare_parameter('width', 400)
        self.declare_parameter('height', 400)
        # Karten ursprung
        self.declare_parameter('ursprung_x', 200)
        self.declare_parameter('ursprung_y', 200)
        # max hinderniss abstand
        self.declare_parameter('max_range', 3.5)
        # lidar 3,2 cm hinter der Mitte
        self.declare_parameter('lidar_x', -0.032)
        # map path code will add "_<date>.png"
        self.declare_parameter('map_path', "assets/maps/map")

        def param(name) -> Any:
            return self.get_parameter(name).value

        self.res = param("resolution")
        self.width = param("width")
        self.height = param("height")
        self.max_range = param("max_range")
        self.lidar_x = param("lidar_x")
        self.rate = param("sende_intervall")
        self.map_path = param("map_path")
        self.ursprung_x = param("ursprung_x")
        self.ursprung_y = param("ursprung_y")
        self.rxk = 0  # um roboter auf png einzuzeichnen
        self.ryk = 0

        # so map array -1 unbekannt 0 frei 1-100 wie viel belegt
        # am einfachsten jeder frame wo was oben ist +1 cap bei 100
        # wenn nix oben = 0
        self.map = np.zeros((self.height, self.width), dtype=np.int8)-1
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

        self.create_timer(1.0 * self.rate, self.timer_callback)

    def odom_callback(self, msg):
        p = msg.pose.pose.position
        x = msg.pose.pose.orientation.x
        y = msg.pose.pose.orientation.y
        z = msg.pose.pose.orientation.z
        w = msg.pose.pose.orientation.w
        roll, pitch, yaw = quat2euler([w, x, y, z])
        self.pose = (p.x, p.y, yaw)

    def scan_callback(self, msg):
        # kann nur mit odometrie daten berechnet werden wenn noch net bekommen abbruch
        if self.pose is None:
            return

        # WICHTIG
        # NAMING von VARIABLEN
        # r = roboter
        # h = hinderniss
        # l = lokales koordinatensystem; ohne l => global
        # x,y ob x oder y koordinate
        # k = kaestchen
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
        mask = np.isfinite(ranges) & (ranges >= msg.range_min) & (
            ranges <= max_r)

        # i bin bechtold so dankbar ohne ihn hät i mi bei dem task erschießen können
        r, a = ranges[mask], angles[mask]

        # des voll ez eig aber checkt ma mit text net
        # also schaut skitze "doc/map/map_builder/images/lidar_to_xy.png"
        # und i hob di skitze safe net macha müssa weil i nüm gwusst hob
        # was sin cos und tang isch jo safe net nur für wen o immer des
        # do liest ;D aka ich in 15min oder vladi. tobi und alexei checken sowieso
        hlx = self.lidar_x + r * np.cos(a)
        hly = r * np.sin(a)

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

        hx = hlx * cos_yaw - hly * sin_yaw
        hy = hlx * sin_yaw + hly * cos_yaw
        # achso hob i irg an plan wie des funktioniert
        # NEIN
        # aber es steht in dem fetten uni mathe buch drin
        # also muss richtig sein

        # jz entspannt parallel zum globalen koordinatensystem verschieben
        hx += rx
        hy += ry

        # was wolt i eig machen aber mit dera funktion?
        # in die map schreiben entlich
        # karte hat fixe kaestchengröße hmmm mach i morgen kb jz

        # meine kommentare inzwischen einf tagebuch geworden haha

        # mir haben unsere map wo mirt unsere meswerte jz einzeichnen wollen
        # dia hot a resolution vu zB 5cm den  machen wir /5cm um bei unserer map
        # für 1m 20 kästchen zum krega
        # astype int damit ma x und y als kästchen index galei verwend können
        # es gibt nur ganze koa halba kästchen
        hxk = (hx/self.res).astype(int)
        hyk = (hy/self.res).astype(int)

        # mit jeder detection bei zelle eins nach oben ght net am anfang = -1
        # mit +1 = 0 und 0 bedutet frei
        # also a maske wo nur alle über -1 nimmt
        # fancy indexing vu bechtolds unterricht :O
        # überal wo was gesehen wird +1
        mask = self.map[hyk, hxk] > -1
        self.map[hyk[mask], hxk[mask]] += 1
        # nommol a mask um -1 uf 1 zu setzen um 0 zu skippen
        mask = self.map[hyk, hxk] == -1
        self.map[hxk[mask], hxk[mask]] = 1

        # clipen auf bereich -1 .. 100 damit net über 100 gezaehlt wird
        self.map = np.clip(self.map, -1, 100)

        # jz muss ma noch alle felder uf 0 setzten die frei sind
        # also erstamol roboterposition nehmen als kästchen position
        rxk = int(rx/self.res)
        ryk = int(ry/self.res)
        self.rxk = rxk
        self.ryk = ryk

        # alle kästchen die uf na linie von roboter pose kästchen bis zu hindernis sind
        # uf null setzta
        # gerade isch kx+d = dy/dx*x+d
        # d = 0 und mir verschieben alles am schluss um rxk und ryk
        dxk = hxk - rxk
        dyk = hyk - ryk
        # k aber k heißt schon kästchen
        steigung = dyk/dxk

        # i hob jz a liste mit allen linearen funktionen
        # jz muss ma lineare funktion ablofa und alle bis x pos von hinderniss
        # auf 0 setzten aber uf na neuen karte weil muss noch zur roboter pos verschoben werden
        # also isch ziel x: hindernisX-RoboterX kästchen position
        zx = hxk - rxk

        # also kp wie ma des jz ohne a loop macht T_T
        # x_X
        # naja nicht verzagen tobi fragen?
        # also würd eig claude froga aber tobi schlagt mi denn... :(
        # jz essen gehen und problem von zukunfts ich

        # wie viel schritte jede linie brucht
        # ma kann sich des vorstella wen linie senkrecht 10 kästchen
        # muss ma mit 10 schritten die lineare funktion abfragen
        # aber wenn wagrecht 20 und ma macht nur 10 fehlen einem jedes 2te
        # drum jenachdem welches höher isch
        # hier a zeichnung: "doc/map/map_builder/images/anzahl_kaestchen.png"
        anzahlk = np.maximum(np.abs(dxk), np.abs(dyk))

        # und jo mi problem isch bliba kar koan plan wie i des ohne loop mach
        # aka i mach einf a loop rip an jeden schlechten laptop (vladi's laptop)
        # "doc/map/map_builder/images/YXindex_von_anzahl.png"
        kintervall = (hxk-rxk)/anzahlk
        i = 0
        for anzahl in anzahlk:
            xi = np.arange(anzahl)
            yi = np.zeros(xi.shape, dtype=np.int8)
            for knummer in range(anzahl):
                try:
                    yi[knummer] = steigung[i]*(kintervall[i]*knummer)
                except:
                    pass
            i += 1

            # jz vom ursprung zurück zum roboter schieben
            xi += rxk + self.ursprung_x
            yi += ryk + self.ursprung_y

            # jz die kästchen auf 0 setzen
            # und beten das das hindernis nicht auch auf 0 gesetzt wird
            self.map[yi, xi] = 0

        # lastenheft verlangt das roboter kästchen belegt ist
        self.map[ryk+self.ursprung_y, rxk+self.ursprung_x] = 100

        # WENN der thread irgenwas staut optimieren ALLES
        # ABER fassen diesen CODE NICHT AN
        # NIEMALS ANFASSEN
        # ICH HAB KB DIESEN CODE ZU FIXEN
        # ALSO LÄSST IHN IN RUHE

    # Lastenheft verlangt karte als Bild speichern mit knopfdruck
    def save_png_map(self):
        # s/w karte isch hässlich
        # drum farben
        map_drawing = np.zeros(
            (self.map.shape[0], self.map.shape[1], 3), dtype=np.uint8)
        UNERKUNDET = np.array([100, 100, 255], dtype=np.uint8)  # hellblau
        NICHTS = np.array([255, 255, 255], dtype=np.uint8)  # weiß
        ROBOTER = np.array([255, 0, 0], dtype=np.uint8)  # rot
        WAND = np.array([100, 100, 100], dtype=np.uint8)  # grau
        # wände von 1-100 auf schwartz - grau (0 - 100) mappen

        # boolean masking um einzufärben
        mask = self.map == -1
        map_drawing[mask] = UNERKUNDET
        mask = self.map == 0
        map_drawing[mask] = NICHTS
        mask = self.map > 0
        map_drawing[mask] = WAND
        # eine map um wand skalierung anzupassen
        # float 32 erlaubt das skalieren anderst geht nd weil keine kommazahlen

        # wand_map = self.map.copy().astype(np.float64)
        # von 1-100 auf 0- 100 scalieren
        # wand_map = (wand_map - 1) / 99 * 100
        # wand_map.astype(np.uint8)
        # map_drawing[mask] = np.array(
        #    [wand_map[mask], wand_map[mask], wand_map[mask]], dtype=np.uint8)

        rxk_map = self.rxk+self.ursprung_x
        ryk_map = self.ryk+self.ursprung_y

        # ein pixel findet ma schlecht
        # also kreis
        # das wär 1 pixel fals ma brucht für später
        # map_drawing[rxk_map, ryk_map] = ROBOTER
        print(f"Robot x:{rxk_map} y: {ryk_map}")
        img = Image.fromarray(map_drawing)
        draw = ImageDraw.Draw(img)

        # kreis
        # so groß wie in rl
        # 10cm radius (20 cm durchmesser)
        # in map skalierung mit * resolution
        r = round(0.1/self.res)
        print(r)
        draw.ellipse(
            (rxk_map-r, ryk_map-r, rxk_map+r, ryk_map+r),
            fill=tuple(ROBOTER)
        )
        img.save(f"{self.map_path}_{datetime.datetime.now()}.png")

    def timer_callback(self):
        # keyboard input zum map speichern
        # kp wie des geht hob vu tobis code geklaut
        self.get_keyboard_inputs()

        msg = OccupancyGrid()
        self.publisher_.publish(msg)

    def get_keyboard_inputs(self):
        # Zeichen sofort lesen, ohne Enter und ohne Echo
        tty.setcbreak(self.fd)
        if select.select([self.fd], [], [], 0.1)[0]:  # wartet max. 0,1 s
            data = os.read(self.fd, 32).decode(errors='ignore')
            print(data)

            if data == "b":
                self.save_png_map()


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
