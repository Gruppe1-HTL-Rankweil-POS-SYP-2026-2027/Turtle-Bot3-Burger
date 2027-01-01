# Turtle-Bot3-Burger Developer Documentation

This documentation is intended for developers and documents how the system works

## Packages

### Package: robot_movement

#### Node: keyboard_teleop

The Node keyboard_teleop puts the terminal it is executed in into cbreak mode, so no enter is needed fur inputting the keys.

The Node keyboard_teleop captures keyboard inputs and transfers them into linear (x) and angular (z) velocities.

All the velocities are Displayed in the terminal in a single line (print('\r...')).

Only two velocities are needed, as the robot can only drive on the x-axis and only rotate on the z axis.

The velocities are then published with 10 Hz on the topic `/cmd_vel_key` as `Twist`-messages.

`Twist`-messages example:

```
linear:
  x: 0.22
  y: 0.0
  z: 0.0
angular:
  x: 0.0
  y: 0.0
  z: 2.84
  ---
```

When shutting down the Node, the last thing that happens is a `Twist`-messages with velocities of only zero being sent, so that it is ensured that the robot stops.

#### Node: motor_controller

The Node motor_controller subscribes the topics `/cmd_vel_key` and `/scan`.

The values, including the time of the messages arrival from `/cmd_vel_key` are first checked against specified maximum values (parameters), then saved.

The values from `/scan` are checked for any object closer than a minimum distance, the result of that is saved in a bool `to_close_to_wall`

Lastly a `TwistStamped`-message is created, with values depending on 3 things:

- Watchdog: The time between the last message on `/cmd_vel_key` and now is greater than a specified timeout.
  - The two velocities (angular z and linear x) are set to zero
- Lidar Stop: `to_close_to_wall` is true and linear x is positive (driving forwards)
  - The angular z velocity stays the same, linear x is set to zero
- Else
  - The two velocities stay the same

The `TwistStamped`-message is then publish on the topic `/cmd_vel` with 10 Hz. The robot automatically listens to the topic.

#### Parameters

There are two parameter files, one for the simulation (config_sim.yaml) and one for the real robot (config_real.yaml), both look like this:

```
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
```

#### Launch File robot_movement_launch.py

Required Package: xterm

The launch file has one parameter: mode, that can be one of two values (real (default), sim).

Depending on which mode is chosen the related config file is used for the parameters.

The launch file starts both the keyboard_teleop and motor_controller nodes, the keyboard_teleop is run in its own xterm window.