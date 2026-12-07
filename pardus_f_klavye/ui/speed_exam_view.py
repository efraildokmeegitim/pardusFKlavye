"""Hız Testi, Adalet Bakanlığı Zabıt/İcra/CTE Sınavı ve Özel Metin seçme ekranı."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Dict, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.curriculum import SPEED_TEXTS, load_adalet_texts


_CATEGORY_LABELS: List[tuple[str, str]] = [
    ("zabit", "Zabıt Katipliği"),
    ("icra", "İcra Katipliği"),
    ("cte", "CTE Katipliği"),
]


class SpeedExamView(QWidget):
    """Zamanlı hız testleri, Adalet Bakanlığı sınav simülasyonu ve özel metin."""

    start_timed_requested = pyqtSignal(str, str, int)     # text, title, duration_sec
    start_zabit_requested = pyqtSignal(str, str)          # text, title
    start_custom_requested = pyqtSignal(str, str)         # text, title

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._selected_minutes = 1
        self._adalet_db = load_adalet_texts()
        self._filtered_exam_items: List[Dict[str, str]] = []
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        title = QLabel("Hız Testi ve Sınav Simülasyonu")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "20 farklı hız çalışması metni ve Adalet Bakanlığı tarafından yayımlanan "
            "resmi uygulama sınavı metinleriyle pratik yapın."
        )
        subtitle.setObjectName("MutedText")
        root.addWidget(title)
        root.addWidget(subtitle)

        tabs = QTabWidget()
        tabs.addTab(self._build_speed_tab(), f"Hız Testi ({len(SPEED_TEXTS)})")
        tabs.addTab(self._build_zabit_tab(), f"Adalet Bakanlığı Sınavı ({self._total_adalet_count()})")
        tabs.addTab(self._build_custom_tab(), "Özel Metin")
        root.addWidget(tabs, 1)

    def _total_adalet_count(self) -> int:
        total = 0
        for years in self._adalet_db.values():
            for items in years.values():
                total += len(items)
        return total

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
        self._dur_buttons: List[QPushButton] = []
        for mins in (1, 3, 5, 10):
            btn = QPushButton(f"{mins} Dakika")
            btn.setObjectName("PillToggle")
            btn.setCheckable(True)
            btn.setChecked(mins == 1)
            btn.clicked.connect(lambda _=False, m=mins: self._select_duration(m))
            self._dur_buttons.append(btn)
            dur_row.addWidget(btn)
        dur_row.addStretch(1)
        c_lay.addLayout(dur_row)

        lbl_txt = QLabel(f"Okuma Metni Seçin ({len(SPEED_TEXTS)} Metin)")
        lbl_txt.setObjectName("SectionTitle")
        c_lay.addWidget(lbl_txt)

        self.cmb_speed = QComboBox()
        for idx, item in enumerate(SPEED_TEXTS, start=1):
            wc = len(item["text"].split())
            self.cmb_speed.addItem(f"{idx:02d}. {item['title']} ({wc} kelime)", item)
        self.cmb_speed.currentIndexChanged.connect(self._update_speed_preview)
        c_lay.addWidget(self.cmb_speed)

        self.lbl_speed_preview = QLabel("")
        self.lbl_speed_preview.setObjectName("MutedText")
        self.lbl_speed_preview.setWordWrap(True)
        c_lay.addWidget(self.lbl_speed_preview)
        self._update_speed_preview()

        btn_row = QHBoxLayout()
        btn_random = QPushButton("🎲 Rastgele Metin")
        btn_random.setObjectName("SecondaryBtn")
        btn_random.clicked.connect(self._launch_random_speed)

        btn_start = QPushButton("Hız Testini Başlat →")
        btn_start.setObjectName("PrimaryBtn")
        btn_start.clicked.connect(self._launch_speed)

        btn_row.addWidget(btn_random)
        btn_row.addWidget(btn_start)
        btn_row.addStretch(1)
        c_lay.addLayout(btn_row)

        lay.addWidget(card)
        lay.addStretch(1)
        return page

    def _build_zabit_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 14, 0, 0)
        lay.setSpacing(12)

        card = QFrame()
        card.setObjectName("HeroCard")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(20, 16, 20, 16)
        c_lay.setSpacing(10)

        lbl_h = QLabel("Adalet Bakanlığı 3 Dakika Uygulamalı Sınav Arşivi")
        lbl_h.setObjectName("SectionTitle")
        lbl_rules = QLabel(
            "• Süre tam 3 dakikadır (180 saniye) ve ilk tuş vuruşuyla başlar. Baraj: En az 90 Net Kelime.\n"
            "• Bakanlık tarafından yayımlanan Zabıt, İcra ve CTE Katipliği resmi metinlerinin tamamını içerir."
        )
        lbl_rules.setObjectName("MutedText")
        lbl_rules.setWordWrap(True)
        c_lay.addWidget(lbl_h)
        c_lay.addWidget(lbl_rules)

        # Filtreler: Sınav Türü + Yıl + Arama
        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)

        self.cmb_exam_cat = QComboBox()
        for cat_key, cat_label in _CATEGORY_LABELS:
            cat_years = self._adalet_db.get(cat_key, {})
            cnt = sum(len(v) for v in cat_years.values())
            self.cmb_exam_cat.addItem(f"{cat_label} ({cnt})", cat_key)
        self.cmb_exam_cat.currentIndexChanged.connect(self._on_exam_category_changed)

        self.cmb_exam_year = QComboBox()
        self.cmb_exam_year.currentIndexChanged.connect(self._refresh_exam_list)

        self.txt_exam_search = QLineEdit()
        self.txt_exam_search.setPlaceholderText("Metin adı veya içeriğinde ara...")
        self.txt_exam_search.textChanged.connect(self._refresh_exam_list)

        filter_row.addWidget(self.cmb_exam_cat, 2)
        filter_row.addWidget(self.cmb_exam_year, 1)
        filter_row.addWidget(self.txt_exam_search, 3)
        c_lay.addLayout(filter_row)

        self.lbl_exam_count = QLabel("")
        self.lbl_exam_count.setObjectName("MutedText")
        c_lay.addWidget(self.lbl_exam_count)

        # Metin listesi + önizleme
        self.list_exam = QListWidget()
        self.list_exam.setMinimumHeight(180)
        self.list_exam.currentRowChanged.connect(self._update_zabit_preview)
        self.list_exam.itemDoubleClicked.connect(lambda _item: self._launch_zabit())
        c_lay.addWidget(self.list_exam, 1)

        self.lbl_zabit_preview = QLabel("")
        self.lbl_zabit_preview.setObjectName("MutedText")
        self.lbl_zabit_preview.setWordWrap(True)
        c_lay.addWidget(self.lbl_zabit_preview)

        btn_row = QHBoxLayout()
        btn_random = QPushButton("🎲 Rastgele Metinle Başla")
        btn_random.setObjectName("SecondaryBtn")
        btn_random.clicked.connect(self._launch_random_zabit)

        btn_start = QPushButton("3 Dakikalık Sınavı Başlat →")
        btn_start.setObjectName("PrimaryBtn")
        btn_start.clicked.connect(self._launch_zabit)

        btn_row.addWidget(btn_random)
        btn_row.addWidget(btn_start)
        btn_row.addStretch(1)
        c_lay.addLayout(btn_row)

        lay.addWidget(card, 1)
        self._on_exam_category_changed()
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
        for btn, m in zip(self._dur_buttons, (1, 3, 5, 10)):
            btn.setChecked(m == mins)

    def _update_speed_preview(self) -> None:
        item = self.cmb_speed.currentData() or {}
        txt = item.get("text", "")
        self.lbl_speed_preview.setText(txt[:300] + ("..." if len(txt) > 300 else ""))

    def _launch_speed(self) -> None:
        item = self.cmb_speed.currentData()
        if not item:
            return
        title = f"Hız Testi ({self._selected_minutes} Dk) — {item['title']}"
        self.start_timed_requested.emit(item["text"], title, self._selected_minutes * 60)

    def _launch_random_speed(self) -> None:
        if not SPEED_TEXTS:
            return
        idx = random.randrange(len(SPEED_TEXTS))
        self.cmb_speed.setCurrentIndex(idx)
        self._launch_speed()

    def _on_exam_category_changed(self) -> None:
        cat_key = self.cmb_exam_cat.currentData() or "zabit"
        years_dict = self._adalet_db.get(cat_key, {})
        self.cmb_exam_year.blockSignals(True)
        self.cmb_exam_year.clear()
        self.cmb_exam_year.addItem("Tüm Yıllar", "all")
        for year in sorted(years_dict.keys(), reverse=True):
            self.cmb_exam_year.addItem(f"{year} ({len(years_dict[year])})", year)
        self.cmb_exam_year.blockSignals(False)
        self._refresh_exam_list()

    def _refresh_exam_list(self) -> None:
        cat_key = self.cmb_exam_cat.currentData() or "zabit"
        year_sel = self.cmb_exam_year.currentData() or "all"
        query = self.txt_exam_search.text().strip().lower()

        years_dict = self._adalet_db.get(cat_key, {})
        pool: List[Dict[str, str]] = []
        for year in sorted(years_dict.keys(), reverse=True):
            if year_sel != "all" and year != year_sel:
                continue
            for item in years_dict[year]:
                if query:
                    haystack = f"{item['title']} {item['text']}".lower()
                    if query not in haystack:
                        continue
                pool.append(item)

        self._filtered_exam_items = pool
        self.list_exam.blockSignals(True)
        self.list_exam.clear()
        for item in pool:
            wc = len(item["text"].split())
            self.list_exam.addItem(QListWidgetItem(f"{item['title']}  •  {wc} kelime"))
        self.list_exam.blockSignals(False)

        self.lbl_exam_count.setText(f"{len(pool)} resmi metin listeleniyor")
        if pool:
            self.list_exam.setCurrentRow(0)
        else:
            self._update_zabit_preview(-1)

    def _update_zabit_preview(self, row: int = -1) -> None:
        if row < 0 or row >= len(self._filtered_exam_items):
            self.lbl_zabit_preview.setText("Seçili kriterlere uygun metin bulunamadı.")
            return
        item = self._filtered_exam_items[row]
        txt = item["text"]
        self.lbl_zabit_preview.setText(txt[:280] + ("..." if len(txt) > 280 else ""))

    def _launch_zabit(self) -> None:
        row = self.list_exam.currentRow()
        if row < 0 or row >= len(self._filtered_exam_items):
            return
        item = self._filtered_exam_items[row]
        cat_name = dict(_CATEGORY_LABELS).get(item.get("category", "zabit"), "Zabıt Katipliği")
        title = f"{cat_name} — {item['title']}"
        self.start_zabit_requested.emit(item["text"], title)

    def _launch_random_zabit(self) -> None:
        if not self._filtered_exam_items:
            return
        row = random.randrange(len(self._filtered_exam_items))
        self.list_exam.setCurrentRow(row)
        self._launch_zabit()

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
