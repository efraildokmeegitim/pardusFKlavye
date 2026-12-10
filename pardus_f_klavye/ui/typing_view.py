"""Canlı F Klavye yazım alanı: Metronom, Hayalet İmleç, Odak Modu, Sesli Dikte, İki Pencere Sınav ve PDF Belge."""

from __future__ import annotations

import html
import time
from pathlib import Path
from typing import Dict, Optional

from PyQt6.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.curriculum import LESSONS
from pardus_f_klavye.core.engine import (
    SessionResult,
    TypingSessionEngine,
    evaluate_free_text_exam,
)
from pardus_f_klavye.core.exporter import export_report_pdf
from pardus_f_klavye.core.layout import resolve_input
from pardus_f_klavye.core.sound import DictationSpeaker, SoundManager
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.ui.hands_widget import HandsWidget
from pardus_f_klavye.ui.keyboard_widget import KeyboardWidget
from pardus_f_klavye.ui.theme import get_tokens


_MODIFIER_KEYS = {
    Qt.Key.Key_Shift,
    Qt.Key.Key_Control,
    Qt.Key.Key_Alt,
    Qt.Key.Key_AltGr,
    Qt.Key.Key_Meta,
    Qt.Key.Key_CapsLock,
    Qt.Key.Key_NumLock,
    Qt.Key.Key_ScrollLock,
    Qt.Key.Key_Super_L,
    Qt.Key.Key_Super_R,
}


