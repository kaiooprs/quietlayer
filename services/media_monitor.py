"""Shared MPRIS service: one async D-Bus connection, no subprocess polling."""
import json
import sys
import colorsys
import math
from pathlib import Path
from PySide6.QtCore import (QObject, Property, Signal, Slot, QProcess, QUrl,
                            QBuffer, QIODevice, QByteArray, QSize, QTemporaryDir, Qt)
from PySide6.QtGui import QImageReader
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

from services.mpris_process import PREFIX, choose_player, snapshot
MAX_ART = 8 * 1024 * 1024


class MprisWorker(QObject):
    sample = Signal(dict)
    diagnostic = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stopping = False
        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self._read)
        self.process.readyReadStandardError.connect(self._error)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._process_error)

    def start(self):
        self.stopping = False
        self.process.start(sys.executable, ['-u', str(Path(__file__).with_name('mpris_process.py'))])

    def _read(self):
        while self.process.canReadLine():
            raw = bytes(self.process.readLine())
            if self.stopping: continue
            try:
                data = json.loads(raw)
                if isinstance(data, dict): self.sample.emit(data)
            except (ValueError, UnicodeError): pass

    def _error(self):
        message = bytes(self.process.readAllStandardError()).decode(errors='replace').strip()
        if message and not self.stopping: self.diagnostic.emit(message[:400])

    def _finished(self, *_):
        if not self.stopping: self.sample.emit({})

    def _process_error(self, *_):
        if not self.stopping: self.diagnostic.emit(self.process.errorString())

    def command(self, service, method):
        if not self.stopping and self.process.state() == QProcess.ProcessState.Running and service.startswith(PREFIX) and method in ('PlayPause','Next','Previous'):
            self.process.write((json.dumps([service, method]) + '\n').encode())

    def stop(self):
        self.stopping = True
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.closeWriteChannel()
            if not self.process.waitForFinished(250):
                self.process.terminate()
                if not self.process.waitForFinished(350):
                    self.process.kill()
                    self.process.waitForFinished(350)


class MediaMonitor(QObject):
    changed = Signal()
    artworkChanged = Signal()
    diagnosticChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._stopping = False
        self._data = {}
        self._diagnostic = ''
        self._art_url = ''
        self._art_source = ''
        self._accent = ''
        self._remote = True
        self._reply = None
        self._art_index = 0
        self._temp = QTemporaryDir()
        self._network = QNetworkAccessManager(self)
        self.worker = MprisWorker(self)
        self.worker.sample.connect(self.update)
        self.worker.diagnostic.connect(self.set_diagnostic)

    def start(self):
        try: import dbus_next
        except ImportError:
            self.set_diagnostic('Install python-dbus-next to enable media monitoring.')
            return
        self.worker.start()

    def stop(self):
        self._stopping = True
        old, self._reply = self._reply, None
        if old: old.abort()
        self.worker.stop()

    @Slot(str)
    def set_diagnostic(self, message):
        self._diagnostic = message
        self.diagnosticChanged.emit()
        print('[QuietLayer]', message)

    @Slot(dict)
    def update(self, data):
        if self._stopping: return
        if data != self._data:
            self._data = data
            self.changed.emit()
        art = data.get('art', '')
        if art != self._art_url:
            self._art_url = art
            self._load_art()

    def allow_remote(self, enabled):
        if self._remote != enabled:
            self._remote = enabled
            self._load_art()

    def _clear_art(self):
        self._art_source = ''
        self._accent = ''
        self.artworkChanged.emit()

    def _load_art(self):
        old, self._reply = self._reply, None
        if old: old.abort()
        self._clear_art()
        url = QUrl(self._art_url)
        if url.isLocalFile():
            try:
                p = Path(url.toLocalFile())
                if p.is_file() and p.stat().st_size <= MAX_ART:
                    self._decode_art(p.read_bytes())
            except OSError: pass
        elif url.scheme().lower() == 'https' and self._remote and url.host():
            req = QNetworkRequest(url)
            req.setTransferTimeout(10000)
            req.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                             QNetworkRequest.RedirectPolicy.SameOriginRedirectPolicy)
            reply = self._network.get(req)
            self._reply = reply
            reply.downloadProgress.connect(lambda n, total: reply.abort() if n > MAX_ART or total > MAX_ART else None)
            reply.finished.connect(lambda: self._finish_art(reply))

    def _finish_art(self, reply):
        if reply is self._reply:
            self._reply = None
            if reply.error() == QNetworkReply.NetworkError.NoError and reply.bytesAvailable() <= MAX_ART:
                self._decode_art(bytes(reply.readAll()))
        reply.deleteLater()

    def _decode_art(self, data):
        if not data or len(data) > MAX_ART or not self._temp.isValid(): return
        buffer = QBuffer()
        buffer.setData(QByteArray(data))
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        reader = QImageReader(buffer)
        size = reader.size()
        if not size.isValid() or size.width() * size.height() > 32_000_000: return
        reader.setScaledSize(size.scaled(QSize(256, 256), Qt.AspectRatioMode.KeepAspectRatio))
        image = reader.read()
        if image.isNull(): return
        self._art_index += 1
        path = Path(self._temp.path()) / f'cover-{self._art_index}.png'
        if not image.save(str(path), 'PNG'): return
        # Find a representative chromatic hue, then normalize brightness for dark UI.
        sample = image.scaled(24, 24)
        weights = [0.] * 24
        for y in range(sample.height()):
            for x in range(sample.width()):
                c = sample.pixelColor(x, y)
                h, s, v = colorsys.rgb_to_hsv(c.redF(), c.greenF(), c.blueF())
                if s > .18 and v > .15:
                    weights[int(h * 24) % 24] += s * v
        if max(weights) > 0:
            h = (weights.index(max(weights)) + .5) / 24
            r, g, b = colorsys.hsv_to_rgb(h, .30, .91)
            self._accent = '#%02x%02x%02x' % tuple(round(c*255) for c in (r,g,b))
        self._art_source = QUrl.fromLocalFile(str(path)).toString()
        self.artworkChanged.emit()
        for old in path.parent.glob('cover-*.png'):
            if old != path:
                try: old.unlink()
                except OSError: pass

    @Property('QVariantMap', notify=changed)
    def data(self): return dict(self._data)

    @Property(bool, notify=changed)
    def active(self): return bool(self._data)

    @Property(str, notify=artworkChanged)
    def artwork(self): return self._art_source

    @Property(str, notify=artworkChanged)
    def accent(self): return self._accent

    @Property(str, notify=diagnosticChanged)
    def diagnostic(self): return self._diagnostic

    @Slot(str)
    def control(self, method):
        if self._data.get('canControl'):
            self.worker.command(self._data.get('service', ''), method)
