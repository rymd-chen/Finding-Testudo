
# ==========================================
# TESTUDO AUV - MOTOR MIXER
# Raspberry Pi 4B
# ==========================================

# ESP32 motor command format:
# M,m1,m2,m3,m4
#
# Channel 1 - Motors 1 + 2 (right pair)
# Channel 2 - Motors 3 + 4 (left pair)
# Channel 3 - Motor 5 (middle right)
# Channel 4 - Motor 6 (middle left)
#
# Motors 1-4: 45 degrees upward and outward
# Motors 5-6: Straight backward
#
# Positive commands:
# Outer motors produce upward/outward thrust
# Middle motors produce forward thrust

MAX_PWM = 65

# ==========================================
# MIXING MATRIX
# ==========================================

# X = forward/backward
# Y = sideways (positive = right)
# Z = vertical (positive = upward)
# yaw = turning (positive = clockwise/right)
#
# These are preliminary mixing coefficients.
# Motor directions must be verified before use.

MIXING_MATRIX = [
    # X    Y    Z   Roll Pitch Yaw
    [0.0, 1.0, 1.0, 0.0, 0.0, 0.0],  # Motors 1 + 2
    [0.0,-1.0, 1.0, 0.0, 0.0, 0.0],  # Motors 3 + 4
    [1.0, 0.0, 0.0, 0.0, 0.0,-1.0],  # Motor 5
    [1.0, 0.0, 0.0, 0.0, 0.0, 1.0]   # Motor 6
]

AXES = ["X", "Y", "Z", "roll", "pitch", "yaw"]


# ==========================================
# CONVERT PID CORRECTIONS TO MOTOR COMMANDS
# ==========================================

def mix_motors(corrections):

    motors = []

    for row in MIXING_MATRIX:

        output = 0.0

        for coefficient, axis in zip(row, AXES):
            output += coefficient * corrections[axis]

        output = max(-MAX_PWM, min(MAX_PWM, output))

        motors.append(int(round(output)))

    return motors


# ==========================================
# FORMAT ESP32 MOTOR COMMAND
# ==========================================

def format_motor_command(motors):

    if len(motors) != 4:
        raise ValueError("Expected four motor channel values")

    command = "M,{},{},{},{}".format(
        motors[0],
        motors[1],
        motors[2],
        motors[3]
    )

    return command


# ==========================================
# MAIN PROGRAM - MOTOR MIXER TEST
# ==========================================

def main():

    corrections = {
        "X": 20.0,
        "Y": 10.0,
        "Z": 15.0,
        "roll": 0.0,
        "pitch": 0.0,
        "yaw": 5.0
    }

    motors = mix_motors(corrections)
    command = format_motor_command(motors)

    print("PID corrections:", corrections)
    print("Motor commands:", motors)
    print("ESP32 command:", command)


if __name__ == "__main__":
    main()
