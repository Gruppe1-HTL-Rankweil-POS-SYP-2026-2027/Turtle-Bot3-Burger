import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import os, select, sys, termios, tty
import signal

class KeyboardTeleop(Node):
	def __init__(self):
		super().__init__('keyboard_teleop')
		self.publisher_ = self.create_publisher(Twist, '/cmd_vel_key', 10)
		self.timer = self.create_timer(0.1, self.timer_callback)
		self.fd = sys.stdin.fileno()

		self.declare_parameter('start_target_linear', 0.0)  # Default Value
		self.declare_parameter('start_target_angular', 0.0)  # Default Value

		self.sollgeschwindigkeit = self.get_parameter('start_target_linear').value
		self.sollwinkelgeschwindigkeit = self.get_parameter('start_target_angular').value
		self.fahrgeschwindigkeit = 0.0
		self.winkelgeschwindigkeit = 0.0
		self.sollgeschwindigkeit_steps = 0.22/10
		self.sollwinkelgeschwindigkeit_steps = 2.84/10

		msg = """
		Control Your TurtleBot3!
		---------------------------
		Moving around (Arrow keys):
		         UP
		   LEFT      RIGHT
		        DOWN

		w/s : increase/decrease target linear velocity
		a/d : increase/decrease target angular velocity

		space key : force stop (angular and linear)

		e: force stop (angular)

		CTRL-C/q to quit
		"""
		print(msg)

	def print_speeds(self):
		print('\rcurrently:   linear velocity {0:7.3f}   linear target velocity {1:7.3f}   angular velocity {2:7.3f}   angular target velocity {3:7.3f}'.format(
			self.fahrgeschwindigkeit,
			self.sollgeschwindigkeit,
			self.winkelgeschwindigkeit,
			self.sollwinkelgeschwindigkeit), end='', flush=True)

	def timer_callback(self):
		self.get_keyboard_inputs()
		msg = Twist()
		msg.linear.x = self.fahrgeschwindigkeit
		msg.angular.z = self.winkelgeschwindigkeit
		self.publisher_.publish(msg)

	def get_keyboard_inputs(self):
		data = ''
		if select.select([self.fd], [], [], 0.0)[0]:
			data = os.read(self.fd, 32).decode(errors='ignore')
		# vor zurueck
		if data == '\x1b[A':
			# Pfeiltaste Hoch
			if self.fahrgeschwindigkeit < 0 and self.winkelgeschwindigkeit != 0:
				self.winkelgeschwindigkeit = -self.winkelgeschwindigkeit
			self.fahrgeschwindigkeit = self.sollgeschwindigkeit

		elif data == '\x1b[B':
			# Pfeiltaste Runter
			if self.fahrgeschwindigkeit >= 0 and self.winkelgeschwindigkeit != 0:
				self.winkelgeschwindigkeit = -self.winkelgeschwindigkeit
			self.fahrgeschwindigkeit = -self.sollgeschwindigkeit

		if data == '\x1b[C':
			# Pfeiltaste Rechts
			if self.fahrgeschwindigkeit < 0:
				self.winkelgeschwindigkeit = self.sollwinkelgeschwindigkeit
			else:
				self.winkelgeschwindigkeit = -self.sollwinkelgeschwindigkeit
		elif data == '\x1b[D':
			# Pfeiltaste Links
			if self.fahrgeschwindigkeit < 0:
				self.winkelgeschwindigkeit = -self.sollwinkelgeschwindigkeit
			else:
				self.winkelgeschwindigkeit = self.sollwinkelgeschwindigkeit

		if data == 'w':
			if self.sollgeschwindigkeit <= 0.22 - self.sollgeschwindigkeit_steps: # Different start speed doesn't lead to negative sollgeschwindigkeit
				self.sollgeschwindigkeit = round(self.sollgeschwindigkeit + self.sollgeschwindigkeit_steps, 3)
			else:
				self.sollgeschwindigkeit = 0.22

			if self.fahrgeschwindigkeit > 0:
				self.fahrgeschwindigkeit = self.sollgeschwindigkeit
			elif self.fahrgeschwindigkeit  < 0:
				self.fahrgeschwindigkeit = -self.sollgeschwindigkeit
		elif data == 's':
			if self.sollgeschwindigkeit >= self.sollgeschwindigkeit_steps:
				self.sollgeschwindigkeit = round(self.sollgeschwindigkeit - self.sollgeschwindigkeit_steps, 3)
			else:
				self.sollgeschwindigkeit = 0.0
			if self.fahrgeschwindigkeit > 0:
				self.fahrgeschwindigkeit = self.sollgeschwindigkeit
			elif self.fahrgeschwindigkeit < 0:
				self.fahrgeschwindigkeit = -self.sollgeschwindigkeit

		if data == 'd':
			if self.sollwinkelgeschwindigkeit <= 2.84 - self.sollwinkelgeschwindigkeit_steps:
				self.sollwinkelgeschwindigkeit = round(self.sollwinkelgeschwindigkeit + self.sollwinkelgeschwindigkeit_steps, 3)
			else:
				self.sollwinkelgeschwindigkeit = 2.84

			if self.winkelgeschwindigkeit > 0:
				self.winkelgeschwindigkeit = self.sollwinkelgeschwindigkeit
			elif self.winkelgeschwindigkeit < 0:
				self.winkelgeschwindigkeit = -self.sollwinkelgeschwindigkeit
		elif data == 'a':
			if self.sollwinkelgeschwindigkeit >= self.sollwinkelgeschwindigkeit_steps:
				self.sollwinkelgeschwindigkeit = round(self.sollwinkelgeschwindigkeit - self.sollwinkelgeschwindigkeit_steps, 3)
			else:
				self.sollwinkelgeschwindigkeit = 0.0

			if self.winkelgeschwindigkeit > 0:
				self.winkelgeschwindigkeit = self.sollwinkelgeschwindigkeit
			elif self.winkelgeschwindigkeit < 0:
				self.winkelgeschwindigkeit = -self.sollwinkelgeschwindigkeit

		if data == 'q':
			raise KeyboardInterrupt("q pressed")
		if data == ' ':
			self.fahrgeschwindigkeit = 0.0
			self.winkelgeschwindigkeit = 0.0
		if data == 'e':
			self.winkelgeschwindigkeit = 0.0
		self.print_speeds()

	def stop_robot(self, sig, frame):
		msg = Twist()
		msg.linear.x = 0.0
		msg.angular.z = 0.0
		self.publisher_.publish(msg)
		raise KeyboardInterrupt

def main(args=None):
	rclpy.init(args=args)
	node = KeyboardTeleop()
	old = termios.tcgetattr(node.fd)
	signal.signal(signal.SIGINT, node.stop_robot)
	try:
		tty.setcbreak(node.fd) # Zeichen sofort lesen, ohne Enter und ohne Echo
		rclpy.spin(node)
	except:
		pass
	finally:
		termios.tcsetattr(node.fd, termios.TCSADRAIN, old)  # immer wiederherstellen!
		# Beim Beenden stoppen
		if rclpy.ok():
			msg = Twist()
			msg.linear.x = 0.0
			msg.angular.z = 0.0
			node.publisher_.publish(msg)
		node.destroy_node()
		rclpy.try_shutdown()


if __name__ == '__main__':
	main()
