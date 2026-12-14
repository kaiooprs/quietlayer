"""Bridge Unix signals to Qt's main event loop without quitting in a signal handler."""
import signal
import faulthandler
from PySide6.QtCore import QTimer


def install_shutdown(app):
    pending = False
    def request(*_):
        nonlocal pending
        pending = True
    timer = QTimer(app)
    timer.setInterval(200)
    def check():
        if pending:
            timer.stop()
            print('[QuietLayer] Shutdown requested.', flush=True)
            faulthandler.dump_traceback_later(5, repeat=False)
            app.quit()
    timer.timeout.connect(check)
    signal.signal(signal.SIGINT, request)
    signal.signal(signal.SIGTERM, request)
    timer.start()
    return timer
