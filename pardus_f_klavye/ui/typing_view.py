"""Canlı F Klavye yazım alanı, odak kilitli tuval, KPI şeridi ve tamamlama kartı."""

from __future__ import annotations

import html
from typing import Dict, Optional

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QKeyEvent
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.curriculum import LESSONS
from pardus_f_klavye.core.engine import SessionResult, TypingSessionEngine
from pardus_f_klavye.core.layout import resolve_input
from pardus_f_klavye.core.sound import SoundManager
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
        self.setMinimumHeight(140)
        self.setMaximumHeight(210)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() in _MODIFIER_KEYS:
            event.ignore()
            return
        self.key_event_captured.emit(event)
        event.accept()


class TypingView(QWidget):
    """Ders, hız testi, Zabıt Katipliği, adaptif ve özel metin pratik ekranı."""

    session_completed = pyqtSignal(object)  # SessionResult
    request_next_lesson = pyqtSignal(str)
    settings_changed = pyqtSignal()

    def __init__(
        self,
        store: ProgressStore,
        sound: SoundManager,
        theme_name: str = "dark",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.store = store
        self.sound = sound
        self.tokens = get_tokens(theme_name)
        self.theme_name = theme_name

        self.engine: Optional[TypingSessionEngine] = None
        self._last_session_params: Dict[str, object] = {}

        self._ticker = QTimer(self)
        self._ticker.setInterval(120)
        self._ticker.timeout.connect(self._on_tick)

        self._build_ui()
        # Varsayılan olarak ilk dersi yükle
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
        root.setContentsMargins(24, 18, 24, 16)
        root.setSpacing(12)

        # Üst Başlık ve Hızlı Kontroller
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

        # Hızlı ayar hapları (NoFocus -> Boşluk tuşu butonları tetiklemez)
        self.btn_virtual_f = QPushButton("Sanal F Klavye")
        self.btn_virtual_f.setObjectName("PillToggle")
        self.btn_virtual_f.setCheckable(True)
        self.btn_virtual_f.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_virtual_f.setChecked(self.store.get_setting("virtual_f_mode", True))
        self.btn_virtual_f.toggled.connect(self._on_toggle_virtual_f)

        self.btn_sound = QPushButton("Ses")
        self.btn_sound.setObjectName("PillToggle")
        self.btn_sound.setCheckable(True)
        self.btn_sound.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_sound.setChecked(self.store.get_setting("sound_enabled", True))
        self.btn_sound.toggled.connect(self._on_toggle_sound)

        self.btn_guides = QPushButton("Klavye Rehberi")
        self.btn_guides.setObjectName("PillToggle")
        self.btn_guides.setCheckable(True)
        self.btn_guides.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_guides.setChecked(self.store.get_setting("show_guides", True))
        self.btn_guides.toggled.connect(self._on_toggle_guides)

        self.btn_restart = QPushButton("↻ Yeniden Başlat (Esc)")
        self.btn_restart.setObjectName("SecondaryBtn")
        self.btn_restart.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_restart.clicked.connect(self.restart_session)

        for btn in (self.btn_virtual_f, self.btn_sound, self.btn_guides, self.btn_restart):
            header_row.addWidget(btn)

        root.addLayout(header_row)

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

        # Tamamlama Özet Kartı (Başlangıçta gizli)
        self.summary_card = QFrame()
        self.summary_card.setObjectName("HeroCard")
        self.summary_card.setVisible(False)
        sum_layout = QVBoxLayout(self.summary_card)
        sum_layout.setContentsMargins(20, 16, 20, 16)
        sum_layout.setSpacing(10)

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

        self.btn_next = QPushButton("Sonraki Ders →")
        self.btn_next.setObjectName("PrimaryBtn")
        self.btn_next.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_next.clicked.connect(self._on_next_lesson_clicked)

        sum_actions.addWidget(self.btn_retry)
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

    def sync_settings(self) -> None:
        self.btn_virtual_f.blockSignals(True)
        self.btn_virtual_f.setChecked(self.store.get_setting("virtual_f_mode", True))
        self.btn_virtual_f.blockSignals(False)

        sound_on = self.store.get_setting("sound_enabled", True)
        self.sound.enabled = sound_on
        self.btn_sound.blockSignals(True)
        self.btn_sound.setChecked(sound_on)
        self.btn_sound.blockSignals(False)

        guides_on = self.store.get_setting("show_guides", True)
        self.btn_guides.blockSignals(True)
        self.btn_guides.setChecked(guides_on)
        self.btn_guides.blockSignals(False)
        self._apply_guides_visibility(guides_on)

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
        effective_text = text.strip()
        if mode == "lesson":
            length_pref = str(self.store.get_setting("lesson_length", "normal"))
            repeat_map = {"normal": 1, "long": 2, "marathon": 3}
            repeats = repeat_map.get(length_pref, 1)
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
        self._ticker.stop()
        self._update_kpis()
        self._update_guides()
        self._render_canvas()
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

    def _apply_guides_visibility(self, visible: bool) -> None:
        self.keyboard.setVisible(visible)
        self.hands.setVisible(visible)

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

        # Ctrl+Kısayol ise yazım olarak işleme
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

        self.keyboard.flash_key(ch, is_error=not ok)
        self.sound.play("click" if ok else "error")

        self._update_kpis()
        self._update_guides()
        self._render_canvas()

        if self.engine.finished:
            self._finish_session()

    def _on_tick(self) -> None:
        if self.engine is None or self.engine.finished:
            self._ticker.stop()
            return
        if self.engine.check_timeout():
            self._finish_session()
            return
        self._update_kpis()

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

    def _render_canvas(self) -> None:
        if self.engine is None:
            return
        t = self.tokens
        font_size = int(self.store.get_setting("font_size", 22))
        text = self.engine.text
        cursor = self.engine.cursor

        # Aktif imleç her zaman görünür kalsın diye kelime sınırından kayan pencere
        if cursor <= 75:
            win_start = 0
        else:
            raw_start = cursor - 75
            space_idx = text.rfind(" ", 0, raw_start)
            win_start = (space_idx + 1) if space_idx != -1 else raw_start
        win_end = min(len(text), cursor + 380)

        parts: list[str] = [
            f"<div style=\"font-family:'Ubuntu Mono','Cascadia Mono','Consolas','DejaVu Sans Mono',monospace;"
            f"font-size:{font_size}px;line-height:1.65;letter-spacing:0.4px;\">"
        ]

        if win_start > 0:
            parts.append(f"<span style='color:{t['text_muted']};'>… </span>")

        # Tamamlanan karakterler
        for i in range(win_start, cursor):
            ch_html = self._format_char(text[i])
            if i < len(self.engine.char_correct) and not self.engine.char_correct[i]:
                parts.append(
                    f"<span style='color:{t['danger']};background-color:{t['danger_soft']};"
                    f"text-decoration:underline;'>{ch_html}</span>"
                )
            else:
                parts.append(f"<span style='color:{t['success']};'>{ch_html}</span>")

        # Aktif imleç karakteri
        if cursor < len(text):
            cur_html = self._format_char(text[cursor], visible_space=True)
            if self.engine.has_error_at_cursor:
                bg = t["danger"]
                fg = "#FFFFFF"
            else:
                bg = t["accent"]
                fg = t["accent_text"]
            parts.append(
                f"<span id='caret' style='background-color:{bg};color:{fg};"
                f"border-radius:4px;font-weight:700;'>{cur_html}</span>"
            )

        # Kalan karakterler
        if cursor + 1 < win_end:
            rest = "".join(self._format_char(text[i]) for i in range(cursor + 1, win_end))
            parts.append(f"<span style='color:{t['text_primary']};'>{rest}</span>")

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
        if self.engine is None:
            return
        result: SessionResult = self.engine.build_result()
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
