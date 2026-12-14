"""Passive battery telemetry from the X11 receiver's vendor interface only.
Protocol reference: https://github.com/iago-fragnan/attack-shark-linux/blob/main/docs/PROTOCOL.md
No feature reports or writes; unknown report variants are ignored.
"""
import os
import time
from pathlib import Path


def candidates(sysroot=Path('/sys'), devroot=Path('/dev')):
    for entry in sorted((sysroot/'class/hidraw').glob('hidraw*')):
        try:
            parents = [entry.resolve(strict=True), *entry.resolve(strict=True).parents]
            for parent in parents:
                modalias = parent/'modalias'
                if not modalias.is_file(): continue
                value = modalias.read_text().strip().lower()
                if value.startswith('usb:v1d57pfa60') and value.endswith('in02'):
                    yield devroot/entry.name
                    break
        except OSError: continue


def decode(frame):
    # X11 model 0x55 reports the percentage directly (not ten steps).
    # Reference: https://github.com/tonythewizard/attack-shark-x11-battery
    if len(frame) == 5 and frame[:4] == bytes((0x03, 0x55, 0x40, 0x01)):
        if 0 <= frame[4] <= 100:
            return frame[4]
    return None


class Reader:
    def __init__(self):
        self.fd = None
        self.path = None
        self.level = None
        self.last = 0
        self.retry = 0

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
        self.fd = self.path = self.level = None
        self.last = 0

    def sample(self):
        now = time.monotonic()
        if self.fd is None and now >= self.retry:
            self.retry = now + 5
            for path in candidates():
                try: self.fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
                except OSError: continue
                self.path = path
                break
        if self.fd is not None:
            try:
                if not self.path.exists(): self.close(); return None
                for _ in range(32):
                    try: frame = os.read(self.fd, 64)
                    except BlockingIOError: break
                    if not frame: self.close(); break
                    value = decode(frame)
                    if value is not None: self.level, self.last = value, now
            except OSError: self.close()
        return self.level if now-self.last < 90 else None
