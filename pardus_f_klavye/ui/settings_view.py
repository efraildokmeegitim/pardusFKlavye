"""Uygulama ayarları ekranı."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.storage import ProgressStore


class SettingsView(QWidget):
    """Klavye giriş modu, tema, yazım kuralı, ses ve veri sıfırlama ayarları."""

    theme_changed = pyqtSignal(str)
    settings_updated = pyqtSignal()
    progress_reset = pyqtSignal()

    def __init__(self, store: ProgressStore, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.store = store
        self._build_ui()
        self.load_from_store()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        title = QLabel("Ayarlar")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Klavye giriş modunu, görünümü ve yazım tercihlerinizi özelleştirin.")
        subtitle.setObjectName("MutedText")
        root.addWidget(title)
        root.addWidget(subtitle)

        # Giriş ve Yazım Kartı
        card_input = QFrame()
        card_input.setObjectName("Card")
        ci_lay = QVBoxLayout(card_input)
        ci_lay.setContentsMargins(20, 16, 20, 16)
        ci_lay.setSpacing(12)

        lbl_in = QLabel("Klavye ve Yazım Davranışı")
        lbl_in.setObjectName("SectionTitle")
        ci_lay.addWidget(lbl_in)

        self.chk_virtual_f = QCheckBox(
            "Sanal F Klavye Modu (Fiziksel Q klavyeyi otomatik olarak F Klavyeye dönüştürür)"
        )
        self.chk_virtual_f.toggled.connect(self._save)
        ci_lay.addWidget(self.chk_virtual_f)

        lbl_tip = QLabel(
            "İpucu: Pardus sisteminizde zaten Türkçe F düzeni kullanıyorsanız (setxkbmap tr f), "
            "Sanal F Klavye modunu kapatabilirsiniz."
        )
        lbl_tip.setObjectName("MutedText")
        lbl_tip.setWordWrap(True)
        ci_lay.addWidget(lbl_tip)

        self.chk_strict = QCheckBox("Katı Mod (Hatalı tuşta düzeltme yapılmadan ilerleme)")
        self.chk_strict.toggled.connect(self._save)
        ci_lay.addWidget(self.chk_strict)

        self.chk_sound = QCheckBox("Tuş ve Tamamlama Sesleri")
        self.chk_sound.toggled.connect(self._save)
        ci_lay.addWidget(self.chk_sound)

        self.chk_guides = QCheckBox("Ekran Klavyesi ve Parmak Rehberini Göster")
        self.chk_guides.toggled.connect(self._save)
        ci_lay.addWidget(self.chk_guides)

        root.addWidget(card_input)

        # Görünüm Kartı
        card_ui = QFrame()
        card_ui.setObjectName("Card")
        cu_lay = QVBoxLayout(card_ui)
        cu_lay.setContentsMargins(20, 16, 20, 16)
        cu_lay.setSpacing(12)

        lbl_ui = QLabel("Görünüm")
        lbl_ui.setObjectName("SectionTitle")
        cu_lay.addWidget(lbl_ui)

        row_theme = QHBoxLayout()
        row_theme.addWidget(QLabel("Tema:"))
        self.cmb_theme = QComboBox()
        self.cmb_theme.addItem("Koyu Tema (Önerilen)", "dark")
        self.cmb_theme.addItem("Açık Tema", "light")
        self.cmb_theme.currentIndexChanged.connect(self._on_theme_selected)
        row_theme.addWidget(self.cmb_theme)
        row_theme.addStretch(1)
        cu_lay.addLayout(row_theme)

        row_font = QHBoxLayout()
        row_font.addWidget(QLabel("Yazım Alanı Punto:"))
        self.spn_font = QSpinBox()
        self.spn_font.setRange(16, 34)
        self.spn_font.valueChanged.connect(self._save)
        row_font.addWidget(self.spn_font)
        row_font.addStretch(1)
        cu_lay.addLayout(row_font)

        row_len = QHBoxLayout()
        row_len.addWidget(QLabel("Ders Metni Uzunluğu:"))
        self.cmb_lesson_length = QComboBox()
        self.cmb_lesson_length.addItem("Normal (1x — Önerilen)", "normal")
        self.cmb_lesson_length.addItem("Uzun (2x — Yoğun Pratik)", "long")
        self.cmb_lesson_length.addItem("Maraton (3x — Dayanıklılık)", "marathon")
        self.cmb_lesson_length.currentIndexChanged.connect(self._save)
        row_len.addWidget(self.cmb_lesson_length)
        row_len.addStretch(1)
        cu_lay.addLayout(row_len)

        root.addWidget(card_ui)

        # Veri Yönetimi
        card_data = QFrame()
        card_data.setObjectName("Card")
        cd_lay = QHBoxLayout(card_data)
        cd_lay.setContentsMargins(20, 16, 20, 16)
        lbl_data = QLabel("Tüm ders ilerlemesini, oturum geçmişini ve tuş ısı haritasını sıfırla.")
        lbl_data.setObjectName("MutedText")
        btn_reset = QPushButton("İstatistikleri Sıfırla")
        btn_reset.setObjectName("DangerBtn")
        btn_reset.clicked.connect(self._confirm_reset)
        cd_lay.addWidget(lbl_data, 1)
        cd_lay.addWidget(btn_reset)
        root.addWidget(card_data)

        root.addStretch(1)

    def load_from_store(self) -> None:
        widgets = (
            self.chk_virtual_f,
            self.chk_strict,
            self.chk_sound,
            self.chk_guides,
            self.cmb_theme,
            self.spn_font,
            self.cmb_lesson_length,
        )
        for w in widgets:
            w.blockSignals(True)

        self.chk_virtual_f.setChecked(self.store.get_setting("virtual_f_mode", True))
        self.chk_strict.setChecked(self.store.get_setting("strict_mode", True))
        self.chk_sound.setChecked(self.store.get_setting("sound_enabled", True))
        self.chk_guides.setChecked(self.store.get_setting("show_guides", True))
        self.spn_font.setValue(int(self.store.get_setting("font_size", 22)))

        theme = self.store.get_setting("theme", "dark")
        idx = 1 if theme == "light" else 0
        self.cmb_theme.setCurrentIndex(idx)

        len_val = str(self.store.get_setting("lesson_length", "normal"))
        len_idx = {"normal": 0, "long": 1, "marathon": 2}.get(len_val, 0)
        self.cmb_lesson_length.setCurrentIndex(len_idx)

        for w in widgets:
            w.blockSignals(False)

    def _save(self) -> None:
        self.store.set_setting("virtual_f_mode", self.chk_virtual_f.isChecked())
        self.store.set_setting("strict_mode", self.chk_strict.isChecked())
        self.store.set_setting("sound_enabled", self.chk_sound.isChecked())
        self.store.set_setting("show_guides", self.chk_guides.isChecked())
        self.store.set_setting("font_size", int(self.spn_font.value()))
        self.store.set_setting("lesson_length", self.cmb_lesson_length.currentData() or "normal")
        self.settings_updated.emit()

    def _on_theme_selected(self) -> None:
        theme = self.cmb_theme.currentData() or "dark"
        self.store.set_setting("theme", theme)
        self.theme_changed.emit(theme)

    def _confirm_reset(self) -> None:
        ans = QMessageBox.question(
            self,
            "İstatistikleri Sıfırla",
            "Tüm tamamlanan dersler, hız kayıtları ve tuş ısı haritası kalıcı olarak silinecek. Emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.store.reset_progress()
            self.progress_reset.emit()
