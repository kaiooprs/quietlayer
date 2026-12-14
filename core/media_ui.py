"""Media desktop presentation, independent placement and first control-center window."""
from pathlib import Path
from PySide6.QtCore import QObject, Property, Signal, Slot, QSettings, QPoint, QUrl, QTimer
from PySide6.QtGui import QGuiApplication, QCursor
from PySide6.QtNetwork import QLocalServer
from platforms.x11 import configure_desktop_window
from core.widget_stack import WidgetStack
from core.control_services import ControlServices
from services.peripheral_monitor import PeripheralMonitor


class MediaUI(QObject):
    changed = Signal()

    def __init__(self, path, engine, layout, settings_ui, monitor, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.layout = layout
        self.settings_ui = settings_ui
        self.monitor = monitor
        self.settings = QSettings('QuietLayer', 'QuietLayer')
        self.window = None
        self.center = None
        self._ready = False
        self._drag = None
        self._enabled = self.settings.value('media/desktopEnabled', True, type=bool)
        self._adaptive = self.settings.value('media/adaptiveColors', True, type=bool)
        self._remote = self.settings.value('media/remoteArtwork', True, type=bool)
        self._width = max(260, min(400, self.settings.value('media/width', 320, type=int)))
        self.monitor.allow_remote(self._remote)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        QLocalServer.removeServer(path)
        self.server.newConnection.connect(self._receive)
        if not self.server.listen(path):
            print('[QuietLayer] Control center socket:', self.server.errorString())
        self.fit_timer = QTimer(self)
        self.fit_timer.setSingleShot(True)
        self.fit_timer.setInterval(100)
        self.fit_timer.timeout.connect(self.fit)

    def _load(self, name):
        before = len(self.engine.rootObjects())
        self.engine.load(QUrl.fromLocalFile(str(Path(__file__).resolve().parents[1] / 'widgets' / name)))
        roots = self.engine.rootObjects()
        if len(roots) <= before:
            print('[QuietLayer] Could not load', name)
            return None
        return roots[-1]

    def start(self):
        workspace = self.engine.rootContext().contextProperty('workspaceMonitor')
        self.stack = WidgetStack(self, workspace, self)
        self.control_services = ControlServices(self)
        self.peripherals = PeripheralMonitor(self)
        self.engine.rootContext().setContextProperty("peripheralMonitor", self.peripherals)
        self.engine.rootContext().setContextProperty('controlServices', self.control_services)
        self.engine.rootContext().setContextProperty('stackManager', self.stack)
        self.window = self._load('MediaWidget.qml')
        if self.window is not None:
            self.restore()
            configure_desktop_window(self.window)
            self.window.widthChanged.connect(self.schedule_fit)
            self.window.heightChanged.connect(self.schedule_fit)
            self._ready = True
            self.changed.emit()
        self.stack.start()
        if self.stack.rail is not None:
            self.peripherals.setRailVisible(self.stack.rail.isVisible())
        self.peripherals.refresh()
        self.monitor.start()

    def _receive(self):
        while self.server.hasPendingConnections():
            conn = self.server.nextPendingConnection()
            conn.abort()
            conn.deleteLater()
            self.openCenter()

    @Slot()
    def openCenter(self):
        self.stack.prepare_panel()
        self.layout.finish_edit()
        if self.center is None:
            self.center = self._load('ControlCenter.qml')
            if self.center is None: return
            screen = QGuiApplication.primaryScreen()
            if screen:
                area = screen.availableGeometry()
                self.center.setPosition(QPoint(area.x() + area.width() - self.center.width() - 24,
                                               area.y() + 24))
        self.center.show()
        self.center.raise_()
        self.center.requestActivate()

    @Slot()
    def openSettings(self):
        self.stack.prepare_panel()
        if self.center: self.center.hide()
        self.settings_ui.open()

    @Slot()
    def editDesktop(self):
        if self.center: self.center.hide()
        if self.settings_ui.window: self.settings_ui.window.hide()
        self.layout.toggleEditMode()

    @Slot()
    def finishEdit(self):
        self.save()
        self.layout.finish_edit()

    @Property(bool, notify=changed)
    def ready(self): return self._ready

    @Property(bool, notify=changed)
    def desktopEnabled(self): return self._enabled

    @Property(bool, notify=changed)
    def adaptiveColors(self): return self._adaptive

    @Property(bool, notify=changed)
    def remoteArtwork(self): return self._remote

    @Property(int, notify=changed)
    def width(self): return self._width

    @Slot(bool)
    def setDesktopEnabled(self, value):
        self._enabled = value
        self.settings.setValue('media/desktopEnabled', value)
        self.changed.emit()

    @Slot(bool)
    def setAdaptiveColors(self, value):
        self._adaptive = value
        self.settings.setValue('media/adaptiveColors', value)
        self.changed.emit()

    @Slot(bool)
    def setRemoteArtwork(self, value):
        self._remote = value
        self.settings.setValue('media/remoteArtwork', value)
        self.monitor.allow_remote(value)
        self.changed.emit()

    @Slot(int)
    def setWidth(self, value):
        self._width = max(260, min(400, value))
        self.settings.setValue('media/width', self._width)
        self.changed.emit()

    def clamp(self, pos, screen):
        area = screen.availableGeometry()
        return QPoint(max(area.x(), min(pos.x(), area.x() + max(0, area.width()-self.window.width()))),
                      max(area.y(), min(pos.y(), area.y() + max(0, area.height()-self.window.height()))))

    def restore(self):
        screen = QGuiApplication.primaryScreen()
        if not screen: return
        a = screen.availableGeometry()
        pos = QPoint(a.x() + 24, a.y() + a.height() - self.window.height() - 24)
        try:
            saved = QPoint(int(self.settings.value('media/x')), int(self.settings.value('media/y')))
            other = QGuiApplication.screenAt(saved)
            if other: screen, pos = other, saved
        except (TypeError, ValueError): pass
        self.window.setPosition(self.clamp(pos, screen))

    def save(self):
        if self.stack.enabled or not self.window: return
        p = self.window.position()
        self.settings.setValue('media/x', p.x())
        self.settings.setValue('media/y', p.y())
        self.settings.sync()

    def schedule_fit(self, *_): self.fit_timer.start()

    def fit(self):
        if self.stack.enabled or not self.window: return
        p = self.window.position()
        screen = QGuiApplication.screenAt(p) or self.window.screen() or QGuiApplication.primaryScreen()
        if screen:
            new = self.clamp(p, screen)
            if new != p:
                self.window.setPosition(new)
                self.save()

    @Slot()
    def beginDrag(self):
        if self.stack.enabled: return
        if self.window: self._drag = QCursor.pos() - self.window.position()

    @Slot()
    def dragToCursor(self):
        if self._drag is None or not self.window: return
        cursor = QCursor.pos()
        screen = QGuiApplication.screenAt(cursor) or self.window.screen() or QGuiApplication.primaryScreen()
        if screen: self.window.setPosition(self.clamp(cursor - self._drag, screen))

    @Slot()
    def endDrag(self):
        if self._drag is not None: self.save()
        self._drag = None

    def stop(self):
        self.peripherals.stop()
        self.control_services.stop()
        self.stack.stop()
        self.fit_timer.stop()
        self.server.close()
        self.settings.sync()
        self.monitor.stop()
