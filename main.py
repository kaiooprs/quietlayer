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
from core.settings_window import SettingsWindow, request_settings
from core.media_ui import MediaUI
from core.shutdown import install_shutdown
from services.media_monitor import MediaMonitor
from shiboken6 import Shiboken

from services.system_monitor import SystemMonitor


def main():
    app = QGuiApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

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

    settings_socket = str(Path(runtime_dir) / "quietlayer-settings.sock")
    control_socket = str(Path(runtime_dir) / "quietlayer-control.sock")
    if "--control" in sys.argv or "--media" in sys.argv:
        return request_settings(control_socket)

    if "--settings" in sys.argv:
        return request_settings(settings_socket)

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

    settings_ui = SettingsWindow(settings_socket, engine, layout, theme, app)
    app.aboutToQuit.connect(settings_ui.stop)

    media = MediaMonitor(app)
    media_ui = MediaUI(control_socket, engine, layout, settings_ui, media, app)
    engine.rootContext().setContextProperty("systemWidget", window)
    engine.rootContext().setContextProperty("mediaMonitor", media)
    engine.rootContext().setContextProperty("mediaUi", media_ui)
    app.aboutToQuit.connect(media_ui.stop)
    media_ui.start()

    print("[QuietLayer] Prototype 007-C initialized.")
    print("[QuietLayer] System Monitor active.")
    print("[QuietLayer] Press Ctrl+C to exit.")

    try:
        shutdown_timer = install_shutdown(app)
        return app.exec()
    finally:
        print("[QuietLayer] Destroying QML engine.", flush=True)
        Shiboken.delete(engine)
        __import__("faulthandler").cancel_dump_traceback_later()
        print("[QuietLayer] Shutdown completed.")


if __name__ == "__main__":
    sys.exit(main())
