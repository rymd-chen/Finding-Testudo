# AUV Stabilization System

## Overview

This project is part of the University of Maryland's ENEE Senior Design autonomous underwater vehicle (AUV), *Finding Testudo*.

The stabilization system is designed to maintain the AUV's position and orientation using ultrasonic sensors, an inertial measurement unit (IMU), and PID control. The Raspberry Pi processes sensor measurements and calculates motor corrections, while an ESP32 controls the thrusters.

The AUV will also receive commands from a surface operator through an acoustic communication system. These commands will allow the operator to select operating states and specify stabilization targets, such as maintaining a height of 15 cm above the pool bottom.

**Current status:** Initial Python implementation complete. Hardware integration, PID tuning, and underwater testing are pending.

## Hardware

| Component | Purpose |
|---|---|
| Raspberry Pi 4B | Sensor processing and stabilization control |
| ESP32 | Thruster motor control |
| 3 × DFRobot SEN0599 ultrasonic sensors | Measure distances along X, Y, and Z |
| 10-DOF IMU | Measure orientation and angular velocity |
| 6 × underwater thrusters | Control AUV movement |
| 3 × DFRobot DRI0041 motor drivers | Drive the six thrusters |
| Acoustic communication system | Receive commands from the surface |

### Sensor Configuration

- **X sensor:** Forward-facing; measures distance to objects ahead.
- **Y sensor:** Side-facing; measures distance to nearby surfaces.
- **Z sensor:** Downward-facing; measures height above the pool bottom.
- **IMU:** Provides roll, pitch, and angular velocity measurements.

The ultrasonic sensors communicate with the Raspberry Pi through UART. The IMU communicates through I²C.

## Software Structure

```text
ultrasonic_sensors.py
imu_reader.py
pid_controller.py
motor_mixer.py
stabilization.py
```

### File Descriptions

**`ultrasonic_sensors.py`**

Reads the three ultrasonic sensors using serial communication. Sends measurement requests, validates responses, and returns distances in centimeters.

**`imu_reader.py`**

Communicates with the IMU using I²C. Initializes and calibrates the sensors, then calculates roll, pitch, and angular velocity.

**`pid_controller.py`**

Contains a reusable PID controller that calculates corrections based on the difference between a desired setpoint and a measured value.

**`motor_mixer.py`**

Converts stabilization corrections into four motor-channel commands. The mixing coefficients are preliminary and require hardware verification.

**`stabilization.py`**

Combines the ultrasonic sensors, IMU, PID controllers, and motor mixer. Includes sensor validation, fault detection, and stabilization enable/disable functionality.

## Motor Configuration

The AUV uses six thrusters controlled through four motor channels.

| Motor | Position | Propeller | Control channel |
|---|---|---|---|
| 1 | Front right | CCW | 1 |
| 2 | Back right | CCW | 1 |
| 3 | Front left | CW | 2 |
| 4 | Back left | CW | 2 |
| 5 | Middle right | CCW | 3 |
| 6 | Middle left | CW | 4 |

Motors 1–4 are mounted at approximately 45° upward and outward, providing vertical and lateral thrust.

Motors 5 and 6 point straight backward and provide forward/backward propulsion and yaw control.

The Raspberry Pi formats motor commands as:

```text
M,m1,m2,m3,m4
```

Each value represents one motor channel. The final command is sent to the ESP32 through UART.

## Stabilization Control

The stabilization system uses PID controllers to calculate corrections for:

- X distance
- Y distance
- Z height above the bottom
- Roll
- Pitch
- Yaw rate

The motor mixer currently includes preliminary contributions for X, Y, Z, and yaw. Independent roll and pitch corrections are not implemented in the current mixer because of motor grouping and control limitations.

PID gains are initialized to zero and must be tuned experimentally before activating the thrusters.

### Acoustic Stabilization Commands

The surface operator will send commands through an underwater acoustic communication system.

The planned communication path is:

```text
Surface Computer
       |
   Surface ESP32
       |
Acoustic Transmitter
       |
    Water
       |
Acoustic Receiver
       |
  Raspberry Pi
       |
Stabilization Controller
       |
   Motor Mixer
       |
  Onboard ESP32
       |
    Thrusters
```

For example, a surface operator may request that the AUV stabilize 15 cm above the pool bottom.

A proposed command format is:

```text
DEPTH,15
```

The Raspberry Pi will interpret the command, update the Z-axis PID setpoint, and use the downward ultrasonic sensor to maintain the requested bottom clearance.

**Note:** The acoustic command parser and dynamic setpoint interface have not yet been integrated. The final command format must be coordinated with the acoustic communication team.

## Software Requirements

The Raspberry Pi requires Python 3 and the following libraries:

```bash
python3 -m pip install pyserial smbus2
```

I²C must also be enabled on the Raspberry Pi.

The provisional serial device assignments are:

| Device | Interface |
|---|---|
| X ultrasonic sensor | `/dev/ttyAMA3` |
| Y ultrasonic sensor | `/dev/ttyAMA4` |
| Z ultrasonic sensor | `/dev/ttyAMA5` |
| ESP32 | `/dev/serial0` |
| IMU | I²C bus 1 |

These assignments must be confirmed after wiring and configuring the Raspberry Pi.

## Running the Code

To test the motor mixer without hardware:

```bash
python3 motor_mixer.py
```

To test the combined sensor readings and stabilization calculations on the Raspberry Pi:

```bash
python3 stabilization.py
```

The current stabilization program is disabled by default and does not transmit motor commands. It prints sensor measurements, PID corrections, motor outputs, and fault information.

Do not run multiple programs that attempt to control the same motor interface simultaneously.

## Safety and Fault Handling

The stabilization controller checks for invalid ultrasonic measurements and IMU readings.

When a sensor fault is detected, the current implementation:

1. Disables stabilization calculations.
2. Resets the PID controllers.
3. Reports the fault.
4. Produces zero motor commands in the software output.

Faults remain latched until an explicit recovery mechanism is implemented.

**Important:** Zero motor output is not a complete underwater safety procedure because the AUV is negatively buoyant. Hardware testing, communication watchdogs, and a recovery procedure are required before autonomous operation.

## Remaining Development

- [ ] Verify ultrasonic sensor wiring and UART communication.
- [ ] Verify IMU calibration and orientation measurements.
- [ ] Confirm thruster directions and motor mixing coefficients.
- [ ] Tune PID gains for stable underwater operation.
- [ ] Implement dynamic stabilization setpoints from acoustic commands.
- [ ] Integrate the stabilization controller with the existing ESP32 communication system.
- [ ] Implement a safe fault recovery procedure.
- [ ] Test stabilization in controlled underwater conditions.
- [ ] Integrate stabilization with the overall AUV state machine.

## Project Status

The current implementation provides the software framework for sensor acquisition, PID calculations, motor mixing, and fault detection.

The system is **not yet ready for autonomous underwater operation**. Motor commands and stabilization behavior must be validated through hardware testing before deployment.
