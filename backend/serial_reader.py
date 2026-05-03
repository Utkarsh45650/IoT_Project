import re
import threading
import time
from datetime import datetime

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    serial = None
    list_ports = None


class SerialVitalsReader:
    def __init__(self, port="COM10", baudrate=115200):
        self.port = port
        self.requested_port = port
        self.baudrate = baudrate
        self._serial = None
        self._thread = None
        self._running = False
        self._lock = threading.Lock()

        self._line_pattern = re.compile(
            r"Heart Rate:\s*(?P<hr>\d+|Calculating|Invalid)\s*(?:bpm)?\s*\|\s*SpO2:\s*(?P<spo2>\d+|Calculating|Invalid)\s*(?:%|percent)?(?:\s*\|\s*Temp:\s*(?P<temp>\d+(?:\.\d+)?|Calculating|Invalid)\s*(?:C|°C)?)?"
        )

        self._data = {
            "heart_rate": None,
            "spo2": None,
            "temperature_c": None,
            "finger_detected": False,
            "status": "waiting_for_finger",
            "last_line": "",
            "updated_at": None,
            "serial_connected": False,
            "port": self.port,
            "error": None,
        }

    def start(self):
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1)
        if self._serial is not None:
            try:
                self._serial.close()
            except Exception:
                pass

    def get_data(self):
        with self._lock:
            return dict(self._data)

    def set_manual_status(self, status):
        with self._lock:
            self._data["status"] = status
            self._data["updated_at"] = datetime.now().isoformat(timespec="seconds")
            if status in ("calculating", "waiting_for_finger", "off"):
                self._data["heart_rate"] = None
                self._data["spo2"] = None
                self._data["temperature_c"] = None
            if status == "off":
                self._data["finger_detected"] = False

    def write_line(self, message):
        if serial is None:
            return False, "pyserial is not installed"

        try:
            if self._serial is None or not self._serial.is_open:
                self._connect_serial()

            self._serial.write((message + "\n").encode("utf-8"))
            self._serial.flush()
            return True, None
        except Exception as exc:
            self._set_error(str(exc))
            return False, str(exc)

    def _set_error(self, message):
        msg = str(message)
        lower_msg = msg.lower()
        if "permissionerror" in lower_msg or "access is denied" in lower_msg:
            msg = (
                msg
                + " | COM port is busy. Close PlatformIO Serial Monitor and any other app using COM10."
            )
        with self._lock:
            self._data["error"] = msg
            self._data["serial_connected"] = False

    def _read_loop(self):
        if serial is None:
            self._set_error("pyserial is not installed. Run: pip install pyserial")
            return

        while self._running:
            try:
                if self._serial is None or not self._serial.is_open:
                    self._connect_serial()

                raw_line = self._serial.readline()
                if not raw_line:
                    continue

                line = raw_line.decode("utf-8", errors="ignore").strip()
                if line:
                    self._process_line(line)
            except Exception as exc:
                self._set_error(str(exc))
                if self._serial is not None:
                    try:
                        self._serial.close()
                    except Exception:
                        pass
                self._serial = None
                time.sleep(1)

    def _connect_serial(self):
        errors = []
        for candidate in self._candidate_ports():
            try:
                self._serial = serial.Serial(candidate, self.baudrate, timeout=1)
                self.port = candidate
                with self._lock:
                    self._data["serial_connected"] = True
                    self._data["error"] = None
                    self._data["port"] = candidate
                return
            except Exception as exc:
                errors.append(f"{candidate}: {exc}")

        if errors:
            self._set_error("Could not open serial port. " + " | ".join(errors[:3]))
        else:
            self._set_error("No serial ports found. Connect ESP32 and retry.")
        raise RuntimeError("serial connection failed")

    def _candidate_ports(self):
        requested = (self.requested_port or "").strip()
        if requested and requested.lower() != "auto":
            return [requested]

        if list_ports is None:
            return [self.port]

        ports = []
        for item in list_ports.comports():
            device = item.device
            desc = (item.description or "").lower()
            manu = (item.manufacturer or "").lower()
            hwid = (item.hwid or "").lower()

            likely_usb_uart = (
                "usb" in desc
                or "uart" in desc
                or "cp210" in desc
                or "ch340" in desc
                or "ftdi" in desc
                or "silicon labs" in manu
                or "1a86" in hwid
                or "10c4" in hwid
            )

            if likely_usb_uart:
                ports.insert(0, device)
            else:
                ports.append(device)

        # Keep order, remove duplicates.
        seen = set()
        unique_ports = []
        for p in ports:
            if p not in seen:
                seen.add(p)
                unique_ports.append(p)

        return unique_ports

    def _process_line(self, line):
        now = datetime.now().isoformat(timespec="seconds")

        with self._lock:
            self._data["last_line"] = line
            self._data["updated_at"] = now

            if "MEASUREMENT: OFF" in line:
                self._data["finger_detected"] = False
                self._data["status"] = "off"
                self._data["heart_rate"] = None
                self._data["spo2"] = None
                self._data["temperature_c"] = None
                return

            if "MEASUREMENT: ON" in line:
                self._data["status"] = "waiting_for_finger"
                self._data["heart_rate"] = None
                self._data["spo2"] = None
                self._data["temperature_c"] = None
                return

            if "MEASUREMENT: RETAKE" in line:
                self._data["finger_detected"] = False
                self._data["status"] = "calculating"
                self._data["heart_rate"] = None
                self._data["spo2"] = None
                self._data["temperature_c"] = None
                return

            if "Place finger on sensor" in line:
                self._data["finger_detected"] = False
                self._data["status"] = "waiting_for_finger"
                self._data["heart_rate"] = None
                self._data["spo2"] = None
                self._data["temperature_c"] = None
                return

            match = self._line_pattern.search(line)
            if not match:
                return

            hr = match.group("hr")
            spo2 = match.group("spo2")
            temp = match.group("temp")

            if hr.isdigit() and spo2.isdigit():
                self._data["heart_rate"] = int(hr)
                self._data["spo2"] = int(spo2)
                self._data["temperature_c"] = float(temp) if temp and temp.replace(".", "", 1).isdigit() else None
                self._data["finger_detected"] = True
                self._data["status"] = "stable"
                return

            if hr == "Calculating" or spo2 == "Calculating":
                self._data["finger_detected"] = True
                self._data["status"] = "calculating"
                self._data["heart_rate"] = None
                self._data["spo2"] = None
                self._data["temperature_c"] = None
                return

            self._data["finger_detected"] = True
            self._data["status"] = "unstable"
            self._data["heart_rate"] = None
            self._data["spo2"] = None
            self._data["temperature_c"] = None
