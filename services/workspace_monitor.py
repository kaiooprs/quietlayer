
import re
import shutil

from PySide6.QtCore import (
    QObject,
    Property,
    Signal,
    QProcess,
)

from PySide6.QtGui import QGuiApplication


class WorkspaceMonitor(QObject):
    changed = Signal()
    desktopChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self._count = 0
        self._current = -1
        self._desktop_showing = False
        self._stopping = False

        self._process = QProcess(self)
        self._process.setUnixProcessParameters(
            QProcess.UnixProcessFlag.CreateNewSession
        )        

        self._process.readyReadStandardOutput.connect(
            self.read_events
        )

        self._process.readyReadStandardError.connect(
            self.read_error
        )

        self._process.finished.connect(
            self.process_finished
        )

        self._process.errorOccurred.connect(
            self.process_error
        )

    def start(self):
        if QGuiApplication.platformName() != "xcb":
            return

        executable = shutil.which("xprop")

        if not executable:
            print("[QuietLayer] xprop unavailable.")
            return

        arguments = [
            "-root",
            "-spy",
            "_NET_CURRENT_DESKTOP",
            "_NET_NUMBER_OF_DESKTOPS",
            "_NET_SHOWING_DESKTOP",
        ]

        stdbuf = shutil.which("stdbuf")

        if stdbuf:
            self._process.start(
                stdbuf,
                ["-oL", executable] + arguments
            )
        else:
            self._process.start(
                executable, arguments
            )

    def read_events(self):
        previous = (self._current, self._count)
        desktop_before = self._desktop_showing

        while self._process.canReadLine():
            line = bytes(
                self._process.readLine()
            ).decode(
                "utf-8", errors="replace"
            ).strip()

            match = re.search(
                r"=\s*(\d+)\s*$", line
            )

            if not match:
                if line.startswith("_NET_SHOWING_DESKTOP"):
                    self._desktop_showing = False
                continue

            value = int(match.group(1))

            if line.startswith("_NET_CURRENT_DESKTOP"):
                self._current = value

            elif line.startswith("_NET_NUMBER_OF_DESKTOPS"):
                self._count = value

            elif line.startswith("_NET_SHOWING_DESKTOP"):
                self._desktop_showing = value == 1

        if previous != (self._current, self._count):
            self.changed.emit()
        if desktop_before != self._desktop_showing:
            self.desktopChanged.emit()

    def read_error(self):
        message = bytes(
            self._process.readAllStandardError()
        ).decode(
            "utf-8", errors="replace"
        ).strip()

        if message:
            print(
                f"[QuietLayer] Workspace monitor: {message}"
            )

    def process_error(self, *_):
        if self._stopping:
            return
    
        print(
            "[QuietLayer] Workspace monitor unavailable: "
            + self._process.errorString()
        )
    
        self.reset()    

    def process_finished(self, *_):
        self.reset()

    def reset(self):
        if self._desktop_showing:
            self._desktop_showing = False
            self.desktopChanged.emit()
        self._count = 0
        self._current = -1
        self.changed.emit()

    def stop(self):
        self._stopping = True
    
        if self._process.state() != QProcess.ProcessState.NotRunning:
            self._process.terminate()
    
            if not self._process.waitForFinished(500):
                self._process.kill()
                self._process.waitForFinished(500)

    @Property(bool, notify=desktopChanged)
    def desktopShowing(self):
        return self._desktop_showing

    @Property(int, notify=changed)
    def count(self):
        return self._count

    @Property(int, notify=changed)
    def current(self):
        return self._current

    @Property(bool, notify=changed)
    def available(self):
        return 0 <= self._current < self._count
