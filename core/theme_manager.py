"""Shared theme presets, live appearance and system widget visibility settings."""
import json
import getpass
import pwd
import os
import re
from pathlib import Path
from PySide6.QtCore import QObject, Property, Signal, Slot, QSettings

PROFILES = {
    'detailed': dict(cpu=True, ram=True, gpu=True, gpuDetails=True, disk=True,
                     temperature=True, battery=True, workspaces=True, greeting=True,
                     date=True, uptime=True, bars=True),
    'standard': dict(cpu=True, ram=True, gpu=True, gpuDetails=False, disk=False,
                     temperature=True, battery=True, workspaces=False, greeting=True,
                     date=True, uptime=False, bars=True),
    'compact': dict(cpu=True, ram=True, gpu=True, gpuDetails=False, disk=False,
                    temperature=True, battery=False, workspaces=False, greeting=False,
                    date=False, uptime=False, bars=False),
}


def load_map(settings, key):
    try:
        value = json.loads(settings.value(key, '{}', type=str))
        return value if isinstance(value, dict) else {}
    except (TypeError, ValueError):
        return {}


class ThemeManager(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = QSettings('QuietLayer', 'QuietLayer')
        path = Path(__file__).resolve().parents[1] / 'themes' / 'presets.json'
        with path.open(encoding='utf-8') as file:
            self._presets = json.load(file)
        self._preset = self.settings.value('theme/preset', 'dark', type=str)
        if self._preset not in self._presets:
            self._preset = 'dark'
        self._profile = self.settings.value('systemMonitor/profile', 'detailed', type=str)
        if self._profile not in PROFILES:
            self._profile = 'detailed'
        self._visual_style = self.settings.value('systemMonitor/visualStyle', 'refined', type=str)
        if self._visual_style not in ('refined', 'classic'):
            self._visual_style = 'refined'
        self._greeting_name = self.settings.value('systemMonitor/greetingName', '', type=str)
        try:
            self._user_name = pwd.getpwuid(os.getuid()).pw_name
        except (KeyError, OSError):
            self._user_name = getpass.getuser()
        self._overrides = {name: load_map(self.settings, 'theme/custom/' + name)
                           for name in self._presets}
        self._sections = {name: load_map(self.settings, 'systemMonitor/sections/' + name)
                          for name in PROFILES}

    @Property(str, notify=changed)
    def preset(self):
        return self._preset

    @Property('QStringList', constant=True)
    def availablePresets(self):
        return list(self._presets)

    @Slot(str, result=bool)
    def setPreset(self, name):
        if name not in self._presets:
            return False
        if name != self._preset:
            self._preset = name
            self.settings.setValue('theme/preset', name)
            self.flush()
            self.changed.emit()
        return True

    @Property('QVariantMap', notify=changed)
    def values(self):
        values = dict(self._presets[self._preset])
        raw = self._overrides.get(self._preset, {})
        for key, value in raw.items():
            checked = self._validated(key, value)
            if checked is not None:
                if key == 'opacity':
                    background = values['background']
                    rgb = background[-6:]
                    values['background'] = f'#{round(checked * 255 / 100):02X}{rgb}'
                else:
                    values[key] = checked
        values['width'] = raw.get('width', 320) if self._validated('width', raw.get('width')) is not None else 320
        bg = values['background']
        values['opacity'] = round(int(bg[1:3], 16) * 100 / 255) if len(bg) == 9 else 100
        return values

    @Property(str, notify=changed)
    def profile(self):
        return self._profile

    @Property('QVariantMap', notify=changed)
    def sections(self):
        values = dict(PROFILES[self._profile])
        values['branding'] = self._visual_style == 'classic'
        if self._visual_style == 'refined':
            values['gpuDetails'] = False
            values['uptime'] = False
        values.update({k: v for k, v in self._sections[self._profile].items()
                       if k in values and isinstance(v, bool)})
        return values

    @staticmethod
    def _validated(key, value):
        if key == 'accent':
            return value.upper() if isinstance(value, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', value) else None
        if key == 'animations':
            return value if isinstance(value, bool) else None
        ranges = {'opacity': (0, 100), 'radius': (0, 32), 'padding': (10, 30), 'spacing': (4, 18), 'width': (260, 400)}
        if key in ranges and isinstance(value, (int, float)) and not isinstance(value, bool):
            lo, hi = ranges[key]
            if lo <= value <= hi:
                return round(value)
        return None

    @Slot(str, 'QVariant', result=bool)
    def setValue(self, key, value):
        value = self._validated(key, value)
        if value is None or (key == 'opacity' and self._preset in ('floating', 'outline')):
            return False
        values = self._overrides[self._preset]
        if values.get(key) != value:
            values[key] = value
            self.settings.setValue('theme/custom/' + self._preset, json.dumps(values))
            self.changed.emit()
        return True

    @Slot(str, result=bool)
    def setProfile(self, profile):
        if profile not in PROFILES:
            return False
        if self._profile != profile:
            self._profile = profile
            self.settings.setValue('systemMonitor/profile', profile)
            self.changed.emit()
        return True

    @Slot(str, bool)
    def setSection(self, key, visible):
        if key not in PROFILES[self._profile] and key != "branding":
            return
        values = self._sections[self._profile]
        if values.get(key) != visible:
            values[key] = visible
            self.settings.setValue('systemMonitor/sections/' + self._profile, json.dumps(values))
            self.changed.emit()

    @Property(str, notify=changed)
    def visualStyle(self):
        return self._visual_style

    @Slot(str)
    def setVisualStyle(self, style):
        if style in ('refined', 'classic') and style != self._visual_style:
            self._visual_style = style
            self.settings.setValue('systemMonitor/visualStyle', style)
            self.changed.emit()

    @Property(str, notify=changed)
    def greetingName(self):
        return self._greeting_name

    @Property(str, constant=True)
    def userName(self):
        return self._user_name

    @Property(str, notify=changed)
    def displayName(self):
        return self._greeting_name or self._user_name

    @Slot(str)
    def setGreetingName(self, name):
        name = name.strip()[:48]
        if name != self._greeting_name:
            self._greeting_name = name
            self.settings.setValue('systemMonitor/greetingName', name)
            self.changed.emit()

    @Slot()
    def resetAppearance(self):
        self._overrides[self._preset] = {}
        self.settings.remove('theme/custom/' + self._preset)
        self.changed.emit()

    @Slot()
    def resetSections(self):
        self._sections[self._profile] = {}
        self.settings.remove('systemMonitor/sections/' + self._profile)
        self.changed.emit()

    @Slot()
    def flush(self):
        self.settings.sync()
        if self.settings.status() != QSettings.Status.NoError:
            print('[QuietLayer] Failed to persist appearance settings.')
