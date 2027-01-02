# Turtle-Bot3-Burger

[Deutsch](README.md) | English

Ros2 Jazzy Roboter Repo

# get started on ubuntu24.04
```bash
cd ~ && git clone https://github.com/Gruppe1-HTL-Rankweil-POS-SYP-2026-2027/Turtle-Bot3-Burger.git && cd Turtle-Bot3-Burger/setup && ./setup_ubuntu.sh
```

# get started on TurtleBot
```bash

cd ~ && git clone https://github.com/Gruppe1-HTL-Rankweil-POS-SYP-2026-2027/Turtle-Bot3-Burger.git && cd Turtle-Bot3-Burger/setup && sudo chmod +x setup_turtle.sh && WIFI_SSID='' WIFI_PWD='' ./setup_turtle.sh
```
Important: execute as nomal user not root!

## Turtle-Bot3-Burger Movement

Install required package (Do once):

```
sudo apt install xterm
```

Setup (Do once before every session):

```
cd ~/Turtle-Bot3-Burger
colcon build
source install/setup.bash
```

Starting (keyboard_teleop.py and motor_controller.py, both with parameters from file):

```
ros2 launch robot_movement robot_movement_launch.py mode:=sim
```

mode:
- sim
  - Uses the config file for the simulation
- real
  - Uses the config file for the real robot

### Config Files

There are two config files, one for the real robot (config_real.yaml) and one for the simulation (config_sim.yaml)

Both are in `Turtle-Bot3-Burger/src/robot_movement/config`

They both have the same parameters

#### Parameters

- motor_controller:
  - ros__parameters:
    - max_linear: 0.22
      - Maximal linear velocity, keep in range of [0;0.22]
    - max_angular: 2.84
      - Maximal angular velocity, keep in range of [0;2.84]
    - timeout: 0.5
      - Timeout for Watchdog, after this time with no received messages movement is stopped
    - min_space: 0.25
      - Value for lidar stop, when something is as close as this value in an angle of ±30° in front of the robot forwards movement is stopped
    - use_sim_time: false
      - Don't change, should be true for the simulation file and false for the real file
- keyboard_teleop:
  - ros__parameters:
    - start_target_linear: 0.1
      - The linear target velocity at the start
    - start_target_angular: 0.1
      - The angular target velocity at the start

### keyboard_teleop.py

Starting (only keyboard_teleop.py, with params from config_file, first do Setup at the beginning of [Turtle-Bot3-Burger Movement](#turtle-bot3-burger-movement)):

Change config_real.yaml to config_sim.yaml if is a simulation instead of the real robot

```
ros2 run robot_movement keyboard_teleop --ros-args --params-file src/robot_movement/config/config_real.yaml
```

keyboard_teleop takes the keyboard inputs and transfers them into velocity values for the robot.

There are 4 velocities:
- linear velocity
  - in range of [0;0.22]
- linear target velocity
  - in range of [0;0.22]
- angular velocity
  - in range of [0;2.84]
- angular target velocity
  - in range of [0;2.84]

The target velocities are like gears: they specify the speed the robot will drive when the arrow keys are pressed.

#### Registered keys for keyboard_teleop

- q: Quit
  - Quits the programm, before quitting velocities with only zeros are sent (safety brake).
- Space: Brake
  - Sets all non target velocities to zero
- E: Angular Brake
  - Sets only the angular non target velocity to zero
- W: linear target velocity up
  - Increases the linear target velocity by 0.022
- S: linear target velocity down
  - Decreases the linear target velocity by 0.022
- D: angular target velocity up
  - Increases the angular target velocity by 0.284
- A: angular target velocity down
  - Decreases the angular target velocity by 0.284
- Arrow Key UP: forwards with linear target velocity
  - Sets the linear velocity to the positive linear target velocity
- Arrow Key DOWN: backwards with linear target velocity
  - Sets the linear velocity to the negative linear target velocity
- Arrow Key LEFT: turn left with angular target velocity
  - Sets the angular velocity to the positive angular target velocity
- Arrow Key RIGHT: turn right with angular target velocity
  - Sets the angular velocity to the negative angular target velocity

### motor_controller.py

Starting (only motor_controller.py, with params from config_file, first do Setup at the beginning of [Turtle-Bot3-Burger Movement](#turtle-bot3-burger-movement)):

Change config_real.yaml to config_sim.yaml if is a simulation instead of the real robot

```
ros2 run robot_movement motor_controller --ros-args --params-file src/robot_movement/config/config_real.yaml
```

motor_controller.py takes the velocity values from keyboard_teleop.py and verifies them.

motor_controller.py also has a lidar stop, that stops the robot when there is something closer than a specified distance in an angle of ±30° in front of the robot.

### lidar_monitor

Shows the distance to the closest object in front of the robot and the distance driven.

```
ros2 run lidar lidar_monitor
```

### map_builder (work in progress)

Builds a map from lidar and odometry. The key `b` saves it as PNG into `assets/maps/`. The map is not published correctly yet.

```
mkdir -p assets/maps
ros2 run map map_builder
```