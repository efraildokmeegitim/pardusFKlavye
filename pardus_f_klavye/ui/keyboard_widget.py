"""QPainter tabanlı etkileşimli ISO-TR Türkçe F Klavye ve ısı haritası bileşeni."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPen
from PyQt6.QtWidgets import QToolTip, QWidget

from pardus_f_klavye.core.layout import (
    CHAR_TO_KEY,
    FINGER_COLORS,
    FINGER_NAMES_TR,
    KEYBOARD_ROWS,
    KeyDef,
    get_opposite_shift_key_id,
    normalize_key_char,
)
from pardus_f_klavye.ui.theme import get_tokens


class KeyboardWidget(QWidget):
    """Hem eğitim (training) hem de ısı haritası (heatmap) modunda çalışan F Klavye."""

    def __init__(self, mode: str = "training", theme_name: str = "dark", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.mode = mode  # "training" | "heatmap"
        self.tokens = get_tokens(theme_name)
        self.setMinimumHeight(210)
        self.setMouseTracking(True)

        self._target_key_id: Optional[str] = None
        self._shift_key_id: Optional[str] = None
        self._altgr_active: bool = False
        self._flash_key_id: Optional[str] = None
        self._flash_error: bool = False
        self._heatmap_data: Dict[str, Dict[str, float]] = {}
        self._key_rects: List[Tuple[QRectF, KeyDef]] = []

        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._clear_flash)

    def set_theme(self, theme_name: str) -> None:
        self.tokens = get_tokens(theme_name)
        self.update()

    def set_target_char(self, ch: Optional[str]) -> None:
        if not ch:
            self._target_key_id = None
            self._shift_key_id = None
            self._altgr_active = False
            self.update()
            return

        info = CHAR_TO_KEY.get(ch)
        if info is None:
            self._target_key_id = None
            self._shift_key_id = None
            self._altgr_active = False
        else:
            key_def, need_shift, need_altgr = info
            self._target_key_id = key_def.id
            self._shift_key_id = get_opposite_shift_key_id(key_def.finger) if need_shift else None
            self._altgr_active = need_altgr
        self.update()

    def flash_key(self, ch_or_key_id: Optional[str], is_error: bool = False) -> None:
        if not ch_or_key_id:
            return
        key_id = ch_or_key_id
        if ch_or_key_id in CHAR_TO_KEY:
            key_id = CHAR_TO_KEY[ch_or_key_id][0].id
        self._flash_key_id = key_id
        self._flash_error = is_error
        self._flash_timer.start(160)
        self.update()

    def _clear_flash(self) -> None:
        self._flash_key_id = None
        self._flash_error = False
        self.update()

    def set_heatmap_data(self, data: Dict[str, Dict[str, float]]) -> None:
        self._heatmap_data = data
        self.update()

    def _heatmap_color(self, key_def: KeyDef) -> Optional[QColor]:
        if key_def.is_modifier or not key_def.normal:
            return None
        stat = self._heatmap_data.get(normalize_key_char(key_def.normal))
        if not stat or stat["total"] < 1:
            return None
        acc = stat["accuracy"]
        if acc >= 96.0:
            return QColor("#10B981")
        if acc >= 90.0:
            return QColor("#22B8CF")
        if acc >= 82.0:
            return QColor("#F59E0B")
        return QColor("#F43F5E")

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        for rect, key_def in self._key_rects:
            if rect.contains(pos):
                if self.mode == "heatmap" and key_def.normal and not key_def.is_modifier:
                    stat = self._heatmap_data.get(normalize_key_char(key_def.normal))
                    if stat:
                        tip = (
                            f"Tuş: {key_def.display_primary}\n"
                            f"Doğruluk: %{stat['accuracy']:.1f} ({int(stat['hits'])}/{int(stat['total'])})\n"
                            f"Ort. Tepki: {int(stat['avg_latency_ms'])} ms"
                        )
                    else:
                        tip = f"Tuş: {key_def.display_primary}\nHenüz veri yok"
                    QToolTip.showText(event.globalPosition().toPoint(), tip, self)
                elif self.mode == "training" and not key_def.is_modifier:
                    QToolTip.showText(
                        event.globalPosition().toPoint(),
                        f"{key_def.display_primary} — {FINGER_NAMES_TR[key_def.finger]}",
                        self,
                    )
                return
        QToolTip.hideText()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        pad_x = 12.0
        pad_y = 10.0
        gap = 5.0

        # Arka plan çerçevesi
        bg_rect = QRectF(1, 1, w - 2, h - 2)
        painter.setPen(QPen(QColor(self.tokens["border"]), 1))
        painter.setBrush(QColor(self.tokens["bg_surface"]))
        painter.drawRoundedRect(bg_rect, 14, 14)

        total_units = 15.0  # Bir satırdaki toplam birim genişlik
        avail_w = w - 2 * pad_x
        avail_h = h - 2 * pad_y - gap * 4
        key_h = min(46.0, avail_h / 5.0)
        unit_w = (avail_w - gap * 13) / total_units

        # Klavyeyi dikey ortala
        total_kb_h = key_h * 5 + gap * 4
        start_y = (h - total_kb_h) / 2.0

        self._key_rects = []

        font_main = QFont("Ubuntu", max(10, int(key_h * 0.30)), QFont.Weight.DemiBold)
        font_mod = QFont("Ubuntu", max(8, int(key_h * 0.22)), QFont.Weight.Medium)
        font_sub = QFont("Ubuntu", max(7, int(key_h * 0.19)))

        for r_idx, row in enumerate(KEYBOARD_ROWS):
            row_units = sum(k.width for k in row)
            row_gaps = gap * (len(row) - 1)
            row_w = row_units * unit_w + row_gaps
            cur_x = (w - row_w) / 2.0
            cur_y = start_y + r_idx * (key_h + gap)

            for key_def in row:
                kw = key_def.width * unit_w + max(0, int(key_def.width) - 1) * 0.0
                # Satır toplam genişliğini korumak için genişliği ölçekle
                kw = key_def.width * unit_w
                rect = QRectF(cur_x, cur_y, kw, key_h)
                self._key_rects.append((rect, key_def))

                finger_color = QColor(FINGER_COLORS[key_def.finger])
                is_target = key_def.id == self._target_key_id
                is_shift_target = key_def.id == self._shift_key_id
                is_altgr_target = self._altgr_active and key_def.id == "RALT"
                is_flash = key_def.id == self._flash_key_id

                fill = QColor(self.tokens["key_bg"])
                border = QColor(self.tokens["key_border"])
                text_color = QColor(self.tokens["key_text"])
                border_width = 1.2

                if self.mode == "heatmap":
                    hm_color = self._heatmap_color(key_def)
                    if hm_color is not None:
                        fill = QColor(hm_color)
                        fill.setAlpha(45 if self.tokens["name"] == "light" else 65)
                        border = hm_color
                        border_width = 1.6
                else:
                    # Eğitim modunda hafif parmak bölgesi dokunuşu
                    if not key_def.is_modifier and key_def.id != "SPCE":
                        tint = QColor(finger_color)
                        tint.setAlpha(20 if self.tokens["name"] == "light" else 28)
                        fill = self._blend(fill, tint)

                    if is_target or is_shift_target or is_altgr_target:
                        fill = QColor(finger_color)
                        border = QColor("#FFFFFF") if self.tokens["name"] == "dark" else finger_color.darker(120)
                        text_color = QColor("#FFFFFF")
                        border_width = 2.0

                    if is_flash:
                        flash_col = QColor(self.tokens["danger"] if self._flash_error else self.tokens["success"])
                        fill = flash_col
                        border = flash_col.lighter(120)
                        text_color = QColor("#FFFFFF")
                        border_width = 2.0

                painter.setPen(QPen(border, border_width))
                painter.setBrush(fill)
                painter.drawRoundedRect(rect, 7, 7)

                # Parmak bölgesi alt şeridi (hedef değilse)
                if (
                    self.mode == "training"
                    and not key_def.is_modifier
                    and key_def.id != "SPCE"
                    and not (is_target or is_flash)
                ):
                    bar_rect = QRectF(rect.left() + 6, rect.bottom() - 3.5, rect.width() - 12, 2.0)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(finger_color)
                    painter.drawRoundedRect(bar_rect, 1, 1)

                # A ve K tuşlarında kabartma çizgisi
                if key_def.is_home_bump:
                    bump_w = min(14.0, rect.width() * 0.34)
                    bump_rect = QRectF(
                        rect.center().x() - bump_w / 2.0,
                        rect.bottom() - 7.0,
                        bump_w,
                        2.0,
                    )
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(text_color)
                    painter.drawRoundedRect(bump_rect, 1, 1)

                # Tuş metni
                painter.setPen(text_color)
                if key_def.is_modifier or key_def.id == "SPCE":
                    painter.setFont(font_mod)
                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, key_def.display_primary)
                else:
                    painter.setFont(font_main)
                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, key_def.display_primary)

                    if key_def.display_secondary:
                        painter.setFont(font_sub)
                        sub_col = QColor(text_color)
                        sub_col.setAlpha(180)
                        painter.setPen(sub_col)
                        sub_rect = QRectF(rect.left() + 4, rect.top() + 2, rect.width() - 8, 14)
                        painter.drawText(sub_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, key_def.display_secondary)

                    if key_def.altgr:
                        painter.setFont(font_sub)
                        alt_col = QColor(text_color)
                        alt_col.setAlpha(165)
                        painter.setPen(alt_col)
                        alt_rect = QRectF(rect.left() + 4, rect.bottom() - 16, rect.width() - 8, 12)
                        painter.drawText(alt_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom, key_def.altgr)

                cur_x += kw + gap

    @staticmethod
    def _blend(base: QColor, overlay: QColor) -> QColor:
        a = overlay.alphaF()
        r = int(base.red() * (1 - a) + overlay.red() * a)
        g = int(base.green() * (1 - a) + overlay.green() * a)
        b = int(base.blue() * (1 - a) + overlay.blue() * a)
        return QColor(r, g, b)
