import sys
import signal
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from platforms.x11 import configure_desktop_window
from services.hardware_monitor import HardwareMonitor

from services.system_monitor import SystemMonitor


def main():
    app = QGuiApplication(sys.argv)

    app.setApplicationName("QuietLayer")
    app.setApplicationVersion("0.1.0-dev")

    QQuickWindow.setDefaultAlphaBuffer(True)

    base_path = Path(__file__).resolve().parent

    monitor = SystemMonitor()
    hardware = HardwareMonitor()
    engine = QQmlApplicationEngine()

    engine.rootContext().setContextProperty(
        "systemMonitor",
        monitor
    )

    engine.rootContext().setContextProperty(
        "hardwareMonitor",
        hardware
    )

    qml_path = base_path / "widgets" / "SystemMonitor.qml"

    engine.load(QUrl.fromLocalFile(str(qml_path)))

    if not engine.rootObjects():
        print("[QuietLayer] Failed to load interface.")
        return 1

    window = engine.rootObjects()[0]

    screen = app.primaryScreen()
    geometry = screen.availableGeometry()

    margin = 24

    window.setX(
        geometry.x() + geometry.width()
        - window.width() - margin
    )

    window.setY(
        geometry.y() + margin
    )

    signal.signal(
        signal.SIGINT,
        lambda *_: app.quit()
    )

    configure_desktop_window(window)
    window.show()

    print("[QuietLayer] Prototype 001 initialized.")
    print("[QuietLayer] System Monitor active.")
    print("[QuietLayer] Press Ctrl+C to exit.")

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
