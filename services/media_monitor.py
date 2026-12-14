"""Shared MPRIS service: one async D-Bus connection, no subprocess polling."""
import asyncio
import colorsys
import math
from pathlib import Path
from PySide6.QtCore import (QObject, Property, Signal, Slot, QThread, QUrl,
                            QBuffer, QIODevice, QByteArray, QSize, QTemporaryDir, Qt)
from PySide6.QtGui import QImageReader
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

PREFIX = 'org.mpris.MediaPlayer2.'
PLAYER = 'org.mpris.MediaPlayer2.Player'
PATH = '/org/mpris/MediaPlayer2'
MAX_ART = 8 * 1024 * 1024


def choose_player(players, previous=''):
    """Prefer playing, retain previous player within same priority, then Spotify."""
    candidates = [p for p in players if p.get('title') and p.get('status') in ('Playing', 'Paused')]
    if not candidates:
        return {}
    return max(candidates, key=lambda p: (p['status'] == 'Playing', p['service'] == previous,
                                        p['service'].startswith(PREFIX + 'spotify')))


def snapshot(service, props):
    def val(key, default=None):
        return getattr(props.get(key), 'value', default)
    md = val('Metadata', {}) or {}
    def meta(key, default=None):
        return getattr(md.get(key), 'value', default)
    def seconds(value):
        try:
            v = float(value) / 1_000_000
            return max(0., v) if math.isfinite(v) else 0.
        except (ValueError, TypeError):
            return 0.
    artists = meta('xesam:artist', []) or []
    if isinstance(artists, str): artists = [artists]
    return dict(service=service, player=service[len(PREFIX):], title=str(meta('xesam:title', '') or ''),
                artist=', '.join(map(str, artists)), album=str(meta('xesam:album', '') or ''),
                art=str(meta('mpris:artUrl', '') or ''), status=val('PlaybackStatus', 'Stopped'),
                position=seconds(val('Position', 0)), length=seconds(meta('mpris:length', 0)),
                canControl=bool(val('CanControl', False)), canNext=bool(val('CanGoNext', False)),
                canPrevious=bool(val('CanGoPrevious', False)), canPlay=bool(val('CanPlay', False)),
                canPause=bool(val('CanPause', False)))


class MprisWorker(QThread):
    sample = Signal(dict)
    diagnostic = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.loop = None
        self.wake = None
        self.commands = []  # accessed only in worker event loop

    def run(self):
        try:
            asyncio.run(self._run())
        except Exception as exc:
            self.diagnostic.emit('MPRIS unavailable: ' + str(exc))
            self.sample.emit({})
        finally:
            self.loop = None
            self.wake = None

    def command(self, service, method):
        if method not in ('PlayPause', 'Next', 'Previous') or not service.startswith(PREFIX):
            return
        loop = self.loop
        if loop and not loop.is_closed():
            def enqueue():
                self.commands.append((service, method))
                if self.wake: self.wake.set()
            try: loop.call_soon_threadsafe(enqueue)
            except RuntimeError: pass

    def stop(self):
        self.requestInterruption()
        loop = self.loop
        if loop and not loop.is_closed() and self.wake:
            try: loop.call_soon_threadsafe(self.wake.set)
            except RuntimeError: pass
        self.wait()  # all bus requests are time-bounded

    async def _run(self):
        from dbus_next import Message, MessageType
        from dbus_next.aio import MessageBus
        self.loop = asyncio.get_running_loop()
        self.wake = asyncio.Event()
        bus = await asyncio.wait_for(MessageBus().connect(), 3)
        previous = ''
        async def call(**kwargs):
            try:
                reply = await asyncio.wait_for(bus.call(Message(**kwargs)), 1.5)
                return reply.body if reply.message_type == MessageType.METHOD_RETURN else []
            except (asyncio.TimeoutError, OSError):
                return []
        async def get_player(service):
            data = await call(destination=service, path=PATH,
                              interface='org.freedesktop.DBus.Properties', member='GetAll',
                              signature='s', body=[PLAYER])
            if not data: return {}
            p = snapshot(service, data[0])
            if 'Position' not in data[0] and p['status'] in ('Playing', 'Paused'):
                position = await call(destination=service, path=PATH,
                                      interface='org.freedesktop.DBus.Properties', member='Get',
                                      signature='ss', body=[PLAYER, 'Position'])
                if position:
                    p['position'] = max(0., float(position[0].value) / 1e6)
            return p
        try:
            while not self.isInterruptionRequested():
                self.wake.clear()
                cmds, self.commands = self.commands, []
                for service, method in cmds[:8]:
                    if self.isInterruptionRequested(): break
                    await call(destination=service, path=PATH, interface=PLAYER, member=method)
                if self.isInterruptionRequested(): break
                names = await call(destination='org.freedesktop.DBus', path='/org/freedesktop/DBus',
                                   interface='org.freedesktop.DBus', member='ListNames')
                services = sorted(n for n in (names[0] if names else []) if n.startswith(PREFIX))
                players = await asyncio.gather(*(get_player(s) for s in services))
                selected = choose_player(players, previous)
                previous = selected.get('service', '')
                self.sample.emit(selected)
                if self.isInterruptionRequested(): break
                try: await asyncio.wait_for(self.wake.wait(), 1.5 if selected.get('status') == 'Playing' else 4.)
                except asyncio.TimeoutError: pass
        finally:
            bus.disconnect()


class MediaMonitor(QObject):
    changed = Signal()
    artworkChanged = Signal()
    diagnosticChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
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
        if self._reply:
            self._reply.abort()
        self.worker.stop()

    @Slot(str)
    def set_diagnostic(self, message):
        self._diagnostic = message
        self.diagnosticChanged.emit()
        print('[QuietLayer]', message)

    @Slot(dict)
    def update(self, data):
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
