"""Sterne aus dem lokalen Bestand oder aus der Kepler-Sammlung bei MAST öffnen."""
from pathlib import Path
import re

from PySide6.QtCore import QStandardPaths, QThread, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QHeaderView, QLineEdit, QProgressBar,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)

from lichtkurve.archivdaten import download, validate_folder
from lichtkurve.labor import button, card, label, row
from lichtkurve.wissen import STERN_LADEN, Wissen

EXAMPLES = {
    11804437: "KOI-4878.01",
    8644288: "Kepler-18",
    11904151: "Kepler-10",
    11442793: "Kepler-90",
}


def downloads():
    home = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    if not home:
        raise OSError("Kein lokaler Speicherort für Downloads verfügbar.")
    return Path(home) / "Lichtkurven"


def inventory(base, root):
    seen = set()
    for kic, name in EXAMPLES.items():
        folder = base / "originale" if kic == 11804437 else base / "beispiele" / str(kic)
        if ((root / str(kic) / "quellen.csv").is_file() and kic != 11804437):
            folder = root / str(kic)
        if (folder.is_dir() and any(folder.glob("*_llc.fits"))
                and (kic == 11804437 or (folder / "quellen.csv").is_file())):
            seen.add(kic)
            yield kic, name, folder
    if root.is_dir():
        for folder in sorted(root.iterdir()):
            if (re.fullmatch(r"[1-9][0-9]{0,8}", folder.name) and int(folder.name) not in seen
                    and (folder / "quellen.csv").is_file()):
                yield int(folder.name), "Heruntergeladen", folder


class Fetch(QThread):
    status = Signal(str)

    def __init__(self, kic, root):
        super().__init__()
        self.kic, self.root = kic, root
        self.folder, self.error = None, ""

    def run(self):
        try:
            self.folder = download(self.kic, self.root, self.status.emit, self.isInterruptionRequested)
        except Exception as exc:
            self.error = str(exc) or "Download fehlgeschlagen."


