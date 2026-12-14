"""Read only batteries supplying the host, not HID peripheral batteries."""
from collections import namedtuple
from pathlib import Path
import re

Battery = namedtuple('Battery', 'percent power_plugged')


def read(path):
    try:
        return path.read_text().strip()
    except (OSError, UnicodeError):
        return ''


def number(path):
    try:
        return int(read(path))
    except ValueError:
        return None


def is_host_battery(path):
    if read(path / 'type').lower() != 'battery':
        return False
    if read(path / 'present') == '0':
        return False
    scope = read(path / 'scope').lower()
    if scope == 'system':
        return True
    if scope == 'device':
        return False
    # Older ACPI laptop batteries may lack the optional scope attribute.
    # Do not use a generic 'battery' substring: HID devices also use it.
    return bool(re.fullmatch(r'BAT\d+', path.name, re.IGNORECASE))


def read_system_battery(root=Path('/sys/class/power_supply')):
    try:
        supplies = sorted(Path(root).iterdir())
    except OSError:
        return None
    readings = []
    for path in supplies:
        if not is_host_battery(path):
            continue
        energy_now = number(path / 'energy_now')
        energy_full = number(path / 'energy_full')
        charge_now = number(path / 'charge_now')
        charge_full = number(path / 'charge_full')
        capacity = number(path / 'capacity')
        energy_valid = (energy_now is not None and energy_full is not None
                        and energy_now >= 0 and energy_full > 0)
        charge_valid = (charge_now is not None and charge_full is not None
                        and charge_now >= 0 and charge_full > 0)
        if capacity is not None and 0 <= capacity <= 100:
            percent = float(capacity)
        elif energy_valid:
            percent = min(100., 100. * energy_now / energy_full)
        elif charge_valid:
            percent = min(100., 100. * charge_now / charge_full)
        else:
            continue
        readings.append((percent, energy_now if energy_valid else None,
                         energy_full if energy_valid else None,
                         read(path / 'status').lower()))
    if not readings:
        return None
    if len(readings) > 1 and all(row[2] is not None for row in readings):
        percent = min(100., 100. * sum(row[1] for row in readings) /
                      sum(row[2] for row in readings))
    else:
        # Single battery: report its own capacity. For multiple batteries
        # lacking comparable energy data, use the mean of their percentages.
        percent = sum(row[0] for row in readings) / len(readings)
    online = [read(path / 'online') for path in supplies
              if read(path / 'scope').lower() != 'device'
              and read(path / 'type').lower() in {'mains', 'usb', 'usb_c', 'usb_pd', 'usb_pd_drp', 'wireless'}]
    online = [value for value in online if value in ('0', '1')]
    plugged = ('1' in online if online else
               any(row[3] in ('charging', 'full', 'not charging') for row in readings))
    return Battery(percent, plugged)
