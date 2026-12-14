"""Read-only peripheral battery discovery: sysfs and UPower (if installed)."""
import re
from services.x11_battery import Reader
import shutil
from pathlib import Path
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QProcess, QProcessEnvironment


def read(path):
    try: return path.read_text(errors='replace').strip()
    except OSError: return ''


def identify(text):
    text = text.lower()
    if 'dualsense' in text or re.search(r'(?<![0-9a-f])(?:0000)?054c[:/](?:0000)?(?:0ce6|0df2)(?![0-9a-f])', text):
        return 'dualsense'
    if re.search(r'\bx11\b', text) and ('attack shark' in text or 'attackshark' in text or 'mouse' in text):
        return 'x11'
    return None


def receiver_id(text):
    return bool(re.search(r'(?<![0-9a-f])(?:0000)?1d57[:/](?:0000)?(?:fa60|fa61)(?![0-9a-f])', text.lower()))


def percent(text):
    try:
        n = float(str(text).strip().rstrip('%'))
        return round(n) if 0 <= n <= 100 else -1
    except (ValueError, TypeError): return -1


def empty():
    return {k: {'name': n, 'percent': -1, 'present': False, 'source': '', 'receiver': False} for k,n in [('x11','Attack Shark X11'), ('dualsense','DualSense')]}


def record(result, key, value, source):
    if not key: return
    item = result[key]
    item['present'] = True
    if value >= 0 and item['percent'] < 0:
        item.update(percent=value, source=source)


def identity(path):
    try:
        p = path.resolve()
        parts = [p, *list(p.parents)[:5]]
    except OSError: return ''
    return ' '.join(str(q.name) + ' ' + ' '.join(read(q/f) for f in ('uevent','model_name','manufacturer','product','name','idVendor','idProduct')) for q in parts)


def collect_sysfs(root=Path('/sys')):
    result = empty()
    for supply in (root/'class/power_supply').glob('*'):
        if read(supply/'present') == '0': continue
        key = identify(identity(supply) + ' ' + identity(supply/'device'))
        # Do not guess which PlayStation controller owns an ambiguous battery.
        if key:
            record(result, key, percent(read(supply/'capacity')), 'Kernel power_supply')
    for dev in (root/'bus/hid/devices').glob('*'):
        info = identity(dev)
        key = identify(info)
        record(result, key, -1, '')
        if receiver_id(info): result['x11']['receiver'] = True
        if key:
            for supply in dev.glob('power_supply/*'):
                if read(supply/'present') != '0':
                    record(result, key, percent(read(supply/'capacity')), 'Kernel power_supply')
    for dev in (root/'bus/usb/devices').glob('*'):
        name = read(dev/'manufacturer') + ' ' + read(dev/'product')
        info = name + ' ' + read(dev/'idVendor') + ':' + read(dev/'idProduct')
        record(result, identify(info), -1, '')
        if receiver_id(info): result['x11']['receiver'] = True
    return result


def merge_upower(result, output):
    for block in re.split(r'(?m)^Device:[ \t]*', output)[1:]:
        fields = dict((k.lower(), v.strip()) for k,v in re.findall(r'(?m)^[ \t]*([\w-]+):[ \t]*(.*?)[ \t]*$', block))
        if fields.get('present') == 'no': continue
        native = fields.get('native-path', '')
        key = identify(' '.join(fields.get(k, '') for k in ('vendor','model','native-path')))
        if not key and native.startswith('/') and native.startswith('/sys/'):
            key = identify(identity(Path(native)))
        # UPower may expose an estimated percentage for coarse-only batteries.
        if fields.get('battery-level','').lower() not in ('','none','unknown'):
            record(result, key, -1, '')
        else:
            record(result, key, percent(fields.get('percentage')), 'UPower')
    return result


class PeripheralMonitor(QObject):
    changed = Signal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = empty()
        self._pending = empty()
        self._mouse = Reader()
        self.mouse_timer = QTimer(self)
        self.mouse_timer.setInterval(1000)
        self.mouse_timer.timeout.connect(self._read_mouse)
        self._stopping = False
        self._rail = self._center = False
        self.timer = QTimer(self)
        self.timer.setInterval(15000)
        self.timer.timeout.connect(self.refresh)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self._kill)
        self.process = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert('LC_ALL','C')
        self.process.setProcessEnvironment(env)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._error)

    @Property('QVariantMap', notify=changed)
    def devices(self): return self._data

    def _publish(self, data):
        if not self._stopping and data != self._data:
            self._data = data
            self.changed.emit()

    @Slot(bool)
    def setRailVisible(self, visible):
        self._rail = visible
        self._update_timer()

    @Slot(bool)
    def setCenterVisible(self, visible):
        self._center = visible
        self._update_timer()

    def _update_timer(self):
        if self._stopping: return
        if self._rail or self._center:
            if not self.timer.isActive():
                self.refresh()
                self.timer.start()
            if not self.mouse_timer.isActive(): self.mouse_timer.start()
        else:
            self.timer.stop()
            self.mouse_timer.stop()
            self._mouse.close()

    def _read_mouse(self):
        if self._stopping: return
        level = self._mouse.sample()
        data = {key: dict(value) for key, value in self._data.items()}
        if level is not None:
            data["x11"].update(present=True, receiver=True, percent=level, source="HID battery telemetry (X11)")
        elif data["x11"]["source"].startswith("HID battery"):
            data["x11"].update(percent=-1, source="")
        self._publish(data)

    @Slot()
    def refresh(self):
        if self._stopping or self.process.state() != QProcess.ProcessState.NotRunning: return
        self._pending = collect_sysfs()
        exe = shutil.which('upower')
        if exe:
            self.timeout.start(4000)
            self.process.start(exe,['-d'])
        else: self._publish(self._pending)

    def _kill(self): self.process.kill()

    def _error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.timeout.stop()
            self._publish(self._pending)

    def _finished(self, code, status):
        self.timeout.stop()
        raw = bytes(self.process.readAllStandardOutput()).decode(errors='replace')
        self.process.readAllStandardError()
        if code == 0 and status == QProcess.ExitStatus.NormalExit:
            merge_upower(self._pending, raw)
        self._publish(self._pending)
        self._read_mouse()

    def stop(self):
        self._stopping = True
        self.timer.stop(); self.timeout.stop(); self.mouse_timer.stop(); self._mouse.close()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill(); self.process.waitForFinished(500)
