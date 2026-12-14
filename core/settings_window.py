"""Lazy settings window and a per-user local command socket."""
from pathlib import Path
from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtNetwork import QLocalServer, QLocalSocket


def request_settings(path):
    sock = QLocalSocket()
    sock.connectToServer(path)
    if not sock.waitForConnected(1000):
        print('[QuietLayer] Start QuietLayer first (python main.py).')
        return 1
    sock.disconnectFromServer()
    return 0


class SettingsWindow(QObject):
    def __init__(self, path, engine, layout, theme, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.layout = layout
        self.theme = theme
        self.window = None
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._handle)
        # Called only after the existing single-instance lock was acquired.
        QLocalServer.removeServer(path)
        if not self.server.listen(path):
            print('[QuietLayer] Settings socket unavailable:', self.server.errorString())
        self.resize_timer = QTimer(self)
        self.resize_timer.setSingleShot(True)
        self.resize_timer.setInterval(100)
        self.resize_timer.timeout.connect(self._fit_widget)
        self.layout.window.heightChanged.connect(self._schedule_fit)
        self.layout.window.widthChanged.connect(self._schedule_fit)

    def _schedule_fit(self, *_):
        self.resize_timer.start()

    def _fit_widget(self):
        if getattr(self.layout, "stack_active", False):
            return
        win = self.layout.window
        screen = QGuiApplication.screenAt(win.position()) or win.screen() or QGuiApplication.primaryScreen()
        if screen is None:
            return
        pos = self.layout.clamp_position(win.position(), screen)
        if pos != win.position():
            win.setPosition(pos)
            self.layout.savePosition()

    def _handle(self):
        while self.server.hasPendingConnections():
            conn = self.server.nextPendingConnection()
            conn.abort()
            conn.deleteLater()
            self.open()

    def open(self):
        self.layout.finish_edit()
        if self.window is None:
            before = len(self.engine.rootObjects())
            path = Path(__file__).resolve().parents[1] / 'widgets' / 'SettingsWindow.qml'
            self.engine.load(QUrl.fromLocalFile(str(path)))
            roots = self.engine.rootObjects()
            if len(roots) <= before:
                print('[QuietLayer] Settings interface failed to load.')
                return
            self.window = roots[-1]
            screen = QGuiApplication.primaryScreen()
            if screen:
                area = screen.availableGeometry()
                self.window.setWidth(min(self.window.width(), area.width()))
                self.window.setHeight(min(self.window.height(), area.height()))
                self.window.setX(area.x() + 20)
                self.window.setY(area.y() + 20)
        self.window.show()
        self.window.raise_()
        self.window.requestActivate()

    def stop(self):
        self.resize_timer.stop()
        self.server.close()
        self.theme.flush()
