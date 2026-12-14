"""Optional, on-demand integrations for the control center."""
import re
import shutil
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QProcess, QProcessEnvironment


def parse_warp_status(text):
    match = re.search(r'^\s*(?:Status update|Status)\s*:\s*(.+)$', text, re.M | re.I)
    if not match:
        return 'unknown'
    value = match.group(1).strip().lower().rstrip('.')
    if value in ('connected', 'disconnected', 'connecting', 'disconnecting'):
        return value
    return 'unknown'


class ControlServices(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._visible = False
        self._rail_visible = False
        self._stopping = False
        self._busy = False
        self._status = 'unknown'
        self._message = ''
        self._exe = shutil.which('warp-cli')
        self._action = ''
        self._timed_out = False
        self.process = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert('LC_ALL', 'C')
        self.process.setProcessEnvironment(env)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._error)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self._timeout)
        self.poll = QTimer(self)
        self.poll.setInterval(3000)
        self.poll.timeout.connect(self.refresh)

    @Property(bool, notify=changed)
    def available(self): return bool(self._exe)

    @Property(bool, notify=changed)
    def busy(self): return self._busy

    @Property(str, notify=changed)
    def status(self): return self._status

    @Property(str, notify=changed)
    def message(self): return self._message

    @Slot(bool)
    def setVisible(self, visible):
        self._visible = visible
        self._update_poll()

    @Slot(bool)
    def setRailVisible(self, visible):
        self._rail_visible = visible
        self._update_poll()

    def _update_poll(self):
        if (self._visible or self._rail_visible) and not self._stopping:
            self._exe = shutil.which('warp-cli')
            self.changed.emit()
            self.refresh()
            if self._exe: self.poll.start(3000 if self._visible else 10000)
        else:
            self.poll.stop()

    @Slot()
    def refresh(self):
        self._run('status')

    @Slot()
    def toggleWarp(self):
        if self._status in ('connected', 'disconnected'):
            self._run('disconnect' if self._status == 'connected' else 'connect')

    def _run(self, action):
        if self._stopping or not self._exe or self._busy or self.process.state() != QProcess.ProcessState.NotRunning:
            return
        self._action = action
        self._busy = True
        self._timed_out = False
        if action != 'status': self._message = ''
        self.changed.emit()
        self.timeout.start(8000)
        self.process.start(self._exe, [action])

    def _timeout(self):
        self._timed_out = True
        self.process.kill()

    def _error(self, error):
        if self._stopping: return
        if error == QProcess.ProcessError.FailedToStart:
            self.timeout.stop()
            self._busy = False
            self._status = 'unknown'
            self._message = 'Could not start warp-cli.'
            self.changed.emit()

    def _finished(self, code, exit_status):
        self.timeout.stop()
        stdout = bytes(self.process.readAllStandardOutput()).decode('utf-8', 'replace')
        stderr = bytes(self.process.readAllStandardError()).decode('utf-8', 'replace')
        self._busy = False
        if self._stopping: return
        action = self._action
        if self._timed_out or code != 0 or exit_status != QProcess.ExitStatus.NormalExit:
            self._status = 'unknown'
            self._message = 'WARP command timed out.' if self._timed_out else ((stderr or stdout).strip()[:240] or 'WARP command failed.')
        elif action == 'status':
            self._status = parse_warp_status(stdout)
            if self._status == 'unknown':
                self._message = stdout.strip()[:240] or 'WARP status unavailable.'
            elif self._message == 'Could not start warp-cli.' or not self._message.startswith('Action failed:'):
                self._message = ''
        else:
            # A successful command is not evidence that the tunnel is established.
            self._status = 'unknown'
            self._message = 'Request sent; checking connection.'
        self.changed.emit()
        if action != 'status' and not self._stopping:
            if self._timed_out or code != 0 or exit_status != QProcess.ExitStatus.NormalExit:
                self._message = 'Action failed: ' + self._message
                self.changed.emit()
            QTimer.singleShot(300, self.refresh)

    def stop(self):
        self._stopping = True
        self.poll.stop()
        self.timeout.stop()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
            self.process.waitForFinished(500)
