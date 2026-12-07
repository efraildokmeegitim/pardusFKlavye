"""Sol ve sağ el parmak rehberi görsel bileşeni."""

from __future__ import annotations

from typing import List, Optional, Set

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from pardus_f_klavye.core.layout import FINGER_COLORS, Finger, get_key_guidance
from pardus_f_klavye.ui.theme import get_tokens


class HandsWidget(QWidget):
    """Hedef tuş için hangi el ve parmağın kullanılacağını gösterir."""

    def __init__(self, theme_name: str = "dark", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.tokens = get_tokens(theme_name)
        self._active_fingers: Set[Finger] = set()
        self._instruction: str = "Yazmaya başlamak için tuşa basın"
        self.setMinimumHeight(94)
        self.setMaximumHeight(112)

    def set_theme(self, theme_name: str) -> None:
        self.tokens = get_tokens(theme_name)
        self.update()

    def set_target_char(self, ch: Optional[str]) -> None:
        if not ch:
            self._active_fingers = set()
            self._instruction = "Alıştırma tamamlandı"
            self.update()
            return
        _, _, _, fingers, instruction = get_key_guidance(ch)
        self._active_fingers = set(fingers)
        self._instruction = instruction or f"Tuş: {ch}"
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Üstte yönerge kapsülü
        pill_w = min(380.0, w * 0.44)
        pill_h = 34.0
        pill_rect = QRectF((w - pill_w) / 2.0, (h - pill_h) / 2.0, pill_w, pill_h)

        painter.setPen(QPen(QColor(self.tokens["border"]), 1.2))
        painter.setBrush(QColor(self.tokens["bg_surface"]))
        painter.drawRoundedRect(pill_rect, 17, 17)

        painter.setPen(QColor(self.tokens["text_primary"]))
        painter.setFont(QFont("Ubuntu", 11, QFont.Weight.DemiBold))
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, self._instruction)

        # Sol ve Sağ el parmak grupları
        left_specs = [
            (Finger.L_PINKY, 0.52),
            (Finger.L_RING, 0.72),
            (Finger.L_MIDDLE, 0.84),
            (Finger.L_INDEX, 0.74),
            (Finger.THUMB, 0.46),
        ]
        right_specs = [
            (Finger.THUMB, 0.46),
            (Finger.R_INDEX, 0.74),
            (Finger.R_MIDDLE, 0.84),
            (Finger.R_RING, 0.72),
            (Finger.R_PINKY, 0.52),
        ]

        left_center = (w - pill_w) * 0.25
        right_center = w - (w - pill_w) * 0.25

        self._draw_hand(painter, left_center, h, left_specs, "SOL EL")
        self._draw_hand(painter, right_center, h, right_specs, "SAĞ EL")

    def _draw_hand(
        self,
        painter: QPainter,
        center_x: float,
        total_h: float,
        specs: List[tuple[Finger, float]],
        label: str,
    ) -> None:
        finger_w = 14.0
        gap = 6.0
        group_w = len(specs) * finger_w + (len(specs) - 1) * gap
        start_x = center_x - group_w / 2.0
        base_y = total_h - 22.0
        max_finger_h = total_h - 32.0

        for idx, (finger, ratio) in enumerate(specs):
            fh = max(22.0, max_finger_h * ratio)
            fx = start_x + idx * (finger_w + gap)
            fy = base_y - fh
            rect = QRectF(fx, fy, finger_w, fh)

            is_active = finger in self._active_fingers
            f_color = QColor(FINGER_COLORS[finger])
            if is_active:
                fill = f_color
                border = f_color.lighter(130)
            else:
                fill = QColor(self.tokens["bg_elevated"])
                border = QColor(self.tokens["border"])

            painter.setPen(QPen(border, 1.5 if is_active else 1.0))
            painter.setBrush(fill)
            painter.drawRoundedRect(rect, 7, 7)

        # Alt etiket
        painter.setPen(QColor(self.tokens["text_muted"]))
        painter.setFont(QFont("Ubuntu", 9, QFont.Weight.Bold))
        painter.drawText(
            QRectF(center_x - 60, total_h - 18, 120, 16),
            Qt.AlignmentFlag.AlignCenter,
            label,
        )