class TypingCanvas(QTextEdit):
    """Klavye olaylarını doğrudan yakalayan salt-okunur yazım tuvali."""

    key_event_captured = pyqtSignal(QKeyEvent)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setReadOnly(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setMinimumHeight(130)
        self.setMaximumHeight(200)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() in _MODIFIER_KEYS:
            event.ignore()
            return
        self.key_event_captured.emit(event)
        event.accept()


class TypingView(QWidget):
    """Ders, hız testi, Zabıt Katipliği, adaptif, dikte ve iki pencere pratik ekranı."""

    session_completed = pyqtSignal(object)  # SessionResult
    request_next_lesson = pyqtSignal(str)
    settings_changed = pyqtSignal()

    def __init__(
        self,
        store: ProgressStore,
        sound: SoundManager,
        theme_name: str = "dark",
        profile_name: str = "Varsayılan Öğrenci",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.store = store
        self.sound = sound
        self.tokens = get_tokens(theme_name)
        self.theme_name = theme_name
        self.profile_name = profile_name

        self.engine: Optional[TypingSessionEngine] = None
        self._last_session_params: Dict[str, object] = {}
        self._last_result: Optional[SessionResult] = None
        self._ghost_wpm: float = 0.0
        self._two_pane_started_at: Optional[float] = None
        self._two_pane_limit_sec: Optional[int] = None
        self._speaker = DictationSpeaker()

        self._ticker = QTimer(self)
        self._ticker.setInterval(120)
        self._ticker.timeout.connect(self._on_tick)

        self._metronome_timer = QTimer(self)
        self._metronome_timer.timeout.connect(self._on_metronome_tick)

        self._build_ui()
        first = LESSONS[0]
        self.start_session(
            text=first.text,
            mode="lesson",
            lesson_id=first.id,
            title=f"Ders {first.number}: {first.title}",
            target_wpm=first.target_wpm,
            target_accuracy=first.target_accuracy,
        )

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 14)
        root.setSpacing(10)

        # Üst Başlık ve Yeniden Başlat
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.lbl_title = QLabel("Pratik Alanı")
        self.lbl_title.setObjectName("PageTitle")
        self.lbl_subtitle = QLabel("Odaklanın ve parmak rehberini izleyerek yazmaya başlayın.")
        self.lbl_subtitle.setObjectName("MutedText")
        title_col.addWidget(self.lbl_title)
        title_col.addWidget(self.lbl_subtitle)
        header_row.addLayout(title_col, 1)

        self.btn_restart = QPushButton("↻ Yeniden Başlat (Esc)")
        self.btn_restart.setObjectName("SecondaryBtn")
        self.btn_restart.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_restart.clicked.connect(self.restart_session)
        header_row.addWidget(self.btn_restart)
        root.addLayout(header_row)

        # Hızlı Kontrol Hapları (NoFocus -> Boşluk tuşu butonları tetiklemez)
        pills_row = QHBoxLayout()
        pills_row.setSpacing(6)

        self.btn_virtual_f = self._make_pill("Sanal F", self.store.get_setting("virtual_f_mode", True), self._on_toggle_virtual_f)
        self.btn_sound = self._make_pill("Ses", self.store.get_setting("sound_enabled", True), self._on_toggle_sound)
        self.btn_guides = self._make_pill("Klavye Rehberi", self.store.get_setting("show_guides", True), self._on_toggle_guides)
        self.btn_metronome = self._make_pill("⏱ Metronom", False, self._on_toggle_metronome)
        self.btn_ghost = self._make_pill("👻 Hayalet", self.store.get_setting("ghost_enabled", False), self._on_toggle_ghost)
        self.btn_focus = self._make_pill("🎯 Odak", self.store.get_setting("focus_line", False), self._on_toggle_focus)
        self.btn_two_pane = self._make_pill("📄 İki Pencere", False, self._on_toggle_two_pane)

        self.btn_dictate = QPushButton("🔊 Dikte")
        self.btn_dictate.setObjectName("PillToggle")
        self.btn_dictate.setCheckable(True)
        self.btn_dictate.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_dictate.toggled.connect(self._on_toggle_dictate)

        for btn in (
            self.btn_virtual_f,
            self.btn_sound,
            self.btn_guides,
            self.btn_metronome,
            self.btn_ghost,
            self.btn_focus,
            self.btn_dictate,
            self.btn_two_pane,
        ):
            pills_row.addWidget(btn)
        pills_row.addStretch(1)
        root.addLayout(pills_row)

        # Canlı KPI Şeridi
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)
        self.kpi_wpm = self._make_kpi_tile("NET KDK", "0")
        self.kpi_acc = self._make_kpi_tile("DOĞRULUK", "%100")
        self.kpi_cpm = self._make_kpi_tile("VURUŞ / DK", "0")
        self.kpi_time = self._make_kpi_tile("SÜRE", "00:00")
        self.kpi_streak = self._make_kpi_tile("SERİ", "0")
        for tile, _ in (self.kpi_wpm, self.kpi_acc, self.kpi_cpm, self.kpi_time, self.kpi_streak):
            kpi_row.addWidget(tile, 1)
        root.addLayout(kpi_row)

        # İlerleme Çubuğu
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(6)
        root.addWidget(self.progress_bar)

        # Yazım Tuvali
        self.canvas = TypingCanvas()
        self.canvas.key_event_captured.connect(self._on_key_event)
        root.addWidget(self.canvas)

        # İki Pencere (Kağıttan/Ekrandan Bakarak Yazma) Alanı
        self.two_pane_box = QFrame()
        self.two_pane_box.setVisible(False)
        tp_lay = QVBoxLayout(self.two_pane_box)
        tp_lay.setContentsMargins(0, 0, 0, 0)
        tp_lay.setSpacing(6)

        self.two_pane_input = QPlainTextEdit()
        self.two_pane_input.setPlaceholderText("Yukarıdaki metni buraya serbestçe yazın (Sanal F Klavye aktifse otomatik dönüşür)...")
        self.two_pane_input.setMinimumHeight(110)
        self.two_pane_input.setMaximumHeight(140)
        self.two_pane_input.installEventFilter(self)
        self.two_pane_input.textChanged.connect(self._on_two_pane_text_changed)
        tp_lay.addWidget(self.two_pane_input)

        tp_btn_row = QHBoxLayout()
        self.btn_two_pane_finish = QPushButton("✓ Sınavı Bitir ve Değerlendir")
        self.btn_two_pane_finish.setObjectName("PrimaryBtn")
        self.btn_two_pane_finish.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_two_pane_finish.clicked.connect(self._finish_two_pane)
        tp_btn_row.addWidget(self.btn_two_pane_finish)
        tp_btn_row.addStretch(1)
        tp_lay.addLayout(tp_btn_row)
        root.addWidget(self.two_pane_box)

        # Tamamlama Özet Kartı
        self.summary_card = QFrame()
        self.summary_card.setObjectName("HeroCard")
        self.summary_card.setVisible(False)
        sum_layout = QVBoxLayout(self.summary_card)
        sum_layout.setContentsMargins(20, 14, 20, 14)
        sum_layout.setSpacing(8)

        self.lbl_summary_title = QLabel("Tebrikler!")
        self.lbl_summary_title.setObjectName("SectionTitle")
        self.lbl_summary_body = QLabel("")
        self.lbl_summary_body.setWordWrap(True)
        sum_layout.addWidget(self.lbl_summary_title)
        sum_layout.addWidget(self.lbl_summary_body)

        sum_actions = QHBoxLayout()
        self.btn_retry = QPushButton("Tekrar Dene")
        self.btn_retry.setObjectName("SecondaryBtn")
        self.btn_retry.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_retry.clicked.connect(self.restart_session)

        self.btn_export_pdf = QPushButton("📄 PDF Sonuç Belgesi")
        self.btn_export_pdf.setObjectName("SecondaryBtn")
        self.btn_export_pdf.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_export_pdf.clicked.connect(self._export_last_pdf)

        self.btn_next = QPushButton("Sonraki Ders →")
        self.btn_next.setObjectName("PrimaryBtn")
        self.btn_next.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_next.clicked.connect(self._on_next_lesson_clicked)

        sum_actions.addWidget(self.btn_retry)
        sum_actions.addWidget(self.btn_export_pdf)
        sum_actions.addWidget(self.btn_next)
        sum_actions.addStretch(1)
        sum_layout.addLayout(sum_actions)
        root.addWidget(self.summary_card)

        # Sanal F Klavye & Parmak Rehberi
        self.keyboard = KeyboardWidget(mode="training", theme_name=self.theme_name)
        self.hands = HandsWidget(theme_name=self.theme_name)
        root.addWidget(self.keyboard)
        root.addWidget(self.hands)

        self._apply_guides_visibility(self.btn_guides.isChecked())

    def _make_pill(self, label: str, checked: bool, handler) -> QPushButton:
        btn = QPushButton(label)
        btn.setObjectName("PillToggle")
        btn.setCheckable(True)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setChecked(bool(checked))
        btn.toggled.connect(handler)
        return btn

    def _make_kpi_tile(self, label: str, initial: str) -> tuple[QFrame, QLabel]:
        frame = QFrame()
        frame.setObjectName("KpiTile")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(2)
        lbl_top = QLabel(label)
        lbl_top.setObjectName("KpiLabel")
        lbl_val = QLabel(initial)
        lbl_val.setObjectName("KpiValue")
        lay.addWidget(lbl_top)
        lay.addWidget(lbl_val)
        return frame, lbl_val

    def set_theme(self, theme_name: str) -> None:
        self.theme_name = theme_name
        self.tokens = get_tokens(theme_name)
        self.keyboard.set_theme(theme_name)
        self.hands.set_theme(theme_name)
        self._render_canvas()

    def set_store(self, store: ProgressStore, profile_name: str) -> None:
        self.store = store
        self.profile_name = profile_name
        self.sync_settings()
        self.restart_session()

    def sync_settings(self) -> None:
        for btn, key, default in (
            (self.btn_virtual_f, "virtual_f_mode", True),
            (self.btn_sound, "sound_enabled", True),
            (self.btn_guides, "show_guides", True),
            (self.btn_ghost, "ghost_enabled", False),
            (self.btn_focus, "focus_line", False),
        ):
            btn.blockSignals(True)
            btn.setChecked(bool(self.store.get_setting(key, default)))
            btn.blockSignals(False)

        self.sound.enabled = self.btn_sound.isChecked()
        self._apply_guides_visibility(self.btn_guides.isChecked())
        if self.engine is not None:
            self.engine.strict_mode = self.store.get_setting("strict_mode", True)
        self._render_canvas()

    def start_session(
        self,
        text: str,
        mode: str = "lesson",
        lesson_id: Optional[str] = None,
        title: str = "Pratik",
        subtitle: str = "",
        time_limit_sec: Optional[int] = None,
        target_wpm: int = 20,
        target_accuracy: float = 92.0,
    ) -> None:
        self._speaker.stop()
        self.btn_dictate.blockSignals(True)
        self.btn_dictate.setChecked(False)
        self.btn_dictate.blockSignals(False)
        self._metronome_timer.stop()

        self._last_session_params = {
            "text": text,
            "mode": mode,
            "lesson_id": lesson_id,
            "title": title,
            "subtitle": subtitle,
            "time_limit_sec": time_limit_sec,
            "target_wpm": target_wpm,
            "target_accuracy": target_accuracy,
        }
        self._last_result = None
        self._two_pane_started_at = None
        self._two_pane_limit_sec = time_limit_sec

        effective_text = text.strip()
        if mode == "lesson":
            length_pref = str(self.store.get_setting("lesson_length", "normal"))
            repeats = {"normal": 1, "long": 2, "marathon": 3}.get(length_pref, 1)
            if repeats > 1:
                effective_text = " ".join([effective_text] * repeats)

        strict = self.store.get_setting("strict_mode", True)
        self.engine = TypingSessionEngine(
            text=effective_text,
            mode=mode,
            lesson_id=lesson_id,
            title=title,
            time_limit_sec=time_limit_sec,
            strict_mode=strict,
            target_wpm=target_wpm,
            target_accuracy=target_accuracy,
        )

        # Hayalet imleç için kişisel rekor KDK
        self._ghost_wpm = 0.0
        if lesson_id:
            best = self.store.get_lesson_best_scores().get(lesson_id)
            if best:
                self._ghost_wpm = float(best.get("best_wpm", 0.0))
        if self._ghost_wpm <= 0.0:
            self._ghost_wpm = max(25.0, float(self.store.get_summary_stats().get("avg_wpm", 0.0)))

        self.lbl_title.setText(title)
        if subtitle:
            self.lbl_subtitle.setText(subtitle)
        elif mode == "zabit_exam":
            self.lbl_subtitle.setText("Zabıt Katipliği 3 Dakika Sınavı — Hedef: En az 90 Net Kelime")
        elif time_limit_sec:
            self.lbl_subtitle.setText(f"{time_limit_sec // 60} dakikalık hız testi — İlk tuşla süre başlar")
        else:
            self.lbl_subtitle.setText(f"Hedef: {target_wpm} KDK • %{target_accuracy:.0f} Doğruluk")

        self.summary_card.setVisible(False)
        self.two_pane_input.blockSignals(True)
        self.two_pane_input.clear()
        self.two_pane_input.blockSignals(False)
        self._ticker.stop()
        self._update_kpis()
        self._update_guides()
        self._render_canvas()

        if self.btn_two_pane.isChecked():
            self.two_pane_input.setFocus()
        else:
            self.canvas.setFocus()

    def restart_session(self) -> None:
        if self._last_session_params:
            self.start_session(**self._last_session_params)  # type: ignore[arg-type]

    def _on_toggle_virtual_f(self, checked: bool) -> None:
        self.store.set_setting("virtual_f_mode", checked)
        self.settings_changed.emit()
        self.canvas.setFocus()

    def _on_toggle_sound(self, checked: bool) -> None:
        self.sound.enabled = checked
        self.store.set_setting("sound_enabled", checked)
        self.settings_changed.emit()
        self.canvas.setFocus()

    def _on_toggle_guides(self, checked: bool) -> None:
        self.store.set_setting("show_guides", checked)
        self._apply_guides_visibility(checked)
        self.settings_changed.emit()
        self.canvas.setFocus()

    def _on_toggle_metronome(self, checked: bool) -> None:
        if checked and self.engine and self.engine.is_started and not self.engine.finished:
            self._start_metronome()
        elif not checked:
            self._metronome_timer.stop()
        self.canvas.setFocus()

    def _start_metronome(self) -> None:
        cpm = max(60, min(480, int(self.store.get_setting("metronome_cpm", 200))))
        self._metronome_timer.start(int(60000 / cpm))

    def _on_metronome_tick(self) -> None:
        if self.engine is None or self.engine.finished or not self.btn_metronome.isChecked():
            self._metronome_timer.stop()
            return
        self.sound.play("metronome")

    def _on_toggle_ghost(self, checked: bool) -> None:
        self.store.set_setting("ghost_enabled", checked)
        self._render_canvas()
        self.canvas.setFocus()

    def _on_toggle_focus(self, checked: bool) -> None:
        self.store.set_setting("focus_line", checked)
        self._render_canvas()
        self.canvas.setFocus()

    def _on_toggle_dictate(self, checked: bool) -> None:
        if checked:
            if not DictationSpeaker.is_available():
                QMessageBox.information(
                    self,
                    "Sesli Dikte",
                    "Sistemde Türkçe konuşma motoru (spd-say / espeak-ng) bulunamadı.",
                )
                self.btn_dictate.setChecked(False)
                return
            if self.engine:
                self._speaker.speak(self.engine.text)
        else:
            self._speaker.stop()
        self.canvas.setFocus()

    def _on_toggle_two_pane(self, checked: bool) -> None:
        self.two_pane_box.setVisible(checked)
        self._apply_guides_visibility(self.btn_guides.isChecked() and not checked)
        if checked:
            self.two_pane_input.setFocus()
        else:
            self.canvas.setFocus()
        self._render_canvas()

    def _apply_guides_visibility(self, visible: bool) -> None:
        show = visible and not self.btn_two_pane.isChecked()
        self.keyboard.setVisible(show)
        self.hands.setVisible(show)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if obj is self.two_pane_input and event.type() == QEvent.Type.KeyPress:
            if isinstance(event, QKeyEvent):
                if event.key() == Qt.Key.Key_Escape:
                    self.restart_session()
                    return True
                if self.btn_virtual_f.isChecked() and event.key() not in _MODIFIER_KEYS:
                    if event.key() in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete, Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
                        return False
                    mods = event.modifiers()
                    if mods & Qt.KeyboardModifier.ControlModifier and not (mods & Qt.KeyboardModifier.AltModifier):
                        return False
                    shift_pressed = bool(mods & Qt.KeyboardModifier.ShiftModifier)
                    altgr_pressed = bool(mods & Qt.KeyboardModifier.GroupSwitchModifier) or (
                        bool(mods & Qt.KeyboardModifier.AltModifier) and bool(mods & Qt.KeyboardModifier.ControlModifier)
                    )
                    ch = resolve_input(
                        scancode=event.nativeScanCode(),
                        text=event.text(),
                        shift_pressed=shift_pressed,
                        altgr_pressed=altgr_pressed,
                        virtual_f_mode=True,
                    )
                    if ch:
                        self.two_pane_input.insertPlainText(ch)
                        self.sound.play("click")
                        return True
        return super().eventFilter(obj, event)

    def _on_two_pane_text_changed(self) -> None:
        if not self.btn_two_pane.isChecked() or self.engine is None or self.engine.finished:
            return
        if self._two_pane_started_at is None and self.two_pane_input.toPlainText():
            self._two_pane_started_at = time.monotonic()
            self._ticker.start()
            if self.btn_metronome.isChecked():
                self._start_metronome()

    def _finish_two_pane(self) -> None:
        if self.engine is None or self.engine.finished:
            return
        self._ticker.stop()
        self._metronome_timer.stop()
        self._speaker.stop()
        self.engine.finished = True
        elapsed = (
            time.monotonic() - self._two_pane_started_at
            if self._two_pane_started_at is not None
            else 1.0
        )
        typed = self.two_pane_input.toPlainText()
        result = evaluate_free_text_exam(
            reference_text=self.engine.text,
            typed_text=typed,
            duration_sec=elapsed,
            title=self.engine.title or "İki Pencere Sınavı",
        )
        self._last_result = result
        self.store.record_session(result)
        self.sound.play("finish")
        self._show_summary(result)
        self.session_completed.emit(result)

    def _on_key_event(self, event: QKeyEvent) -> None:
        if self.engine is None:
            return
        if event.key() == Qt.Key.Key_Escape:
            self.restart_session()
            return
        if self.engine.finished:
            return

        if event.key() == Qt.Key.Key_Backspace:
            if self.engine.process_backspace():
                self._render_canvas()
                self._update_kpis()
            return

        mods = event.modifiers()
        shift_pressed = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        altgr_pressed = bool(mods & Qt.KeyboardModifier.GroupSwitchModifier) or (
            bool(mods & Qt.KeyboardModifier.AltModifier)
            and bool(mods & Qt.KeyboardModifier.ControlModifier)
        )
        if (mods & Qt.KeyboardModifier.ControlModifier) and not altgr_pressed:
            return

        virtual_f = self.btn_virtual_f.isChecked()
        ch = resolve_input(
            scancode=event.nativeScanCode(),
            text=event.text(),
            shift_pressed=shift_pressed,
            altgr_pressed=altgr_pressed,
            virtual_f_mode=virtual_f,
        )
        if not ch:
            return

        was_started = self.engine.is_started
        ok = self.engine.process_char(ch)
        if not was_started and self.engine.is_started:
            self._ticker.start()
            if self.btn_metronome.isChecked():
                self._start_metronome()

        self.keyboard.flash_key(ch, is_error=not ok)
        self.sound.play("click" if ok else "error")

        self._update_kpis()
        self._update_guides()
        self._render_canvas()

        if self.engine.finished:
            self._finish_session()

    def _on_tick(self) -> None:
        if self.btn_two_pane.isChecked():
            if self._two_pane_started_at is not None and self.engine and not self.engine.finished:
                elapsed = time.monotonic() - self._two_pane_started_at
                if self._two_pane_limit_sec is not None and elapsed >= self._two_pane_limit_sec:
                    self._finish_two_pane()
                    return
                secs = int(max(0.0, self._two_pane_limit_sec - elapsed)) if self._two_pane_limit_sec else int(elapsed)
                mins, s = divmod(secs, 60)
                self.kpi_time[1].setText(f"{mins:02d}:{s:02d}")
                typed_len = len(self.two_pane_input.toPlainText())
                wpm_est = ((typed_len / 5.0) / max(0.05, elapsed / 60.0))
                self.kpi_wpm[1].setText(f"{wpm_est:.0f}")
            return

        if self.engine is None or self.engine.finished:
            self._ticker.stop()
            return
        if self.engine.check_timeout():
            self._finish_session()
            return
        self._update_kpis()
        if self.btn_ghost.isChecked():
            self._render_canvas()

    def _update_kpis(self) -> None:
        if self.engine is None:
            return
        self.kpi_wpm[1].setText(f"{self.engine.net_wpm():.0f}")
        self.kpi_acc[1].setText(f"%{self.engine.accuracy():.1f}")
        self.kpi_cpm[1].setText(f"{self.engine.cpm():.0f}")
        self.kpi_streak[1].setText(str(self.engine.streak))

        rem = self.engine.remaining_seconds()
        secs = int(rem if rem is not None else self.engine.elapsed_seconds())
        mins, s = divmod(secs, 60)
        self.kpi_time[1].setText(f"{mins:02d}:{s:02d}")
        self.progress_bar.setValue(int(self.engine.progress_ratio() * 1000))

    def _update_guides(self) -> None:
        if self.engine is None:
            return
        target = self.engine.expected_char
        self.keyboard.set_target_char(target)
        self.hands.set_target_char(target)

    def _ghost_index(self) -> Optional[int]:
        if not self.btn_ghost.isChecked() or self.engine is None or not self.engine.is_started:
            return None
        elapsed_min = self.engine.elapsed_seconds() / 60.0
        idx = int(self._ghost_wpm * 5.0 * elapsed_min)
        if 0 <= idx < len(self.engine.text):
            return idx
        return None

    def _render_canvas(self) -> None:
        if self.engine is None:
            return
        t = self.tokens
        font_size = int(self.store.get_setting("font_size", 22))
        letter_sp = float(self.store.get_setting("letter_spacing", 0))
        text = self.engine.text
        cursor = self.engine.cursor

        if self.btn_two_pane.isChecked():
            parts = [
                f"<div style=\"font-family:'Ubuntu Mono','Cascadia Mono','Consolas','DejaVu Sans Mono',monospace;"
                f"font-size:{max(16, font_size - 2)}px;line-height:1.6;letter-spacing:{letter_sp}px;\">"
                f"<span style='color:{t['text_primary']};'>{html.escape(text[:900])}</span>"
                "</div>"
            ]
            self.canvas.setHtml("".join(parts))
            return

        if cursor <= 75:
            win_start = 0
        else:
            raw_start = cursor - 75
            space_idx = text.rfind(" ", 0, raw_start)
            win_start = (space_idx + 1) if space_idx != -1 else raw_start
        win_end = min(len(text), cursor + 380)

        ghost_idx = self._ghost_index()
        focus_on = self.btn_focus.isChecked()

        parts: list[str] = [
            f"<div style=\"font-family:'Ubuntu Mono','Cascadia Mono','Consolas','DejaVu Sans Mono',monospace;"
            f"font-size:{font_size}px;line-height:1.65;letter-spacing:{letter_sp}px;\">"
        ]

        if win_start > 0:
            parts.append(f"<span style='color:{t['text_muted']};'>… </span>")

        for i in range(win_start, win_end):
            ch_html = self._format_char(text[i], visible_space=(i == cursor))
            if i < cursor:
                if i < len(self.engine.char_correct) and not self.engine.char_correct[i]:
                    parts.append(
                        f"<span style='color:{t['danger']};background-color:{t['danger_soft']};"
                        f"text-decoration:underline;'>{ch_html}</span>"
                    )
                else:
                    col = t["text_muted"] if (focus_on and i < cursor - 18) else t["success"]
                    parts.append(f"<span style='color:{col};'>{ch_html}</span>")
            elif i == cursor:
                bg = t["danger"] if self.engine.has_error_at_cursor else t["accent"]
                fg = "#FFFFFF" if self.engine.has_error_at_cursor else t["accent_text"]
                parts.append(
                    f"<span style='background-color:{bg};color:{fg};border-radius:4px;font-weight:700;'>{ch_html}</span>"
                )
            elif ghost_idx is not None and i == ghost_idx:
                parts.append(
                    f"<span style='background-color:{t['amber_soft']};color:{t['amber']};"
                    f"border-bottom:2px solid {t['amber']};'>{ch_html}</span>"
                )
            else:
                col = t["text_muted"] if (focus_on and i > cursor + 32) else t["text_primary"]
                parts.append(f"<span style='color:{col};'>{ch_html}</span>")

        if win_end < len(text):
            parts.append(f"<span style='color:{t['text_muted']};'> …</span>")

        parts.append("</div>")
        self.canvas.setHtml("".join(parts))

    @staticmethod
    def _format_char(ch: str, visible_space: bool = False) -> str:
        if ch == " ":
            return "␣" if visible_space else " "
        if ch == "\n":
            return "↵<br/>"
        return html.escape(ch)

    def _finish_session(self) -> None:
        self._ticker.stop()
        self._metronome_timer.stop()
        self._speaker.stop()
        if self.engine is None:
            return
        result: SessionResult = self.engine.build_result()
        self._last_result = result
        self.store.record_session(result)
        self.sound.play("finish")
        self._show_summary(result)
        self.session_completed.emit(result)

    def _show_summary(self, result: SessionResult) -> None:
        stars_txt = "★" * result.stars + "☆" * (3 - result.stars)
        if result.mode == "zabit_exam":
            status = "GEÇTİ (90+ Net Barajı Sağlandı)" if result.passed else "BARAJ ALTINDA (Hedef: 90 Net Kelime)"
            self.lbl_summary_title.setText(f"Zabıt Katipliği Sonucu: {status}")
            self.lbl_summary_body.setText(
                f"Doğru Kelime: {result.zabit_correct_words}  •  Yanlış Kelime: {result.zabit_wrong_words}  •  "
                f"Net Kelime: {result.zabit_net_words}\n"
                f"Net Hız: {result.net_wpm:.1f} KDK  •  Doğruluk: %{result.accuracy:.1f}  •  "
                f"En Uzun Seri: {result.max_streak}"
            )
            self.btn_next.setVisible(False)
        else:
            badge = "Başarılı" if result.passed else "Geliştirilebilir"
            self.lbl_summary_title.setText(f"{badge}  {stars_txt}")
            self.lbl_summary_body.setText(
                f"Net Hız: {result.net_wpm:.1f} KDK (Brüt {result.gross_wpm:.1f})  •  "
                f"Doğruluk: %{result.accuracy:.1f}  •  Hata: {result.errors}  •  "
                f"En Uzun Seri: {result.max_streak}"
            )
            has_next = bool(result.lesson_id and self._find_next_lesson_id(result.lesson_id))
            self.btn_next.setVisible(has_next)
        self.summary_card.setVisible(True)

    def _export_last_pdf(self) -> None:
        default_name = str(Path.home() / "pardus-f-klavye-sonuc.pdf")
        out_path, _ = QFileDialog.getSaveFileName(
            self, "PDF Sonuç Belgesi Kaydet", default_name, "PDF Dosyası (*.pdf)"
        )
        if not out_path:
            return
        try:
            export_report_pdf(self.store, self.profile_name, out_path, last_result=self._last_result)
            QMessageBox.information(self, "PDF Kaydedildi", f"Sonuç belgesi kaydedildi:\n{out_path}")
        except Exception as exc:
            QMessageBox.warning(self, "Hata", f"PDF oluşturulamadı: {exc}")

    @staticmethod
    def _find_next_lesson_id(current_id: str) -> Optional[str]:
        for idx, lesson in enumerate(LESSONS):
            if lesson.id == current_id and idx + 1 < len(LESSONS):
                return LESSONS[idx + 1].id
        return None

    def _on_next_lesson_clicked(self) -> None:
        if self.engine and self.engine.lesson_id:
            nxt = self._find_next_lesson_id(self.engine.lesson_id)
            if nxt:
                self.request_next_lesson.emit(nxt)
