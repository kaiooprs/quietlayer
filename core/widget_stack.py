"""Right-aligned desktop stack; no polling or extra permanent processes."""
from PySide6.QtCore import QObject, Property, Signal, Slot, QSettings, QTimer, QPoint
from PySide6.QtGui import QGuiApplication
from platforms.x11 import configure_desktop_window
import subprocess


def stack_positions(area, width, system_height, media_height, rail_height,
                    want_media, margin, gap):
    """Pure geometry. Reserve the action rail before optional media."""
    ax, ay, aw, ah = area
    margin = min(margin, max(0, (aw - width) // 2), max(0, (ah - system_height) // 2))
    x = max(ax, ax + aw - margin - width)
    y = ay + margin
    bottom = ay + ah - margin
    cursor = y + system_height
    rail_ok = cursor + gap + rail_height <= bottom
    media_ok = want_media and cursor + gap + media_height + (gap + rail_height if rail_ok else 0) <= bottom
    media_y = cursor + gap
    if media_ok:
        cursor = media_y + media_height
    rail_y = cursor + gap
    return (x, y), (x, media_y), (x, rail_y), media_ok, rail_ok


class WidgetStack(QObject):
    changed = Signal()

    def __init__(self, ui, workspace, parent=None):
        super().__init__(parent)
        self.ui = ui
        self.workspace = workspace
        self.system = ui.layout.window
        self.settings = QSettings('QuietLayer', 'QuietLayer')
        self._enabled = self.settings.value('stack/enabled', True, type=bool)
        self._gap = max(4, min(24, self.settings.value('stack/gap', 8, type=int)))
        self._margin = max(4, min(32, self.settings.value('stack/margin', 8, type=int)))
        self._media_ok = False
        self._rail_ok = False
        self._ready = False
        self._input_blocked = False
        self.rail = None
        self.screen = None
        self.ui.layout.stack_active = self._enabled
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(0)
        self.timer.timeout.connect(self.reflow)
        self.workspace.desktopChanged.connect(self.desktop_changed)

    def start(self):
        self.rail = self.ui._load('StackRail.qml')
        if self.rail is None:
            print('[QuietLayer] Stack rail unavailable; --control still works.')
        else:
            configure_desktop_window(self.rail)
            self.rail.heightChanged.connect(self.schedule)
        for win in (self.system, self.ui.window):
            if win is not None:
                win.widthChanged.connect(self.schedule)
                win.heightChanged.connect(self.schedule)
        self.ui.monitor.changed.connect(self.schedule)
        self.ui.changed.connect(self.schedule)
        app = QGuiApplication.instance()
        app.primaryScreenChanged.connect(self.screen_changed)
        self.screen_changed(app.primaryScreen())
        self._ready = True
        self.reflow()
        self.changed.emit()

    def screen_changed(self, screen):
        if self.screen is not None:
            try: self.screen.availableGeometryChanged.disconnect(self.schedule)
            except (RuntimeError, TypeError): pass
        self.screen = screen
        if screen is not None:
            screen.availableGeometryChanged.connect(self.schedule)
        self.schedule()

    def schedule(self, *_):
        if self._enabled and self._ready and not self.timer.isActive():
            self.timer.start()

    @Slot()
    def requestReflow(self):
        self.schedule()

    def reflow(self):
        if not self._enabled or not self._ready or self.screen is None:
            return
        area = self.screen.availableGeometry()
        want_media = bool(self.ui.window is not None and self.ui.desktopEnabled and
                          (self.ui.monitor.active or self.system.property('editMode')))
        rail_height = self.rail.height() if self.rail is not None else 0
        system_pos, media_pos, rail_pos, media_ok, rail_ok = stack_positions(
            (area.x(), area.y(), area.width(), area.height()), self.system.width(),
            self.system.height(), self.ui.window.height() if self.ui.window is not None else 0,
            rail_height, want_media, self._margin, self._gap)
        rail_ok = rail_ok and self.rail is not None
        for win, pos in ((self.system, system_pos), (self.ui.window, media_pos), (self.rail, rail_pos)):
            if win is not None and win.position() != QPoint(*pos):
                win.setPosition(QPoint(*pos))
        if (media_ok, rail_ok) != (self._media_ok, self._rail_ok):
            self._media_ok, self._rail_ok = media_ok, rail_ok
            self.changed.emit()

    @Property(bool, notify=changed)
    def enabled(self): return self._enabled

    @Property(bool, notify=changed)
    def allowsMedia(self): return not self._enabled or self._media_ok

    @Property(bool, notify=changed)
    def railVisible(self): return self._enabled and self._ready and self._rail_ok

    @Property(bool, notify=changed)
    def desktopInput(self): return self.workspace.desktopShowing and not self._input_blocked

    @Property(int, notify=changed)
    def gap(self): return self._gap

    @Property(int, notify=changed)
    def margin(self): return self._margin

    @Slot(bool)
    def setEnabled(self, enabled):
        if enabled == self._enabled: return
        if self.system.property('editMode'):
            self.ui.layout.finish_edit()
        self._enabled = enabled
        self.ui.layout.stack_active = enabled
        self.settings.setValue('stack/enabled', enabled)
        self._media_ok = False
        self._rail_ok = False
        self.changed.emit()
        if enabled:
            self.reflow()
        else:
            self.timer.stop()
            self.ui.layout.restore_position()
            if self.ui.window is not None: self.ui.restore()
            self.ui.settings_ui._schedule_fit()
            self.ui.schedule_fit()

    @Slot(int)
    def setGap(self, gap):
        self._gap = max(4, min(24, gap))
        self.settings.setValue('stack/gap', self._gap)
        self.changed.emit()
        self.schedule()

    @Slot(int)
    def setMargin(self, margin):
        self._margin = max(4, min(32, margin))
        self.settings.setValue('stack/margin', self._margin)
        self.changed.emit()
        self.schedule()

    def desktop_changed(self):
        self._input_blocked = False
        self.changed.emit()

    def prepare_panel(self):
        if not self._enabled or not self.workspace.desktopShowing: return
        self._input_blocked = True
        self.changed.emit()
        try:
            subprocess.run(['wmctrl', '-k', 'off'], capture_output=True, check=True, timeout=0.5)
        except (OSError, subprocess.SubprocessError) as error:
            print('[QuietLayer] Could not leave Show Desktop:', error)
            # Keep input blocked until the next actual desktop state change.

    @Slot()
    def openCenter(self):
        self.ui.openCenter()

    @Slot()
    def openSettings(self):
        self.ui.openSettings()

    def stop(self):
        self.timer.stop()
        self._ready = False
        self._input_blocked = True
        self.changed.emit()
        self.settings.sync()
