"""Widget kecil: kartu, chip status, checklist data (maks 3), diagram batang sel/suhu.""" # Ganti warna Cells
from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets

from ..signals import MAX_SELECTED, SERIES
from .theme import GRAPHITE, MUTED, RED, RED_DARK, SLOT_COLORS


def make_card() -> QtWidgets.QFrame:
    f = QtWidgets.QFrame()
    f.setObjectName("card")
    return f


class KpiCard(QtWidgets.QFrame):
    def __init__(self, caption: str, unit: str):
        super().__init__()
        self.setObjectName("card")
        self.unit = unit
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(16, 8, 16, 10)
        lay.setSpacing(2)
        accent = QtWidgets.QFrame()
        accent.setObjectName("accent")
        accent.setFixedHeight(2)
        self.caption = QtWidgets.QLabel(caption)
        self.caption.setProperty("class", "m")
        self.caption.setStyleSheet(f"color:{MUTED};font-size:12px;")
        self.value = QtWidgets.QLabel("—")
        self.value.setObjectName("kpiValue")
        self.sub = QtWidgets.QLabel("")
        self.sub.setStyleSheet(f"color:{MUTED};font-size:11px;")
        for w in (accent, self.caption, self.value, self.sub):
            lay.addWidget(w)

    def set_text(self, text: str) -> None:
        self.value.setText(f"{text} {self.unit}" if text != "—" else "—")

    def set_sub(self, text: str) -> None:
        self.sub.setText(text)


def _big(label: QtWidgets.QLabel, px: int, color: str | None = None) -> None:
    c = f"color:{color};" if color else ""
    label.setStyleSheet(f"font-family:'Consolas','JetBrains Mono','DejaVu Sans Mono',monospace;"
                        f"font-weight:700;font-size:{px}px;{c}")


class HeroCard(QtWidgets.QFrame):
    """Kartu utama: judul, nilai besar, baris keterangan, dan bar persen (opsional)."""

    def __init__(self, caption: str, px: int = 34, bar: bool = False):
        super().__init__()
        self.setObjectName("card")
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.setSpacing(2)
        accent = QtWidgets.QFrame()
        accent.setObjectName("accent")
        accent.setFixedHeight(2)
        self.caption = QtWidgets.QLabel(caption)
        self.caption.setStyleSheet(f"color:{MUTED};font-size:12px;")
        self.value = QtWidgets.QLabel("—")
        _big(self.value, px)
        self.sub = QtWidgets.QLabel("")
        self.sub.setStyleSheet(f"color:{MUTED};font-size:12px;")
        self.sub.setWordWrap(True)
        for w in (accent, self.caption, self.value):
            lay.addWidget(w)
        self.bar = None
        if bar:
            self.bar = QtWidgets.QProgressBar()
            self.bar.setRange(0, 1000)
            self.bar.setTextVisible(False)
            lay.addWidget(self.bar)
        lay.addWidget(self.sub)

    def set(self, value: str, sub: str = "", pct: float | None = None) -> None:
        self.value.setText(value)
        self.sub.setText(sub)
        if self.bar is not None:
            self.bar.setValue(0 if pct is None or not np.isfinite(pct) else int(max(0, min(100, pct)) * 10))


class SpeedGearCard(QtWidgets.QFrame):
    """Kecepatan (kiri) dan posisi gigi P/R/N/D + mode (kanan)."""

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        lay = QtWidgets.QHBoxLayout(self)
        lay.setContentsMargins(16, 10, 16, 10)
        left, right = QtWidgets.QVBoxLayout(), QtWidgets.QVBoxLayout()
        left.setSpacing(2)
        right.setSpacing(2)
        cap = QtWidgets.QLabel("Kecepatan")
        cap.setStyleSheet(f"color:{MUTED};font-size:12px;")
        self.speed = QtWidgets.QLabel("—")
        _big(self.speed, 40)
        self.sub = QtWidgets.QLabel("")
        self.sub.setStyleSheet(f"color:{MUTED};font-size:12px;")
        for w in (cap, self.speed, self.sub):
            left.addWidget(w)
        cap2 = QtWidgets.QLabel("Gigi")
        cap2.setStyleSheet(f"color:{MUTED};font-size:12px;")
        cap2.setAlignment(QtCore.Qt.AlignCenter)
        self.gear = QtWidgets.QLabel("—")
        _big(self.gear, 40, RED_DARK)
        self.gear.setAlignment(QtCore.Qt.AlignCenter)
        self.mode = QtWidgets.QLabel("")
        self.mode.setStyleSheet(f"color:{MUTED};font-size:12px;")
        self.mode.setAlignment(QtCore.Qt.AlignCenter)
        for w in (cap2, self.gear, self.mode):
            right.addWidget(w)
        lay.addLayout(left, 1)
        lay.addLayout(right)


class Chip(QtWidgets.QLabel):
    STYLES = {
        "off": f"background:white;border:1px solid #EAD3D8;color:{MUTED};",
        "on": f"background:#FFE9EE;border:1px solid {RED_DARK};color:#8A0C25;",
        "ok": "background:#E6F5EC;border:1px solid #1F7A44;color:#14532D;",
        "bad": f"background:#FDE2E7;border:2px solid {RED_DARK};color:#8A0C25;",
    }

    def __init__(self, text: str, state: str = "off"):
        super().__init__(text)
        self.setAlignment(QtCore.Qt.AlignCenter)
        self.set_state(state)

    def set_state(self, state: str) -> None:
        self.setStyleSheet(f"QLabel{{{self.STYLES[state]}border-radius:13px;padding:4px 12px;"
                           f"font-weight:600;font-size:12px;}}")


