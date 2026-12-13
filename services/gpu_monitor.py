
import json
import math
import re
import shutil
import time
from pathlib import Path

from PySide6.QtCore import QObject, Property, Signal, QTimer, QProcess


def read_number(path):
    try:
        value = float(path.read_text().strip())
        return value if math.isfinite(value) else -1.0
    except (OSError, ValueError):
        return -1.0


class GPUMonitor(QObject):
    metricsChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self._name = "GPU unavailable"
        self._driver = ""
        self._usage = -1.0
        self._frequency = -1.0
        self._temperature = -1.0
        self._vram_used = -1.0
        self._vram_total = -1.0

        self._card = None
        self._device = None

        self._buffer = ""
        self._decoder = json.JSONDecoder()
        self._last_sample = 0.0

        self._process = QProcess(self)
        self._process.readyReadStandardOutput.connect(
            self.read_intel_data
        )
        self._process.readyReadStandardError.connect(
            self.read_intel_error
        )
        self._process.finished.connect(self.intel_finished)

        self.detect_gpu()
        self.update_metrics()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_metrics)
        self.timer.start(3000)

        if self._driver == "i915":
            self.start_intel_monitor()

    def detect_gpu(self):
        candidates = []

        for card in Path("/sys/class/drm").glob("card*"):
            if not re.fullmatch(r"card\d+", card.name):
                continue

            device = card / "device"

            try:
                driver = (device / "driver").resolve(
                    strict=True
                ).name
            except OSError:
                continue

            if driver not in ("i915", "amdgpu"):
                continue

            vram = read_number(device / "mem_info_vram_total")
            boot = read_number(device / "boot_vga")

            candidates.append(
                (vram, boot, card, device, driver)
            )

        if not candidates:
            return

        # Prefer the GPU with more dedicated VRAM.
        _, _, self._card, self._device, self._driver = max(
            candidates,
            key=lambda item: (item[0], item[1])
        )

        self._name = {
            "i915": "Intel Graphics",
            "amdgpu": "AMD Radeon"
        }[self._driver]

        print(
            f"[QuietLayer] GPU detected: "
            f"{self._name} ({self._card.name})"
        )

    def start_intel_monitor(self):
        executable = shutil.which("intel_gpu_top")

        if not executable:
            return

        self._process.start(executable, [
            "-J",
            "-s", "3000",
            "-o", "-",
            "-d", f"drm:/dev/dri/{self._card.name}"
        ])

    def read_intel_data(self):
        self._buffer += bytes(
            self._process.readAllStandardOutput()
        ).decode("utf-8", errors="replace")

        while True:
            self._buffer = self._buffer.lstrip(" \r\n\t[,")

            if not self._buffer or self._buffer == "]":
                break

            try:
                data, end = self._decoder.raw_decode(
                    self._buffer
                )
            except json.JSONDecodeError:
                break

            self._buffer = self._buffer[end:]

            if not isinstance(data, dict):
                continue

            try:
                usage = float(
                    data["engines"]["Render/3D"]["busy"]
                )

                if math.isfinite(usage):
                    self._usage = max(0.0, min(100.0, usage))
                    self._last_sample = time.monotonic()

            except (KeyError, TypeError, ValueError):
                self._usage = -1.0

            self.metricsChanged.emit()

        if len(self._buffer) > 1048576:
            self._buffer = ""
            self._process.kill()

    def read_intel_error(self):
        message = bytes(
            self._process.readAllStandardError()
        ).decode("utf-8", errors="replace").strip()
    
        if not message:
            return
    
        if "Permission denied" in message:
            print(
                "[QuietLayer] Intel GPU usage unavailable: "
                "insufficient PMU permissions."
            )
        else:
            print(f"[QuietLayer] Intel monitor: {message}")

    def intel_finished(self, *_):
        self._usage = -1.0
        self.metricsChanged.emit()

    def update_metrics(self):
        if self._device is None:
            return

        if self._driver == "amdgpu":
            self._usage = read_number(
                self._device / "gpu_busy_percent"
            )

            self._vram_used = read_number(
                self._device / "mem_info_vram_used"
            )

            self._vram_total = read_number(
                self._device / "mem_info_vram_total"
            )

            self._temperature = -1.0

            for sensor in sorted(
                (self._device / "hwmon").glob(
                    "hwmon*/temp1_input"
                )
            ):
                value = read_number(sensor)

                if value >= 0:
                    self._temperature = value / 1000
                    break

            self._frequency = -1.0

            for sensor in sorted(
                (self._device / "hwmon").glob(
                    "hwmon*/freq1_input"
                )
            ):
                value = read_number(sensor)

                if value >= 0:
                    self._frequency = value / 1000000
                    break

        elif self._driver == "i915":
            self._frequency = -1.0

            paths = [
                self._card / "gt_act_freq_mhz",
                self._card / "gt/gt0/rps_act_freq_mhz"
            ]

            for path in paths:
                value = read_number(path)

                if value >= 0:
                    self._frequency = value
                    break

            if time.monotonic() - self._last_sample > 10:
                self._usage = -1.0

        self.metricsChanged.emit()

    def stop(self):
        if self._process.state() != QProcess.ProcessState.NotRunning:
            self._process.terminate()

            if not self._process.waitForFinished(500):
                self._process.kill()
                self._process.waitForFinished(500)

    @Property(str, constant=True)
    def name(self):
        return self._name

    @Property(str, constant=True)
    def driver(self):
        return self._driver

    @Property(float, notify=metricsChanged)
    def usage(self):
        return self._usage

    @Property(float, notify=metricsChanged)
    def frequency(self):
        return self._frequency

    @Property(float, notify=metricsChanged)
    def temperature(self):
        return self._temperature

    @Property(float, notify=metricsChanged)
    def vramUsed(self):
        return self._vram_used

    @Property(float, notify=metricsChanged)
    def vramTotal(self):
        return self._vram_total
