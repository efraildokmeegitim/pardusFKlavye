"""Hız Testi, Zabıt Katipliği 3 Dakika Sınavı ve Özel Metin seçme ekranı."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.curriculum import SPEED_TEXTS, ZABIT_TEXTS


class SpeedExamView(QWidget):
    """Zamanlı hız testleri, Zabıt Katipliği simülasyonu ve özel metin."""

    start_timed_requested = pyqtSignal(str, str, int)     # text, title, duration_sec
    start_zabit_requested = pyqtSignal(str, str)          # text, title
    start_custom_requested = pyqtSignal(str, str)         # text, title

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._selected_minutes = 1
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        title = QLabel("Hız Testi ve Sınav Simülasyonu")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Süreye karşı hızınızı ölçün veya Zabıt Katipliği 90 net kelime barajını test edin.")
        subtitle.setObjectName("MutedText")
        root.addWidget(title)
        root.addWidget(subtitle)

        tabs = QTabWidget()
        tabs.addTab(self._build_speed_tab(), "Hız Testi")
        tabs.addTab(self._build_zabit_tab(), "Zabıt Katipliği Sınavı")
        tabs.addTab(self._build_custom_tab(), "Özel Metin")
        root.addWidget(tabs, 1)

    def _build_speed_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 14, 0, 0)
        lay.setSpacing(14)

        card = QFrame()
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(20, 18, 20, 18)
        c_lay.setSpacing(14)

        lbl_dur = QLabel("Test Süresi")
        lbl_dur.setObjectName("SectionTitle")
        c_lay.addWidget(lbl_dur)

        dur_row = QHBoxLayout()
        self._dur_buttons: list[QPushButton] = []
        for mins in (1, 3, 5):
            btn = QPushButton(f"{mins} Dakika")
            btn.setObjectName("PillToggle")
            btn.setCheckable(True)
            btn.setChecked(mins == 1)
            btn.clicked.connect(lambda _=False, m=mins: self._select_duration(m))
            self._dur_buttons.append(btn)
            dur_row.addWidget(btn)
        dur_row.addStretch(1)
        c_lay.addLayout(dur_row)

        lbl_txt = QLabel("Okuma Metni Seçin")
        lbl_txt.setObjectName("SectionTitle")
        c_lay.addWidget(lbl_txt)

        self.cmb_speed = QComboBox()
        for item in SPEED_TEXTS:
            self.cmb_speed.addItem(item["title"], item["text"])
        self.cmb_speed.currentIndexChanged.connect(self._update_speed_preview)
        c_lay.addWidget(self.cmb_speed)

        self.lbl_speed_preview = QLabel("")
        self.lbl_speed_preview.setObjectName("MutedText")
        self.lbl_speed_preview.setWordWrap(True)
        c_lay.addWidget(self.lbl_speed_preview)
        self._update_speed_preview()

        btn_start = QPushButton("Hız Testini Başlat →")
        btn_start.setObjectName("PrimaryBtn")
        btn_start.clicked.connect(self._launch_speed)
        c_lay.addWidget(btn_start, alignment=Qt.AlignmentFlag.AlignLeft)

        lay.addWidget(card)
        lay.addStretch(1)
        return page

    def _build_zabit_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 14, 0, 0)
        lay.setSpacing(14)

        card = QFrame()
        card.setObjectName("HeroCard")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(20, 18, 20, 18)
        c_lay.setSpacing(12)

        lbl_h = QLabel("Adalet Bakanlığı Zabıt Katipliği 3 Dakika Sınav Simülasyonu")
        lbl_h.setObjectName("SectionTitle")
        lbl_rules = QLabel(
            "• Süre tam 3 dakikadır (180 saniye) ve ilk tuş vuruşuyla başlar.\n"
            "• Sınav sonunda yazılan metin kelime bazında değerlendirilir; her yanlış kelime doğru kelimeden düşülür.\n"
            "• Başarılı sayılmak için en az 90 Net Kelime yazılmalı ve hata oranı %40'ın altında kalmalıdır."
        )
        lbl_rules.setObjectName("MutedText")
        lbl_rules.setWordWrap(True)
        c_lay.addWidget(lbl_h)
        c_lay.addWidget(lbl_rules)

        self.cmb_zabit = QComboBox()
        for item in ZABIT_TEXTS:
            self.cmb_zabit.addItem(item["title"], item["text"])
        self.cmb_zabit.currentIndexChanged.connect(self._update_zabit_preview)
        c_lay.addWidget(self.cmb_zabit)

        self.lbl_zabit_preview = QLabel("")
        self.lbl_zabit_preview.setObjectName("MutedText")
        self.lbl_zabit_preview.setWordWrap(True)
        c_lay.addWidget(self.lbl_zabit_preview)
        self._update_zabit_preview()

        btn_start = QPushButton("3 Dakikalık Sınavı Başlat →")
        btn_start.setObjectName("PrimaryBtn")
        btn_start.clicked.connect(self._launch_zabit)
        c_lay.addWidget(btn_start, alignment=Qt.AlignmentFlag.AlignLeft)

        lay.addWidget(card)
        lay.addStretch(1)
        return page

    def _build_custom_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 14, 0, 0)
        lay.setSpacing(12)

        card = QFrame()
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(20, 18, 20, 18)
        c_lay.setSpacing(12)

        lbl = QLabel("Kendi Metninizi Yapıştırın veya Dosyadan Yükleyin")
        lbl.setObjectName("SectionTitle")
        c_lay.addWidget(lbl)

        self.txt_custom = QPlainTextEdit()
        self.txt_custom.setPlaceholderText("Pratik yapmak istediğiniz Türkçe metni buraya yazın veya yapıştırın...")
        self.txt_custom.setMinimumHeight(180)
        c_lay.addWidget(self.txt_custom)

        btn_row = QHBoxLayout()
        btn_load = QPushButton(".txt Dosyası Yükle")
        btn_load.setObjectName("SecondaryBtn")
        btn_load.clicked.connect(self._load_txt_file)

        btn_start = QPushButton("Özel Metinle Başla →")
        btn_start.setObjectName("PrimaryBtn")
        btn_start.clicked.connect(self._launch_custom)

        btn_row.addWidget(btn_load)
        btn_row.addStretch(1)
        btn_row.addWidget(btn_start)
        c_lay.addLayout(btn_row)

        lay.addWidget(card)
        lay.addStretch(1)
        return page

    def _select_duration(self, mins: int) -> None:
        self._selected_minutes = mins
        for btn, m in zip(self._dur_buttons, (1, 3, 5)):
            btn.setChecked(m == mins)

    def _update_speed_preview(self) -> None:
        txt = self.cmb_speed.currentData() or ""
        self.lbl_speed_preview.setText(txt[:220] + ("..." if len(txt) > 220 else ""))

    def _update_zabit_preview(self) -> None:
        txt = self.cmb_zabit.currentData() or ""
        self.lbl_zabit_preview.setText(txt[:240] + ("..." if len(txt) > 240 else ""))

    def _launch_speed(self) -> None:
        title = f"Hız Testi ({self._selected_minutes} Dk) — {self.cmb_speed.currentText()}"
        text = self.cmb_speed.currentData() or ""
        if text:
            self.start_timed_requested.emit(text, title, self._selected_minutes * 60)

    def _launch_zabit(self) -> None:
        title = f"Zabıt Katipliği — {self.cmb_zabit.currentText()}"
        text = self.cmb_zabit.currentData() or ""
        if text:
            self.start_zabit_requested.emit(text, title)

    def _load_txt_file(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self, "Metin Dosyası Seç", str(Path.home()), "Metin Dosyaları (*.txt);;Tüm Dosyalar (*)"
        )
        if path_str:
            try:
                content = Path(path_str).read_text(encoding="utf-8")
                self.txt_custom.setPlainText(" ".join(content.split()))
            except Exception:
                pass

    def _launch_custom(self) -> None:
        raw = " ".join(self.txt_custom.toPlainText().split())
        if raw:
            self.start_custom_requested.emit(raw, "Özel Metin Pratiği")
