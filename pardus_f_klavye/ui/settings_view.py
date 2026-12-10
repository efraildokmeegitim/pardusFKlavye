"""Uygulama ayarları, çoklu profil yönetimi, Pardus sistem klavyesi ve erişilebilirlik ekranı."""

from __future__ import annotations

import sys
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.profiles import ProfileManager
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.core.system_keyboard import detect_linux_layout, set_linux_layout


class SettingsView(QWidget):
    """Profil yönetimi, klavye giriş modu, tema, metronom, erişilebilirlik ve sıfırlama."""

    theme_changed = pyqtSignal(str)
    settings_updated = pyqtSignal()
    progress_reset = pyqtSignal()
    profile_switched = pyqtSignal(str)  # profile_id

    def __init__(
        self,
        store: ProgressStore,
        profile_manager: Optional[ProfileManager] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.store = store
        self.profile_manager = profile_manager
        self._build_ui()
        self.load_from_store()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 18, 24, 18)
        outer.setSpacing(12)

        title = QLabel("Ayarlar")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Profilleri, klavye düzenini, erişilebilirlik ve çalışma hedeflerini özelleştirin.")
        subtitle.setObjectName("MutedText")
        outer.addWidget(title)
        outer.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        root = QVBoxLayout(body)
        root.setContentsMargins(0, 4, 8, 16)
        root.setSpacing(14)

        # Profil Yönetimi Kartı
        if self.profile_manager is not None:
            card_prof = QFrame()
            card_prof.setObjectName("Card")
            cp_lay = QVBoxLayout(card_prof)
            cp_lay.setContentsMargins(20, 14, 20, 14)
            cp_lay.setSpacing(10)

            lbl_p = QLabel("Öğrenci / Kullanıcı Profilleri")
            lbl_p.setObjectName("SectionTitle")
            cp_lay.addWidget(lbl_p)

            p_row = QHBoxLayout()
            self.cmb_profile = QComboBox()
            self.cmb_profile.currentIndexChanged.connect(self._on_profile_selected)
            btn_new_prof = QPushButton("+ Yeni Profil")
            btn_new_prof.setObjectName("PrimaryBtn")
            btn_new_prof.clicked.connect(self._create_profile)
            btn_del_prof = QPushButton("Profili Sil")
            btn_del_prof.setObjectName("DangerBtn")
            btn_del_prof.clicked.connect(self._delete_profile)

            p_row.addWidget(self.cmb_profile, 1)
            p_row.addWidget(btn_new_prof)
            p_row.addWidget(btn_del_prof)
            cp_lay.addLayout(p_row)
            root.addWidget(card_prof)
        else:
            self.cmb_profile = None  # type: ignore[assignment]

        # Giriş ve Yazım Kartı
        card_input = QFrame()
        card_input.setObjectName("Card")
        ci_lay = QVBoxLayout(card_input)
        ci_lay.setContentsMargins(20, 16, 20, 16)
        ci_lay.setSpacing(10)

        lbl_in = QLabel("Klavye ve Yazım Davranışı")
        lbl_in.setObjectName("SectionTitle")
        ci_lay.addWidget(lbl_in)

        self.chk_virtual_f = QCheckBox(
            "Sanal F Klavye Modu (Fiziksel Q klavyeyi otomatik olarak F Klavyeye dönüştürür)"
        )
        self.chk_virtual_f.toggled.connect(self._save)
        ci_lay.addWidget(self.chk_virtual_f)

        if sys.platform.startswith("linux"):
            sys_row = QHBoxLayout()
            self.lbl_sys_kb = QLabel("Sistem Düzeni: kontrol ediliyor...")
            self.lbl_sys_kb.setObjectName("MutedText")
            btn_sys_f = QPushButton("Pardus'u Türkçe F Yap")
            btn_sys_f.setObjectName("SecondaryBtn")
            btn_sys_f.clicked.connect(lambda: self._switch_sys_layout("f"))
            btn_sys_q = QPushButton("Türkçe Q'ya Dön")
            btn_sys_q.setObjectName("SecondaryBtn")
            btn_sys_q.clicked.connect(lambda: self._switch_sys_layout("q"))
            sys_row.addWidget(self.lbl_sys_kb, 1)
            sys_row.addWidget(btn_sys_f)
            sys_row.addWidget(btn_sys_q)
            ci_lay.addLayout(sys_row)
            self._refresh_sys_layout_label()
        else:
            self.lbl_sys_kb = None

        self.chk_strict = QCheckBox("Katı Mod (Hatalı tuşta düzeltme yapılmadan ilerleme)")
        self.chk_strict.toggled.connect(self._save)
        ci_lay.addWidget(self.chk_strict)

        self.chk_sound = QCheckBox("Tuş ve Tamamlama Sesleri")
        self.chk_sound.toggled.connect(self._save)
        ci_lay.addWidget(self.chk_sound)

        self.chk_guides = QCheckBox("Ekran Klavyesi ve Parmak Rehberini Göster")
        self.chk_guides.toggled.connect(self._save)
        ci_lay.addWidget(self.chk_guides)

        row_metro = QHBoxLayout()
        row_metro.addWidget(QLabel("Metronom Hızı (Vuruş/Dk):"))
        self.spn_metro = QSpinBox()
        self.spn_metro.setRange(60, 480)
        self.spn_metro.setSingleStep(20)
        self.spn_metro.valueChanged.connect(self._save)
        row_metro.addWidget(self.spn_metro)
        row_metro.addStretch(1)
        ci_lay.addLayout(row_metro)

        row_goal = QHBoxLayout()
        row_goal.addWidget(QLabel("Günlük Çalışma Hedefi (Dakika):"))
        self.spn_goal = QSpinBox()
        self.spn_goal.setRange(5, 180)
        self.spn_goal.setSingleStep(5)
        self.spn_goal.valueChanged.connect(self._save)
        row_goal.addWidget(self.spn_goal)
        row_goal.addStretch(1)
        ci_lay.addLayout(row_goal)

        root.addWidget(card_input)

        # Görünüm ve Erişilebilirlik Kartı
        card_ui = QFrame()
        card_ui.setObjectName("Card")
        cu_lay = QVBoxLayout(card_ui)
        cu_lay.setContentsMargins(20, 16, 20, 16)
        cu_lay.setSpacing(10)

        lbl_ui = QLabel("Görünüm ve Erişilebilirlik")
        lbl_ui.setObjectName("SectionTitle")
        cu_lay.addWidget(lbl_ui)

        row_theme = QHBoxLayout()
        row_theme.addWidget(QLabel("Tema:"))
        self.cmb_theme = QComboBox()
        self.cmb_theme.addItem("Koyu Tema (Önerilen)", "dark")
        self.cmb_theme.addItem("Açık Tema", "light")
        self.cmb_theme.addItem("Yüksek Kontrast (Erişilebilirlik)", "high_contrast")
        self.cmb_theme.currentIndexChanged.connect(self._on_theme_selected)
        row_theme.addWidget(self.cmb_theme)
        row_theme.addStretch(1)
        cu_lay.addLayout(row_theme)

        row_font = QHBoxLayout()
        row_font.addWidget(QLabel("Yazım Alanı Punto:"))
        self.spn_font = QSpinBox()
        self.spn_font.setRange(16, 36)
        self.spn_font.valueChanged.connect(self._save)
        row_font.addWidget(self.spn_font)
        row_font.addStretch(1)
        cu_lay.addLayout(row_font)

        row_sp = QHBoxLayout()
        row_sp.addWidget(QLabel("Harf Aralığı (Disleksi Dostu, px):"))
        self.spn_spacing = QSpinBox()
        self.spn_spacing.setRange(0, 8)
        self.spn_spacing.valueChanged.connect(self._save)
        row_sp.addWidget(self.spn_spacing)
        row_sp.addStretch(1)
        cu_lay.addLayout(row_sp)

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
        cd_lay.setContentsMargins(20, 14, 20, 14)
        lbl_data = QLabel("Aktif profilin ders ilerlemesini, oturum geçmişini ve tuş ısı haritasını sıfırla.")
        lbl_data.setObjectName("MutedText")
        btn_reset = QPushButton("İstatistikleri Sıfırla")
        btn_reset.setObjectName("DangerBtn")
        btn_reset.clicked.connect(self._confirm_reset)
        cd_lay.addWidget(lbl_data, 1)
        cd_lay.addWidget(btn_reset)
        root.addWidget(card_data)

        root.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

    def set_store(self, store: ProgressStore) -> None:
        self.store = store
        self.load_from_store()

    def _refresh_profiles_combo(self) -> None:
        if self.profile_manager is None or self.cmb_profile is None:
            return
        self.cmb_profile.blockSignals(True)
        self.cmb_profile.clear()
        active_id = self.profile_manager.get_active_profile()["id"]
        active_idx = 0
        for idx, p in enumerate(self.profile_manager.list_profiles()):
            self.cmb_profile.addItem(p["name"], p["id"])
            if p["id"] == active_id:
                active_idx = idx
        self.cmb_profile.setCurrentIndex(active_idx)
        self.cmb_profile.blockSignals(False)

    def load_from_store(self) -> None:
        self._refresh_profiles_combo()
        widgets = (
            self.chk_virtual_f,
            self.chk_strict,
            self.chk_sound,
            self.chk_guides,
            self.cmb_theme,
            self.spn_font,
            self.spn_spacing,
            self.spn_metro,
            self.spn_goal,
            self.cmb_lesson_length,
        )
        for w in widgets:
            w.blockSignals(True)

        self.chk_virtual_f.setChecked(self.store.get_setting("virtual_f_mode", True))
        self.chk_strict.setChecked(self.store.get_setting("strict_mode", True))
        self.chk_sound.setChecked(self.store.get_setting("sound_enabled", True))
        self.chk_guides.setChecked(self.store.get_setting("show_guides", True))
        self.spn_font.setValue(int(self.store.get_setting("font_size", 22)))
        self.spn_spacing.setValue(int(self.store.get_setting("letter_spacing", 0)))
        self.spn_metro.setValue(int(self.store.get_setting("metronome_cpm", 200)))
        self.spn_goal.setValue(int(self.store.get_setting("daily_goal_minutes", 15)))

        theme = self.store.get_setting("theme", "dark")
        theme_idx = {"dark": 0, "light": 1, "high_contrast": 2}.get(str(theme), 0)
        self.cmb_theme.setCurrentIndex(theme_idx)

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
        self.store.set_setting("letter_spacing", int(self.spn_spacing.value()))
        self.store.set_setting("metronome_cpm", int(self.spn_metro.value()))
        self.store.set_setting("daily_goal_minutes", int(self.spn_goal.value()))
        self.store.set_setting("lesson_length", self.cmb_lesson_length.currentData() or "normal")
        self.settings_updated.emit()

    def _on_theme_selected(self) -> None:
        theme = self.cmb_theme.currentData() or "dark"
        self.store.set_setting("theme", theme)
        self.theme_changed.emit(theme)

    def _refresh_sys_layout_label(self) -> None:
        if self.lbl_sys_kb is None:
            return
        cur = detect_linux_layout()
        if cur == "f":
            self.lbl_sys_kb.setText("Etkin Sistem Düzeni: Türkçe F (tr f)")
        elif cur == "q":
            self.lbl_sys_kb.setText("Etkin Sistem Düzeni: Türkçe Q (Sanal F kullanabilirsiniz)")
        else:
            self.lbl_sys_kb.setText("Etkin Sistem Düzeni: algılanamadı")

    def _switch_sys_layout(self, variant: str) -> None:
        if set_linux_layout(variant):
            self._refresh_sys_layout_label()
            if variant == "f":
                self.chk_virtual_f.setChecked(False)
            else:
                self.chk_virtual_f.setChecked(True)

    def _on_profile_selected(self) -> None:
        if self.profile_manager is None or self.cmb_profile is None:
            return
        pid = self.cmb_profile.currentData()
        if pid and self.profile_manager.set_active_profile(str(pid)):
            self.profile_switched.emit(str(pid))

    def _create_profile(self) -> None:
        if self.profile_manager is None:
            return
        name, ok = QInputDialog.getText(self, "Yeni Profil", "Öğrenci / Kullanıcı Adı:")
        if ok and name.strip():
            entry = self.profile_manager.create_profile(name.strip())
            self._refresh_profiles_combo()
            self.profile_switched.emit(entry["id"])

    def _delete_profile(self) -> None:
        if self.profile_manager is None or self.cmb_profile is None:
            return
        pid = str(self.cmb_profile.currentData() or "")
        if pid == "default":
            QMessageBox.information(self, "Bilgi", "Varsayılan profil silinemez.")
            return
        ans = QMessageBox.question(
            self,
            "Profili Sil",
            f"'{self.cmb_profile.currentText()}' profili ve tüm kayıtları silinsin mi?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes and self.profile_manager.delete_profile(pid):
            self._refresh_profiles_combo()
            self.profile_switched.emit(self.profile_manager.get_active_profile()["id"])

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
