
import time

import psutil
from services.system_battery import read_system_battery
from PySide6.QtCore import QObject, Property, Signal, QTimer


class HardwareMonitor(QObject):
    sensorsChanged = Signal()
    storageChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self._cpu_temperature = -1.0
        self._battery_percent = -1.0
        self._battery_available = False
        self._battery_plugged = False
        self._disk_percent = 0.0
        self._uptime = ""

        self.update_sensors()
        self.update_storage()

        self.sensor_timer = QTimer(self)
        self.sensor_timer.timeout.connect(self.update_sensors)
        self.sensor_timer.start(5000)

        self.storage_timer = QTimer(self)
        self.storage_timer.timeout.connect(self.update_storage)
        self.storage_timer.start(30000)

    def read_cpu_temperature(self):
        try:
            sensors = psutil.sensors_temperatures()
        except (OSError, AttributeError):
            return -1.0

        priorities = {
            "coretemp": ["Package id 0"],
            "k10temp": ["Tdie", "Tctl"],
            "zenpower": ["Tdie", "Tctl"],
            "cpu_thermal": [],
            "cpu-thermal": [],
        }

        for driver, labels in priorities.items():
            entries = [
                entry for entry in sensors.get(driver, [])
                if entry.current is not None
            ]

            if not entries:
                continue

            for label in labels:
                for entry in entries:
                    if entry.label == label:
                        return entry.current

            return max(entry.current for entry in entries)

        return -1.0

    def update_sensors(self):
        self._cpu_temperature = self.read_cpu_temperature()

        try:
            battery = read_system_battery()
        except (OSError, AttributeError):
            battery = None

        self._battery_available = battery is not None

        if battery is not None:
            self._battery_percent = battery.percent
            self._battery_plugged = bool(battery.power_plugged)
        else:
            self._battery_percent = -1.0
            self._battery_plugged = False

        seconds = int(time.clock_gettime(time.CLOCK_BOOTTIME))

        days, remainder = divmod(seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes = remainder // 60

        if days:
            self._uptime = f"{days}d {hours}h {minutes}min"
        elif hours:
            self._uptime = f"{hours}h {minutes}min"
        else:
            self._uptime = f"{minutes}min"

        self.sensorsChanged.emit()

    def update_storage(self):
        disk = psutil.disk_usage("/")
        self._disk_percent = disk.percent
        self.storageChanged.emit()

    @Property(float, notify=sensorsChanged)
    def cpuTemperature(self):
        return self._cpu_temperature

    @Property(bool, notify=sensorsChanged)
    def batteryAvailable(self):
        return self._battery_available

    @Property(float, notify=sensorsChanged)
    def batteryPercent(self):
        return self._battery_percent

    @Property(bool, notify=sensorsChanged)
    def batteryPlugged(self):
        return self._battery_plugged

    @Property(float, notify=storageChanged)
    def diskPercent(self):
        return self._disk_percent

    @Property(str, notify=sensorsChanged)
    def uptime(self):
        return self._uptime
