import sys
import signal
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtCore import QLockFile, QStandardPaths
from platforms.x11 import configure_desktop_window
from services.hardware_monitor import HardwareMonitor
from services.gpu_monitor import GPUMonitor
from services.workspace_monitor import WorkspaceMonitor
from core.layout_manager import LayoutManager
from core.edit_command import request_edit, start_edit_server
from core.theme_manager import ThemeManager
from shiboken6 import Shiboken

from services.system_monitor import SystemMonitor


def main():
    app = QGuiApplication(sys.argv)

    app.setApplicationName("QuietLayer")
    app.setApplicationVersion("0.1.0-dev")

    runtime_dir = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.RuntimeLocation
    )
    
    if not runtime_dir:
        print("[QuietLayer] Runtime directory unavailable.")
        return 1

    socket_path = str(
        Path(runtime_dir) / "quietlayer-edit.sock"
    )

    if "--edit" in sys.argv:
        return request_edit(socket_path)
    
    lock = QLockFile(
        str(Path(runtime_dir) / "quietlayer.lock")
    )
    
    lock.setStaleLockTime(0)
    
    if not lock.tryLock(0):
        print("[QuietLayer] Another instance is running "
              "or the instance lock is unavailable.")
        return 1

    QQuickWindow.setDefaultAlphaBuffer(True)

    base_path = Path(__file__).resolve().parent

    monitor = SystemMonitor()
    hardware = HardwareMonitor()
    gpu = GPUMonitor()
    app.aboutToQuit.connect(gpu.stop)
    theme = ThemeManager()

    if "--theme" in sys.argv:
        index = sys.argv.index("--theme")

        if index + 1 >= len(sys.argv):
            print("[QuietLayer] Missing theme name.")
            return 1

        if not theme.setPreset(sys.argv[index + 1]):
            return 1    
        
    engine = QQmlApplicationEngine()

    engine.rootContext().setContextProperty(
        "themeManager",
        theme
    )

    layout = LayoutManager()
    workspace = WorkspaceMonitor()
    app.aboutToQuit.connect(workspace.stop)

    engine.rootContext().setContextProperty(
        "systemMonitor",
        monitor
    )

    engine.rootContext().setContextProperty(
        "hardwareMonitor",
        hardware
    )

    engine.rootContext().setContextProperty(
        "gpuMonitor",
        gpu
    )

    engine.rootContext().setContextProperty(
        "layoutManager",
        layout
    )

    engine.rootContext().setContextProperty(
        "workspaceMonitor",
        workspace
    )

    qml_path = base_path / "widgets" / "SystemMonitor.qml"

    engine.load(QUrl.fromLocalFile(str(qml_path)))

    if not engine.rootObjects():
        print("[QuietLayer] Failed to load interface.")
        return 1

    window = engine.rootObjects()[0]

    layout.attach_window(window)
    layout.restore_position()

    signal.signal(
        signal.SIGINT,
        lambda *_: app.quit()
    )

    configure_desktop_window(window)
    window.show()

    workspace.start()

    edit_server = start_edit_server(
        socket_path,
        layout,
        app
    )

    if edit_server is not None:
        app.aboutToQuit.connect(edit_server.close)

    print("[QuietLayer] Prototype 001 initialized.")
    print("[QuietLayer] System Monitor active.")
    print("[QuietLayer] Press Ctrl+C to exit.")

    try:
        return app.exec()
    finally:
        Shiboken.delete(engine)
        print("[QuietLayer] Shutdown completed.")


if __name__ == "__main__":
    sys.exit(main())
