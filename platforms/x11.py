
import subprocess

from PySide6.QtGui import QGuiApplication


def configure_desktop_window(window):
    if QGuiApplication.platformName() != "xcb":
        return False

    window_id = hex(int(window.winId()))

    QGuiApplication.sync()

    try:
        subprocess.run(
            [
                "xprop",
                "-id", window_id,
                "-f", "_NET_WM_WINDOW_TYPE", "32a",
                "-set", "_NET_WM_WINDOW_TYPE",
                "_NET_WM_WINDOW_TYPE_DESKTOP",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=3,
        )

    except (OSError, subprocess.SubprocessError) as error:
        print(f"[QuietLayer] X11 integration failed: {error}")
        return False

    print("[QuietLayer] X11 desktop window configured.")
    return True
