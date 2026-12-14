from PySide6.QtCore import QObject, QPoint, QSettings, Slot, QTimer
from PySide6.QtGui import QCursor, QGuiApplication
from platforms.x11 import (
    is_desktop_showing,
    show_desktop,
)



class LayoutManager(QObject):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.settings = QSettings("QuietLayer", "QuietLayer")
        self.window = None
        self._drag_offset = None
        self._edit_pending = False
        self._edit_attempts = 0

        self.edit_timer = QTimer(self)
        self.edit_timer.setInterval(200)

        self.edit_timer.timeout.connect(
            self.check_desktop_state
        )

    def attach_window(self, window):
        self.window = window

    def clamp_position(self, position, screen):
        geometry = screen.availableGeometry()

        max_x = max(
            geometry.left(),
            geometry.x() + geometry.width()
            - self.window.width()
        )

        max_y = max(
            geometry.top(),
            geometry.y() + geometry.height()
            - self.window.height()
        )

        x = max(
            geometry.left(),
            min(position.x(), max_x)
        )

        y = max(
            geometry.top(),
            min(position.y(), max_y)
        )

        return QPoint(x, y)

    def restore_position(self):
        if self.window is None:
            return

        screen = QGuiApplication.primaryScreen()
        geometry = screen.availableGeometry()

        default_position = QPoint(
            geometry.x() + geometry.width()
            - self.window.width() - 24,
            geometry.y() + 24
        )

        position = default_position

        try:
            x = int(self.settings.value("systemMonitor/x"))
            y = int(self.settings.value("systemMonitor/y"))

            saved_position = QPoint(x, y)
            saved_screen = QGuiApplication.screenAt(
                saved_position
            )

            if saved_screen is not None:
                screen = saved_screen
                position = saved_position

        except (TypeError, ValueError):
            pass

        position = self.clamp_position(position, screen)
        self.window.setPosition(position)

        print(
            f"[QuietLayer] Position restored: "
            f"{position.x()}, {position.y()}"
        )

    @Slot()
    def beginDrag(self):
        if getattr(self, "stack_active", False):
            return
        if self.window is None:
            return

        self._drag_offset = (
            QCursor.pos() - self.window.position()
        )

    @Slot()
    def dragToCursor(self):
        if self.window is None or self._drag_offset is None:
            return

        cursor = QCursor.pos()

        screen = (
            QGuiApplication.screenAt(cursor)
            or self.window.screen()
            or QGuiApplication.primaryScreen()
        )

        position = cursor - self._drag_offset
        position = self.clamp_position(position, screen)

        self.window.setPosition(position)

    @Slot()
    def endDrag(self):
        self._drag_offset = None

    @Slot()
    def savePosition(self):
        if getattr(self, "stack_active", False):
            return
        if self.window is None:
            return

        position = self.window.position()

        self.settings.setValue(
            "systemMonitor/x", position.x()
        )

        self.settings.setValue(
            "systemMonitor/y", position.y()
        )

        self.settings.sync()

        if self.settings.status() != QSettings.Status.NoError:
            print("[QuietLayer] Failed to save position.")
            return

        print(
            f"[QuietLayer] Position saved: "
            f"{position.x()}, {position.y()}"
        )


    @Slot()
    def toggleEditMode(self):
        if self.window is None:
            return

        if self.window.property("editMode"):
            self.finish_edit()
            return

        if self._edit_pending:
            self.finish_edit()
            return

        self._edit_pending = True
        self._edit_attempts = 0

        if not is_desktop_showing():
            if not show_desktop():
                self.finish_edit()
                return

        self.edit_timer.start()
        self.check_desktop_state()

    def check_desktop_state(self):
        showing = is_desktop_showing()

        if self._edit_pending:
            if showing:
                self._edit_pending = False

                self.window.setProperty(
                    "editMode", True
                )

                print("[QuietLayer] Edit mode enabled.")
                return

            self._edit_attempts += 1

            if self._edit_attempts >= 15:
                print(
                    "[QuietLayer] Desktop activation failed."
                )

                self.finish_edit()

            return

        if self.window.property("editMode") and not showing:
            self.finish_edit()

    def finish_edit(self):
        self._edit_pending = False
        self._drag_offset = None

        self.edit_timer.stop()

        if self.window.property("editMode"):
            self.savePosition()

            self.window.setProperty(
                "editMode", False
            )

            print("[QuietLayer] Edit mode disabled.")
