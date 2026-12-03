"""Run the existing stabilization loop and acoustic listener together."""
import argparse
import queue
import threading
import time

from acoustic_receiver import listen

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--motors", action="store_true",
                        help="Enable physical motor output after bench verification")
    parser.add_argument("--port", default="/dev/serial0")
    args = parser.parse_args()
    shutdown = threading.Event()
    commands = queue.Queue()
    samples = queue.Queue(maxsize=1)
    faults = queue.Queue()
    port = None

    def sensor_worker():
        controller = None
        try:
            from stabilization import StabilizationController
            controller = StabilizationController()
            while not shutdown.is_set():
                data = controller.update()
                try:
                    samples.get_nowait()
                except queue.Empty:
                    pass
                samples.put_nowait((time.monotonic(), data))
                shutdown.wait(0.1)
        except Exception as exc:
            faults.put(f"Stabilization: {exc}")
        finally:
            if controller is not None:
                controller.close()

    def acoustic_worker():
        try:
            listen(commands.put, shutdown)
        except Exception as exc:
            faults.put(f"Acoustic receiver: {exc}")

    def send(command):
        if port is not None:
            port.write((command + "\n").encode("ascii"))
            reply = port.readline().decode("ascii", errors="replace").strip()
            if reply != "ACK:" + command:
                raise RuntimeError(f"Unexpected motor reply: {reply!r}")

    workers = [
        threading.Thread(target=sensor_worker, daemon=True),
        threading.Thread(target=acoustic_worker, daemon=True),
    ]
    try:
        if args.motors:
            import serial
            port = serial.Serial(args.port, 115200, timeout=0.1, write_timeout=0.1)
            port.reset_input_buffer()
            send("STOP")
        print("Motor output:", "ENABLED" if args.motors else "SIMULATED")
        for worker in workers:
            worker.start()
        latest = None
        manual = None
        until = 0.0
        stopped = False
        faulted = False
        last_status = None
        last_send = 0.0
        while True:
            try:
                while True:
                    print("FAULT:", faults.get_nowait(), flush=True)
                    faulted = True
            except queue.Empty:
                pass
            try:
                latest = samples.get_nowait()
                print("Sensors:", latest[1]["distances"], "IMU:", latest[1]["imu"], flush=True)
            except queue.Empty:
                pass
            now = time.monotonic()
            try:
                while True:
                    name = commands.get_nowait()
                    if name == "STOP":
                        stopped = True
                        manual = None
                    elif name == "RESUME":
                        stopped = False
                        manual = None
                    elif not stopped and not faulted:
                        manual = name
                        until = now + 1.0
                    else:
                        print("Movement ignored while stopped/faulted", flush=True)
            except queue.Empty:
                pass
            if faulted or stopped:
                mode, command = "STOPPED", "STOP"
            elif manual is not None and now < until:
                mode, command = "ACOUSTIC OVERRIDE", manual
            elif latest is None or now - latest[0] > 1.5:
                mode, command = "WAITING FOR SENSORS", "STOP"
            else:
                manual = None
                mode, command = "AUTONOMOUS STABILIZATION", latest[1]["command"]
            status = (mode, command)
            if status != last_status or now - last_send >= 0.25:
                if status != last_status:
                    print(f"{mode}: {command}", flush=True)
                send(command)
                last_status = status
                last_send = now
            shutdown.wait(0.05)
    except KeyboardInterrupt:
        print("\nStopping AUV.")
    finally:
        shutdown.set()
        if port is not None:
            try:
                port.write(b"STOP\n")
            finally:
                port.close()
        for worker in workers:
            if worker.is_alive():
                worker.join(timeout=2)


if __name__ == "__main__":
    main()
