# Turtle-Bot3-Burger

Deutsch | [English](README.en.md)

Ros2 Jazzy Roboter Repo

# Installation auf Ubuntu 24.04
```bash
cd ~ && git clone https://github.com/Gruppe1-HTL-Rankweil-POS-SYP-2026-2027/Turtle-Bot3-Burger.git && cd Turtle-Bot3-Burger/setup && ./setup_ubuntu.sh
```

# Installation auf dem TurtleBot
```bash
cd ~ && git clone https://github.com/Gruppe1-HTL-Rankweil-POS-SYP-2026-2027/Turtle-Bot3-Burger.git && cd Turtle-Bot3-Burger/setup && sudo chmod +x setup_turtle.sh && WIFI_SSID='' WIFI_PWD='' ./setup_turtle.sh
```
Wichtig: als normaler Benutzer ausführen, nicht als root!

## Turtle-Bot3-Burger Bewegung

Benötigtes Paket installieren (nur einmal):

```
sudo apt install xterm
```

Vorbereitung (vor jeder Sitzung):

```
cd ~/Turtle-Bot3-Burger
colcon build
source install/setup.bash
```

Starten (keyboard_teleop.py und motor_controller.py, beide mit Parametern aus der Datei):

```
ros2 launch robot_movement robot_movement_launch.py mode:=sim
```

mode:
- sim
  - verwendet die Config-Datei für die Simulation
- real
  - verwendet die Config-Datei für den echten Roboter

### Config-Dateien

Es gibt zwei Config-Dateien, eine für den echten Roboter (config_real.yaml) und eine für die Simulation (config_sim.yaml).

Beide liegen in `Turtle-Bot3-Burger/src/robot_movement/config` und haben dieselben Parameter.

#### Parameter

- motor_controller:
  - ros__parameters:
    - max_linear: 0.22
      - höchste Fahrgeschwindigkeit, im Bereich [0;0.22] halten
    - max_angular: 2.84
      - höchste Drehgeschwindigkeit, im Bereich [0;2.84] halten
    - timeout: 0.5
      - Watchdog: kommt so lange keine Nachricht, wird gestoppt
    - min_space: 0.25
      - Lidar-Stopp: ist etwas so nah in ±30° vor dem Roboter, geht es nicht mehr vorwärts
    - use_sim_time: false
      - nicht ändern, true in der Simulations-Datei und false in der Datei für den echten Roboter
- keyboard_teleop:
  - ros__parameters:
    - start_target_linear: 0.1
      - Ziel-Fahrgeschwindigkeit am Start
    - start_target_angular: 0.1
      - Ziel-Drehgeschwindigkeit am Start

### keyboard_teleop.py

Starten (nur keyboard_teleop.py mit Parametern aus der Datei, zuerst die Vorbereitung oben machen):

In der Simulation config_real.yaml durch config_sim.yaml ersetzen.

```
ros2 run robot_movement keyboard_teleop --ros-args --params-file src/robot_movement/config/config_real.yaml
```

keyboard_teleop liest die Tasten und macht daraus Geschwindigkeitswerte für den Roboter.

Es gibt 4 Geschwindigkeiten:
- Fahrgeschwindigkeit
  - im Bereich [0;0.22]
- Ziel-Fahrgeschwindigkeit
  - im Bereich [0;0.22]
- Drehgeschwindigkeit
  - im Bereich [0;2.84]
- Ziel-Drehgeschwindigkeit
  - im Bereich [0;2.84]

Die Ziel-Geschwindigkeiten sind wie Gänge: Sie legen fest, wie schnell der Roboter fährt, wenn man die Pfeiltasten drückt.

#### Tasten von keyboard_teleop

- q: Beenden
  - beendet das Programm, vorher werden Nullen gesendet (Sicherheitsbremse)
- Leertaste: Bremsen
  - setzt Fahr- und Drehgeschwindigkeit auf null
- E: Drehung bremsen
  - setzt nur die Drehgeschwindigkeit auf null
- W: Ziel-Fahrgeschwindigkeit höher
  - um 0.022
- S: Ziel-Fahrgeschwindigkeit niedriger
  - um 0.022
- D: Ziel-Drehgeschwindigkeit höher
  - um 0.284
- A: Ziel-Drehgeschwindigkeit niedriger
  - um 0.284
- Pfeil OBEN: vorwärts mit der Ziel-Fahrgeschwindigkeit
- Pfeil UNTEN: rückwärts mit der Ziel-Fahrgeschwindigkeit
- Pfeil LINKS: nach links drehen mit der Ziel-Drehgeschwindigkeit
- Pfeil RECHTS: nach rechts drehen mit der Ziel-Drehgeschwindigkeit

### motor_controller.py

Starten (nur motor_controller.py mit Parametern aus der Datei, zuerst die Vorbereitung oben machen):

In der Simulation config_real.yaml durch config_sim.yaml ersetzen.

```
ros2 run robot_movement motor_controller --ros-args --params-file src/robot_movement/config/config_real.yaml
```

motor_controller.py bekommt die Geschwindigkeiten von keyboard_teleop.py und prüft sie.

Er hat auch einen Lidar-Stopp: Er hält den Roboter an, wenn etwas näher als der eingestellte Abstand in ±30° vor dem Roboter ist.

### lidar_monitor

Zeigt den Abstand zum nächsten Hindernis vor dem Roboter und die gefahrene Strecke.

```
ros2 run lidar lidar_monitor
```

### map_builder (in Arbeit)

Baut eine Karte aus Lidar und Odometrie. Die Taste `b` speichert sie als PNG in `assets/maps/`. Die Karte wird noch nicht richtig veröffentlicht.

```
mkdir -p assets/maps
ros2 run map map_builder
```