"""Kelime Yağmuru: Türkçe F Klavye refleks ve hız oyunu."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List, Optional

from PyQt6.QtCore import QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QKeyEvent, QPainter, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.curriculum import _TR_WORD_BANK
from pardus_f_klavye.core.layout import resolve_input
from pardus_f_klavye.core.sound import SoundManager
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.ui.theme import get_tokens


@dataclass
class FallingWord:
    text: str
    x: float
    y: float
    speed: float
    typed_len: int = 0


class GameArena(QWidget):
    """Kelime Yağmuru oyun alanı (QPainter)."""

    state_changed = pyqtSignal()

    def __init__(self, store: ProgressStore, sound: SoundManager, theme_name: str = "dark", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.store = store
        self.sound = sound
        self.tokens = get_tokens(theme_name)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumHeight(420)

        self.words: List[FallingWord] = []
        self.active_word: Optional[FallingWord] = None
        self.score: int = 0
        self.combo: int = 0
        self.lives: int = 3
        self.level: int = 1
        self.running: bool = False
        self.game_over: bool = False

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(33)
        self._tick_timer.timeout.connect(self._on_tick)

        self._spawn_timer = QTimer(self)
        self._spawn_timer.timeout.connect(self._spawn_word)

    def set_theme(self, theme_name: str) -> None:
        self.tokens = get_tokens(theme_name)
        self.update()

    def start_game(self) -> None:
        self.words.clear()
        self.active_word = None
        self.score = 0
        self.combo = 0
        self.lives = 3
        self.level = 1
        self.running = True
        self.game_over = False
        self._spawn_word()
        self._tick_timer.start()
        self._spawn_timer.start(2100)
        self.setFocus()
        self.state_changed.emit()
        self.update()

    def stop_game(self) -> None:
        self.running = False
        self._tick_timer.stop()
        self._spawn_timer.stop()
        self.update()

    def _pick_word(self) -> str:
        weak = {w["key"] for w in self.store.get_weak_keys(limit=5)}
        if weak and random.random() < 0.55:
            candidates = [w for w in _TR_WORD_BANK if 3 <= len(w) <= 8 and any(c in weak for c in w)]
            if candidates:
                return random.choice(candidates)
        pool = [w for w in _TR_WORD_BANK if 3 <= len(w) <= 9]
        return random.choice(pool or _TR_WORD_BANK)

    def _spawn_word(self) -> None:
        if not self.running:
            return
        txt = self._pick_word()
        w = max(300, self.width())
        x = float(random.randint(36, max(60, w - 160)))
        speed = 0.85 + (self.level - 1) * 0.28 + random.uniform(0.0, 0.3)
        self.words.append(FallingWord(text=txt, x=x, y=18.0, speed=speed))

    def _on_tick(self) -> None:
        if not self.running:
            return
        limit_y = max(200.0, float(self.height() - 28))
        escaped: List[FallingWord] = []
        for fw in self.words:
            fw.y += fw.speed
            if fw.y >= limit_y:
                escaped.append(fw)

        if escaped:
            for fw in escaped:
                self.words.remove(fw)
                if fw is self.active_word:
                    self.active_word = None
                self.lives -= 1
                self.combo = 0
            self.sound.play("error")
            if self.lives <= 0:
                self._end_game()
            self.state_changed.emit()
        self.update()

    def _end_game(self) -> None:
        self.running = False
        self.game_over = True
        self._tick_timer.stop()
        self._spawn_timer.stop()
        prev_best = int(self.store.get_setting("game_high_score", 0))
        if self.score > prev_best:
            self.store.set_setting("game_high_score", self.score)
        self.sound.play("finish")
        self.state_changed.emit()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if not self.running:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.start_game()
                return
            super().keyPressEvent(event)
            return

        mods = event.modifiers()
        shift_pressed = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        altgr_pressed = bool(mods & Qt.KeyboardModifier.GroupSwitchModifier) or (
            bool(mods & Qt.KeyboardModifier.AltModifier)
            and bool(mods & Qt.KeyboardModifier.ControlModifier)
        )
        virtual_f = self.store.get_setting("virtual_f_mode", True)
        ch = resolve_input(
            scancode=event.nativeScanCode(),
            text=event.text(),
            shift_pressed=shift_pressed,
            altgr_pressed=altgr_pressed,
            virtual_f_mode=virtual_f,
        )
        if not ch or ch.isspace():
            return

        if self.active_word is None:
            # Yeni kelime kilitle (en aşağıdakini seç)
            matches = [w for w in self.words if w.text.startswith(ch)]
            if matches:
                matches.sort(key=lambda w: w.y, reverse=True)
                self.active_word = matches[0]
                self.active_word.typed_len = 1
                self.sound.play("click")
                self._check_word_completed()
            else:
                self.combo = 0
                self.sound.play("error")
        else:
            expected = self.active_word.text[self.active_word.typed_len]
            if ch == expected:
                self.active_word.typed_len += 1
                self.sound.play("click")
                self._check_word_completed()
            else:
                self.combo = 0
                self.sound.play("error")

        self.state_changed.emit()
        self.update()

    def _check_word_completed(self) -> None:
        if self.active_word is None:
            return
        if self.active_word.typed_len >= len(self.active_word.text):
            self.combo += 1
            self.score += 10 + min(20, self.combo * 2)
            self.words.remove(self.active_word)
            self.active_word = None
            new_level = 1 + self.score // 120
            if new_level != self.level:
                self.level = new_level
                self._spawn_timer.setInterval(max(850, 2100 - (self.level - 1) * 180))

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self.tokens
        w, h = self.width(), self.height()

        painter.setPen(QPen(QColor(t["border"]), 1.2))
        painter.setBrush(QColor(t["bg_surface"]))
        painter.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 14, 14)

        # Tehlike çizgisi
        painter.setPen(QPen(QColor(t["danger"]), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(16, h - 26, w - 16, h - 26)

        if not self.running:
            painter.setPen(QColor(t["text_primary"]))
            painter.setFont(QFont("Ubuntu", 18, QFont.Weight.Bold))
            msg = (
                f"Oyun Bitti! Skorunuz: {self.score}"
                if self.game_over
                else "Kelime Yağmuru — Başlamak için 'Oyunu Başlat'a basın"
            )
            painter.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, msg)
            return

        font = QFont("Ubuntu Mono", 15, QFont.Weight.Bold)
        painter.setFont(font)
        fm = painter.fontMetrics()

        for fw in self.words:
            tw = fm.horizontalAdvance(fw.text) + 22
            th = 32.0
            rect = QRectF(fw.x, fw.y, tw, th)
            is_act = fw is self.active_word
            border = QColor(t["accent"] if is_act else t["border_strong"])
            fill = QColor(t["accent_soft"] if is_act else t["bg_elevated"])
            painter.setPen(QPen(border, 2.0 if is_act else 1.2))
            painter.setBrush(fill)
            painter.drawRoundedRect(rect, 8, 8)

            done_txt = fw.text[: fw.typed_len]
            rem_txt = fw.text[fw.typed_len :]
            x_cursor = rect.left() + 11
            if done_txt:
                painter.setPen(QColor(t["success"]))
                painter.drawText(QRectF(x_cursor, rect.top(), tw, th), Qt.AlignmentFlag.AlignVCenter, done_txt)
                x_cursor += fm.horizontalAdvance(done_txt)
            painter.setPen(QColor(t["text_primary"]))
            painter.drawText(QRectF(x_cursor, rect.top(), tw, th), Qt.AlignmentFlag.AlignVCenter, rem_txt)


class GameView(QWidget):
    """Kelime Yağmuru oyun ekranı (KPI şeridi + Oyun Alanı)."""

    def __init__(self, store: ProgressStore, sound: SoundManager, theme_name: str = "dark", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.store = store
        self.sound = sound
        self.theme_name = theme_name
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(12)

        hdr = QHBoxLayout()
        col = QVBoxLayout()
        title = QLabel("Kelime Yağmuru (Refleks Oyunu)")
        title.setObjectName("PageTitle")
        sub = QLabel("Düşen Türkçe kelimeleri yere değmeden F klavye ile yazın; zayıf tuşlarınız önceliklendirilir.")
        sub.setObjectName("MutedText")
        col.addWidget(title)
        col.addWidget(sub)
        hdr.addLayout(col, 1)

        self.btn_start = QPushButton("▶ Oyunu Başlat")
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_start.clicked.connect(self._toggle_game)
        hdr.addWidget(self.btn_start)
        root.addLayout(hdr)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)
        self.lbl_score = self._tile(kpi_row, "SKOR", "0")
        self.lbl_combo = self._tile(kpi_row, "SERİ", "0x")
        self.lbl_level = self._tile(kpi_row, "SEVİYE", "1")
        self.lbl_lives = self._tile(kpi_row, "CAN", "♥♥♥")
        self.lbl_best = self._tile(kpi_row, "REKOR", str(self.store.get_setting("game_high_score", 0)))
        root.addLayout(kpi_row)

        self.arena = GameArena(self.store, self.sound, theme_name=self.theme_name)
        self.arena.state_changed.connect(self._sync_kpis)
        root.addWidget(self.arena, 1)

    def _tile(self, row: QHBoxLayout, label: str, initial: str) -> QLabel:
        frame = QFrame()
        frame.setObjectName("KpiTile")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(12, 8, 12, 8)
        l_top = QLabel(label)
        l_top.setObjectName("KpiLabel")
        l_val = QLabel(initial)
        l_val.setObjectName("KpiValue")
        lay.addWidget(l_top)
        lay.addWidget(l_val)
        row.addWidget(frame, 1)
        return l_val

    def _toggle_game(self) -> None:
        if self.arena.running:
            self.arena.stop_game()
            self.btn_start.setText("▶ Yeniden Başlat")
        else:
            self.arena.start_game()
            self.btn_start.setText("⏹ Durdur")

    def _sync_kpis(self) -> None:
        self.lbl_score.setText(str(self.arena.score))
        self.lbl_combo.setText(f"{self.arena.combo}x")
        self.lbl_level.setText(str(self.arena.level))
        self.lbl_lives.setText("♥" * max(0, self.arena.lives) + "♡" * max(0, 3 - self.arena.lives))
        self.lbl_best.setText(str(self.store.get_setting("game_high_score", 0)))
        if not self.arena.running:
            self.btn_start.setText("▶ Oyunu Başlat")

    def set_theme(self, theme_name: str) -> None:
        self.theme_name = theme_name
        self.arena.set_theme(theme_name)

    def set_store(self, store: ProgressStore) -> None:
        self.store = store
        self.arena.store = store
        self.arena.stop_game()
        self._sync_kpis()
