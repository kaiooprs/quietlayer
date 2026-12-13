
from datetime import datetime

import psutil
from PySide6.QtCore import QObject, Property, Signal, QTimer


class SystemMonitor(QObject):
    clockChanged = Signal()
    metricsChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self._clock = ""
        self._date = ""
        self._greeting = ""

        self._cpu = 0.0
        self._ram = 0.0
        self._ram_used = 0.0
        self._ram_total = 0.0

        # Initialize CPU measurement.
        psutil.cpu_percent(interval=None)

        self.update_clock()
        self.update_memory()

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)

        self.metrics_timer = QTimer(self)
        self.metrics_timer.timeout.connect(self.update_metrics)
        self.metrics_timer.start(2000)

    def update_clock(self):
        now = datetime.now()

        weekdays = [
            "Segunda-feira", "Terça-feira", "Quarta-feira",
            "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"
        ]

        months = [
            "janeiro", "fevereiro", "março", "abril",
            "maio", "junho", "julho", "agosto",
            "setembro", "outubro", "novembro", "dezembro"
        ]

        clock = now.strftime("%H:%M")

        date = (
            f"{weekdays[now.weekday()]}, "
            f"{now.day} de {months[now.month - 1]}"
        )

        hour = now.hour

        if hour < 5:
            greeting = "Boa madrugada."
        elif hour < 12:
            greeting = "Bom dia."
        elif hour < 18:
            greeting = "Boa tarde."
        else:
            greeting = "Boa noite."

        new_values = (clock, date, greeting)
        old_values = (self._clock, self._date, self._greeting)

        if new_values != old_values:
            self._clock, self._date, self._greeting = new_values
            self.clockChanged.emit()

    def update_memory(self):
        memory = psutil.virtual_memory()
        gib = 1024 ** 3

        self._ram = memory.percent
        self._ram_used = (memory.total - memory.available) / gib
        self._ram_total = memory.total / gib

    def update_metrics(self):
        self._cpu = psutil.cpu_percent(interval=None)
        self.update_memory()
        self.metricsChanged.emit()

    @Property(str, notify=clockChanged)
    def clock(self):
        return self._clock

    @Property(str, notify=clockChanged)
    def date(self):
        return self._date

    @Property(str, notify=clockChanged)
    def greeting(self):
        return self._greeting

    @Property(float, notify=metricsChanged)
    def cpu(self):
        return self._cpu

    @Property(float, notify=metricsChanged)
    def ram(self):
        return self._ram

    @Property(float, notify=metricsChanged)
    def ramUsed(self):
        return self._ram_used

    @Property(float, notify=metricsChanged)
    def ramTotal(self):
        return self._ram_total
