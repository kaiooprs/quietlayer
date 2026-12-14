
import json
from pathlib import Path

from PySide6.QtCore import (
    QObject,
    Property,
    Signal,
    Slot,
    QSettings,
)


class ThemeManager(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.settings = QSettings(
            "QuietLayer", "QuietLayer"
        )

        path = (
            Path(__file__).resolve().parents[1]
            / "themes"
            / "presets.json"
        )

        with path.open(encoding="utf-8") as file:
            self._presets = json.load(file)

        self._preset = self.settings.value(
            "theme/preset", "dark", type=str
        )

        if self._preset not in self._presets:
            self._preset = "dark"

        print(
            f"[QuietLayer] Theme loaded: {self._preset}"
        )

    @Property(str, notify=changed)
    def preset(self):
        return self._preset

    @Property("QVariantMap", notify=changed)
    def values(self):
        return dict(self._presets[self._preset])

    @Property("QStringList", constant=True)
    def availablePresets(self):
        return list(self._presets.keys())

    @Slot(str, result=bool)
    def setPreset(self, name):
        if name not in self._presets:
            print(f"[QuietLayer] Unknown theme: {name}")
            return False

        if name == self._preset:
            return True

        self._preset = name

        self.settings.setValue(
            "theme/preset", name
        )

        self.settings.sync()

        if self.settings.status() != QSettings.Status.NoError:
            print("[QuietLayer] Failed to persist theme.")

        self.changed.emit()

        print(f"[QuietLayer] Theme selected: {name}")

        return True
