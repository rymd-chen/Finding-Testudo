
import time

# ==========================================
# TESTUDO AUV - PID CONTROLLER
# Raspberry Pi 4B
# ==========================================

class PIDController:

    def __init__(self, kp, ki, kd, setpoint=0.0,
                 output_limit=100.0, integral_limit=100.0):

        self.kp = kp
        self.ki = ki
        self.kd = kd

        self.setpoint = setpoint
        self.output_limit = output_limit
        self.integral_limit = integral_limit

        self.integral = 0.0
        self.previous_error = None
        self.previous_time = None

    # ==========================================
    # CALCULATE PID OUTPUT
    # ==========================================

    def update(self, measurement):

        current_time = time.monotonic()

        error = self.setpoint - measurement

        # Proportional term
        p = self.kp * error

        # Calculate elapsed time
        if self.previous_time is None:
            dt = 0.0
        else:
            dt = current_time - self.previous_time

        # Integral and derivative terms
        if dt > 0:
            self.integral += error * dt

            self.integral = max(
                -self.integral_limit,
                min(self.integral_limit, self.integral)
            )

            if self.previous_error is not None:
                derivative = (error - self.previous_error) / dt
            else:
                derivative = 0.0
        else:
            derivative = 0.0

        i = self.ki * self.integral
        d = self.kd * derivative

        output = p + i + d

        # Limit the output
        output = max(
            -self.output_limit,
            min(self.output_limit, output)
        )

        self.previous_error = error
        self.previous_time = current_time

        return output

    # ==========================================
    # RESET PID CONTROLLER
    # ==========================================

    def reset(self):

        self.integral = 0.0
        self.previous_error = None
        self.previous_time = None
