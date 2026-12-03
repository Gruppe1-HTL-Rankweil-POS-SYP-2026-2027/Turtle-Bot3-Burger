import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import os, select, sys, termios, tty

class KeyboardTeleop(Node):
	def __init__(self):
		super().__init__('keyboard_teleop')
		self.publisher_ = self.create_publisher(Twist, '/cmd_vel_key', 10)
		self.timer = self.create_timer(0.1, self.timer_callback)
		self.fd = sys.stdin.fileno()

		self.sollgeschwindigkeit = 0.0
		self.fahrgeschwindigkeit = 0.0
		self.winkelgeschwindigkeit = 0.0
		self.sollgeschwindigkeit_steps = 0.22/10

	def timer_callback(self):
		self.get_keyboard_inputs()
		msg = Twist()
		msg.linear.x = self.fahrgeschwindigkeit
		msg.angular.z = self.winkelgeschwindigkeit
		self.publisher_.publish(msg)

	def get_keyboard_inputs(self):
			tty.setcbreak(self.fd) # Zeichen sofort lesen, ohne Enter und ohne Echo
			if select.select([self.fd], [], [], 0.1)[0]: # wartet max. 0,1 s
					data = os.read(self.fd, 32).decode(errors='ignore')
					print(data)
			# vor zurueck
			if data == '\x1b[A':
				# Pfeiltaste Hoch
				self.fahrgeschwindigkeit = self.sollgeschwindigkeit

				if self.winkelgeschwindigkeit != 0:
					self.winkelgeschwindigkeit = abs(self.winkelgeschwindigkeit)
			elif data == '\x1b[B':
				# Pfeiltaste Runter
				self.fahrgeschwindigkeit = -self.sollgeschwindigkeit
				if self.winkelgeschwindigkeit != 0:
					self.winkelgeschwindigkeit = -self.winkelgeschwindigkeit

			if data == '\x1b[C':
				# Pfeiltaste Rechts
				if self.fahrgeschwindigkeit < 0:
					self.winkelgeschwindigkeit = 1.0
				else:
					self.winkelgeschwindigkeit = -1.0
			elif data == '\x1b[D':
				# Pfeiltaste Links
				if self.fahrgeschwindigkeit < 0:
					self.winkelgeschwindigkeit = -1.0
				else:
					self.winkelgeschwindigkeit = 1.0

			if data == 'w':
				if self.sollgeschwindigkeit < 0.22:
					self.sollgeschwindigkeit += self.sollgeschwindigkeit_steps
					if self.fahrgeschwindigkeit > 0:
						self.fahrgeschwindigkeit = self.sollgeschwindigkeit
					elif self.fahrgeschwindigkeit  < 0:
						self.fahrgeschwindigkeit = -self.sollgeschwindigkeit
			elif data == 's':
				if self.sollgeschwindigkeit > 0:
					self.sollgeschwindigkeit -= self.sollgeschwindigkeit_steps
					if self.fahrgeschwindigkeit > 0:
						self.fahrgeschwindigkeit = self.sollgeschwindigkeit
					elif self.fahrgeschwindigkeit < 0:
						self.fahrgeschwindigkeit = -self.sollgeschwindigkeit
			if data == 'q':
				raise KeyboardInterrupt("q pressed")
			if data == ' ':
				self.fahrgeschwindigkeit = 0.0
				self.winkelgeschwindigkeit = 0.0

def main(args=None):
	rclpy.init(args=args)
	node = KeyboardTeleop()
	old = termios.tcgetattr(node.fd)
	try:
		rclpy.spin(node)
	finally:
		node.destroy_node()
		rclpy.shutdown()
		termios.tcsetattr(node.fd, termios.TCSADRAIN, old) # immer wiederherstellen!

if __name__ == '__main__':
	main()
