# MR-25 Mobile Robot — Multi-Threaded UDP/JSON Controller & Autonomous Navigation

Python **UDP/JSON** client-server control architecture providing low-latency manual teleoperation and autonomous corridor navigation for the **MACE Robotics MR-25** robot (Raspberry Pi 3 + Raspberry Pi Pico).

## Overview

The system decouples non-blocking network command reception from a ~100 Hz onboard sensor/actuator control loop, allowing instantaneous manual override over autonomous obstacle avoidance and wall-following behaviors. *(The technical architecture report [`docs/architecture.md`](docs/architecture.md) is kept in its original French version.)*

## Key Features

- **Low-Latency UDP/JSON Protocol (`AF_INET` / `SOCK_DGRAM`)**: structured JSON commands (`AUTO_ON`, `AUTO_OFF`, `AVANCE`, `RECULE`, `GAUCHE`, `DROITE`, `STOP`, `EXIT`) with dynamic motor speed (`0–100%`) and environment-configurable endpoints (`ROBOT_IP`, `ROBOT_PORT`, `ROBOT_BIND_IP`).
- **Embedded Serial Hardware Layer**: interfaces with the Raspberry Pi Pico microcontroller via the target `MR25` library (`pyserial`) to drive dual DC motors (100 RPM with magnetic encoders), poll 5 **VL6180X** Time-of-Flight laser sensors, and trigger the onboard buzzer / `INA219` battery monitor.
- **Real-Time Concurrency (`threading`)**:
  - `Reception` (main thread): listens for UDP datagrams and enforces **strict manual preemption** (`mode_auto = False`) whenever a manual command arrives.
  - `CerveauAutonome` (background thread): executes a ~100 Hz (`time.sleep(0.01)`) sense-decide-actuate loop.
- **Proportional Wall-Following & Obstacle Avoidance**: asymmetric spatial weighting of lateral/diagonal ToF sensors, front-proximity gain scaling, critical 95 mm avoidance reflex, and post-test failure analysis documented in [`docs/architecture.md`](docs/architecture.md).
- **Operator GUI (`Tkinter`)**: speed slider, autonomous race toggle, `ZQSD`/arrow-key bindings, and `Space` emergency stop.

> **Hardware Dependencies:** Target vendor libraries (`MR25`, `INA219`) preinstalled on the robot Raspberry Pi image are not redistributed in this repository.

## Structure

```text
mr25-robot-udp-control/
├── src/
│   ├── client.py           # Tkinter GUI & UDP/JSON command sender
│   └── server.py           # Multi-threaded UDP server & autonomous controller
├── tests/
│   ├── test_buzzer.py      # Embedded buzzer frequency test
│   └── test_motors.py      # Left/right motor speed ramp test
├── docs/
│   └── architecture.md     # Architecture dossier (class diagram, Gantt, post-test review in French)
├── requirements.txt        # pyserial dependency
├── LICENSE
└── .gitignore
```

## Build & Run

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the Robot Server (on Raspberry Pi 3 with `MR25` in `PYTHONPATH`)

```bash
export ROBOT_BIND_IP=0.0.0.0
export ROBOT_PORT=8888
python3 src/server.py
```

### 3. Launch the Operator GUI (on Control Workstation)

```bash
export ROBOT_IP=192.168.4.1
export ROBOT_PORT=8888
python3 src/client.py
```

**Author:** Tao Battarel *(co-authored with an anonymized teammate)*

## License

This project is licensed under the [MIT](LICENSE) License.