class SeriesChecklist(QtWidgets.QWidget):
    """Checkbox data grafik; maksimal 3 boleh tercentang. Urutan centang = urutan slot sumbu."""

    selectionChanged = QtCore.Signal(list)

    def __init__(self):
        super().__init__()
        grid = QtWidgets.QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)
        self.boxes: dict[str, QtWidgets.QCheckBox] = {}
        self.order: list[str] = []
        self.available: set[str] = {s.key for s in SERIES}
        for n, s in enumerate(SERIES):
            cb = QtWidgets.QCheckBox(s.title)
            cb.toggled.connect(lambda checked, key=s.key: self._toggled(key, checked))
            self.boxes[s.key] = cb
            grid.addWidget(cb, n // 5, n % 5)
        self._refresh()

    def selected(self) -> list[str]:
        return list(self.order)

    def set_selected(self, keys) -> None:
        for key, cb in self.boxes.items():
            cb.blockSignals(True)
            cb.setChecked(key in keys)
            cb.blockSignals(False)
        self.order = [k for k in keys if k in self.boxes][:MAX_SELECTED]
        self._refresh()
        self.selectionChanged.emit(self.selected())

    def set_available(self, keys) -> None:
        """Nonaktifkan data yang tidak ada di rekaman aktif (dan lepas centangnya)."""
        self.available = set(keys)
        for key, cb in self.boxes.items():
            if key not in self.available and cb.isChecked():
                cb.blockSignals(True)
                cb.setChecked(False)
                cb.blockSignals(False)
        self.order = [k for k in self.order if k in self.available]
        self._refresh()
        self.selectionChanged.emit(self.selected())

    def _toggled(self, key: str, checked: bool) -> None:
        if checked:
            if len(self.order) >= MAX_SELECTED:  # tolak centang ke-4
                cb = self.boxes[key]
                cb.blockSignals(True)
                cb.setChecked(False)
                cb.blockSignals(False)
                return
            self.order.append(key)
        elif key in self.order:
            self.order.remove(key)
        self._refresh()
        self.selectionChanged.emit(self.selected())

    def _refresh(self) -> None:
        full = len(self.order) >= MAX_SELECTED
        for key, cb in self.boxes.items():
            on = key in self.order
            cb.setEnabled(key in self.available and (on or not full))
            color = SLOT_COLORS[self.order.index(key)] if on else None
            cb.setStyleSheet(f"color:{color}; font-weight:700;" if color else "")


class CellBars(pg.PlotWidget):
    """Tegangan per sel (mV) pada posisi kursor; sel terendah dan tertinggi disorot.

    Jumlah sel mengikuti data (23 pada V1.1, 24 pada DBC V2.0). Sumbu Y bernilai TETAP
    (Y_MIN..Y_MAX), tidak berubah mengikuti data. Ubah konstanta di bawah untuk mengganti rentang.
    """

    Y_MIN = 2400   # mV, batas bawah tetap (juga dasar bar)
    Y_MAX = 3650   # mV, batas atas tetap
    Y_STEP = 200   # jarak label tick utama (mV)
    COLORS = ("#2CFF05", "#168002", "#25D904")   # normal, terendah, tertinggi

    def __init__(self, n_cells: int = 23, min_height: int = 0):
        super().__init__(background="w")
        self.n = 0
        if min_height:
            self.setMinimumHeight(min_height)
        self.setMouseEnabled(False, False)
        self.hideButtons()
        self.getPlotItem().showGrid(y=True, alpha=0.2)
        self.getViewBox().disableAutoRange(axis=pg.ViewBox.YAxis)       # sumbu Y tetap
        self.setYRange(self.Y_MIN, self.Y_MAX, padding=0)
        self.getAxis("left").setTickSpacing(major=self.Y_STEP, minor=self.Y_STEP / 2)
        self.items: list[pg.BarGraphItem] = []
        self._set_n(n_cells)

    def _set_n(self, n: int) -> None:
        if n == self.n:
            return
        self.n = n
        self.getAxis("bottom").setTicks([[(i + 1, str(i + 1)) for i in range(n)]])
        self.setXRange(0.2, n + 0.8, padding=0)

    def set_values(self, v: np.ndarray) -> None:
        for it in self.items:
            self.removeItem(it)
        self.items = []
        if v.size == 0 or not np.isfinite(v).any():
            return
        self._set_n(len(v))
        base = self.Y_MIN
        vc = np.clip(np.nan_to_num(v, nan=base), self.Y_MIN, self.Y_MAX)  # cegah bar keluar area chart
        x = np.arange(1, len(v) + 1)
        imin, imax = int(np.nanargmin(v)), int(np.nanargmax(v))
        normal = np.ones(len(v), bool)
        normal[[imin, imax]] = False
        for mask, color in ((normal, self.COLORS[0]), (np.arange(len(v)) == imin, self.COLORS[1]),
                            (np.arange(len(v)) == imax, self.COLORS[2])):
            if mask.any():
                it = pg.BarGraphItem(x=x[mask], height=vc[mask] - base, y0=base, width=0.7, brush=color, pen=None)
                self.addItem(it)
                self.items.append(it)


class TempBars(CellBars):
    """Suhu per sensor (°C) pada posisi kursor."""

    Y_MIN, Y_MAX, Y_STEP = 0, 80, 10
    COLORS = ("#FFB020", "#B45309", "#F97316")
