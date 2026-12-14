"""Isolated MPRIS transport. JSON lines over private pipes, no Qt dependency."""
import asyncio
import json
import math
import sys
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



async def run():
    from dbus_next import Message, MessageType
    from dbus_next.aio import MessageBus
    loop = asyncio.get_running_loop()
    wake = asyncio.Event()
    commands = []
    quitting = False
    # Binary nonblocking pipe avoids buffered readline hiding further commands.
    import os
    buffer = bytearray()
    def read_pipe():
        nonlocal quitting
        try: chunk = os.read(sys.stdin.fileno(), 65536)
        except BlockingIOError: return
        if not chunk:
            quitting = True
            loop.remove_reader(sys.stdin.fileno())
        else:
            buffer.extend(chunk)
            while b'\n' in buffer:
                line, _, rest = buffer.partition(b'\n'); buffer[:] = rest
                try:
                    service, method = json.loads(line)
                    if service.startswith(PREFIX) and method in ('PlayPause','Next','Previous'):
                        commands.append((service, method))
                except (ValueError, TypeError, AttributeError): pass
        wake.set()
    loop.add_reader(sys.stdin.fileno(), read_pipe)
    bus = await asyncio.wait_for(MessageBus().connect(), 3)
    previous = ''
    async def call(**kwargs):
        try:
            reply = await asyncio.wait_for(bus.call(Message(**kwargs)), 0.9)
            return reply.body if reply.message_type == MessageType.METHOD_RETURN else []
        except (asyncio.TimeoutError, OSError): return []
    def event(message):
        if message.message_type == MessageType.SIGNAL and (
            (message.path == PATH and message.member in ('PropertiesChanged','Seeked')) or
            (message.member == 'NameOwnerChanged' and message.body and str(message.body[0]).startswith(PREFIX))):
            wake.set()
    bus.add_message_handler(event)
    for rule in ("type='signal',interface='org.freedesktop.DBus.Properties',member='PropertiesChanged',path='/org/mpris/MediaPlayer2'", "type='signal',interface='org.mpris.MediaPlayer2.Player',member='Seeked'", "type='signal',interface='org.freedesktop.DBus',member='NameOwnerChanged',arg0namespace='org.mpris.MediaPlayer2'"):
        await call(destination='org.freedesktop.DBus', path='/org/freedesktop/DBus', interface='org.freedesktop.DBus', member='AddMatch', signature='s', body=[rule])
    async def get_player(service):
        data = await call(destination=service, path=PATH, interface='org.freedesktop.DBus.Properties', member='GetAll', signature='s', body=[PLAYER])
        if not data: return {}
        p = snapshot(service, data[0])
        if 'Position' not in data[0] and p['status'] in ('Playing','Paused'):
            pos = await call(destination=service, path=PATH, interface='org.freedesktop.DBus.Properties', member='Get', signature='ss', body=[PLAYER,'Position'])
            if pos:
                try: p['position'] = max(0., float(pos[0].value)/1e6)
                except (ValueError,TypeError): pass
        return p
    def publish(data): print(json.dumps(data, ensure_ascii=True), flush=True)
    try:
        while not quitting:
            wake.clear()
            pending, commands[:] = commands[:], []
            for service, method in pending:
                await call(destination=service, path=PATH, interface=PLAYER, member=method)
                if quitting: break
                # Refresh commanded player before querying other services.
                p = await get_player(service)
                if p.get('title') and p.get('status') in ('Playing','Paused'):
                    publish(p); previous = service
            if quitting: break
            names = await call(destination='org.freedesktop.DBus', path='/org/freedesktop/DBus', interface='org.freedesktop.DBus', member='ListNames')
            services = sorted(n for n in (names[0] if names else []) if n.startswith(PREFIX))
            players = await asyncio.gather(*(get_player(service) for service in services))
            selected = choose_player(players, previous)
            previous = selected.get('service','')
            publish(selected)
            if quitting: break
            try: await asyncio.wait_for(wake.wait(), 1.0 if selected.get('status') == 'Playing' else 3.0)
            except asyncio.TimeoutError: pass
    finally:
        loop.remove_reader(sys.stdin.fileno())
        bus.disconnect()

if __name__ == '__main__':
    try: asyncio.run(run())
    except (KeyboardInterrupt, BrokenPipeError): pass
    except Exception as exc: print('MPRIS:', exc, file=sys.stderr, flush=True)
