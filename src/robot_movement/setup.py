from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'robot_movement'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*launch.[pxy][yma]*')),
        (os.path.join('share', package_name, 'config'), glob('config/*.[yaml]*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ratte',
    maintainer_email='ratte@todo.todo',
    description='TODO: Package description',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'keyboard_teleop = robot_movement.keyboard_teleop:main',
            'keyboard_teleop_adjustable_angular = robot_movement.keyboard_teleop_adjustable_angular:main',
            'motor_controller = robot_movement.motor_controller:main'
        ],
    },
)