class Stars(QDialog):
    def __init__(self, window, base, root=None):
        super().__init__(window)
        self.setWindowTitle("Stern laden  ·  Kepler")
        self.resize(655, 556)
        self.setMinimumSize(526, 468)
        self.root = root or downloads()
        self.worker = None
        self.loader = window.load
        self.setStyleSheet("""
          QLineEdit { background: white; border: 1px solid #aebfd8; border-radius: 6px;
                      padding: 6px 9px; min-height: 21px; }
          QLineEdit:focus { border-color: #145fae; }
          QPushButton#accent:disabled { background: #e7eef7; color: #647d96; border-color: #e7eef7; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        local = card(layout, 1)
        header = row(local)
        label(header, "Gespeicherte Sterne", "headline", 1)
        self.open_button = button(header, "Öffnen", self.open_selected, primary=True)
        self.stars = QTableWidget(0, 3)
        self.stars.setAccessibleName("Beispiele und Downloads")
        self.stars.setHorizontalHeaderLabels(["Stern", "KIC-Nummer", "Quartale"])
        self.stars.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.stars.verticalHeader().hide()
        self.stars.verticalHeader().setDefaultSectionSize(34)
        self.stars.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.stars.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.stars.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.stars.setShowGrid(False)
        self.stars.setAlternatingRowColors(True)
        self.stars.setMinimumHeight(113)
        self.stars.cellDoubleClicked.connect(self.open_selected)
        local.addWidget(self.stars)
        self.entries = list(inventory(base, self.root))
        self.stars.setRowCount(len(self.entries))
        active = 0
        for i, (kic, name, path) in enumerate(self.entries):
            if window.data and window.data.kic == kic:
                active = i
            for col, value in enumerate((name, kic, len(list(path.glob("*_llc.fits"))))):
                item = QTableWidgetItem(str(value))
                item.setToolTip(str(path))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.stars.setItem(i, col, item)
        if self.entries:
            self.stars.selectRow(active)
        else:
            self.open_button.setEnabled(False)
        label(local, "Zum Ausprobieren eignet sich Kepler-18 mit drei bekannten Planeten.", wrap=True)

        remote = card(layout)
        info = row(remote)
        label(info, "Weiteren Stern laden", "headline", 1)
        button(info, "Wo finde ich die Nummer?", self.explain)
        label(remote, "MAST  ·  Kepler-Lichtkurven mit etwa einer Messung pro halber Stunde.", wrap=True)
        controls = row(remote)
        self.kic = QLineEdit()
        self.kic.setAccessibleName("KIC-Nummer des Sterns")
        self.kic.setPlaceholderText("KIC-Nummer eingeben")
        self.kic.returnPressed.connect(self.start)
        controls.addWidget(self.kic, 1)
        self.fetch = button(controls, "Herunterladen", self.start, primary=True)
        self.meter = QProgressBar()
        self.meter.setRange(0, 0)
        self.meter.setFixedHeight(8)
        self.meter.hide()
        remote.addWidget(self.meter)
        self.status = label(remote, "Alle verfügbaren Quartale werden geprüft, gespeichert und direkt geöffnet.",
                            wrap=True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        bottom = row(layout)
        folder = button(bottom, "Downloadordner öffnen", self.open_downloads)
        folder.setToolTip(str(self.root))
        folder.setEnabled(self.root.is_dir())
        bottom.addStretch()
        self.close_btn = button(bottom, "Schließen", self.reject)
        for btn in self.findChildren(type(self.close_btn)):
            btn.setAutoDefault(False)

    def open_downloads(self):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.root))):
            self.status.setText(f"Ordner konnte nicht geöffnet werden. Speicherort {self.root}")

    def explain(self):
        dialog = Wissen(self, kapitel=STERN_LADEN)
        dialog.exec()
        dialog.deleteLater()

    def open_selected(self):
        index = self.stars.currentRow()
        if self.worker is None and 0 <= index < len(self.entries):
            kic, _, folder = self.entries[index]
            self.load_star(kic, folder)

    def load_star(self, kic, folder, *, checked=False):
        try:
            if not checked and folder.name != "originale":
                validate_folder(kic, folder)
            self.loader(folder, expected_kic=kic)
        except Exception as exc:
            self.status.setText(str(exc))
            return
        self.accept()

    def start(self):
        if self.worker is not None:
            return
        entry = self.kic.text().strip()
        if not re.fullmatch(r"[0-9]{1,9}", entry) or int(entry) == 0:
            self.status.setText("Bitte nur die Ziffern der KIC-Nummer eingeben, zum Beispiel 8644288.")
            self.kic.setFocus()
            return
        kic = int(entry)
        for saved, _, folder in self.entries:
            if saved == kic:
                if folder.parent != self.root and folder.name != "originale":
                    try:
                        validate_folder(kic, folder)
                    except (OSError, ValueError):
                        break  # Bei defektem Beispiel separat in den Downloadordner laden.
                self.load_star(kic, folder, checked=folder.parent != self.root)
                return
        self.aborting = False
        self.worker = Fetch(kic, self.root)
        self.worker.status.connect(self.status.setText)
        self.worker.finished.connect(self.download_finished)
        self.lock(True)
        self.worker.start()

    def lock(self, busy):
        self.close_btn.setText("Abbrechen" if busy else "Schließen")
        self.close_btn.setEnabled(True)
        self.meter.setVisible(busy)
        self.open_button.setEnabled(not busy and bool(self.entries))
        for widget in (self.stars, self.kic, self.fetch):
            widget.setDisabled(busy)

    def download_finished(self):
        worker, self.worker = self.worker, None
        self.lock(False)
        worker.deleteLater()
        if self.aborting:
            self.status.setText("Download abgebrochen. Der bisherige Stern bleibt geöffnet.")
        elif worker.error:
            self.status.setText(worker.error)
        else:
            self.load_star(worker.kic, worker.folder, checked=True)

    def reject(self):
        if self.worker:
            self.aborting = True
            self.worker.requestInterruption()
            self.close_btn.setEnabled(False)
            self.status.setText("Download wird beendet …")
        else:
            super().reject()
