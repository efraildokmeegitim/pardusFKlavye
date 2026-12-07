"""24 derslik müfredat ve Akıllı Zayıf Tuş Antrenmanı ekranı."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.curriculum import LESSONS, Lesson, MODULES
from pardus_f_klavye.core.storage import ProgressStore


class CurriculumView(QWidget):
    """Müfredat kartları ve adaptif zayıf tuş antrenmanı başlatıcısı."""

    start_lesson_requested = pyqtSignal(object)  # Lesson
    start_adaptive_requested = pyqtSignal()

    def __init__(self, store: ProgressStore, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.store = store
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 18, 24, 18)
        outer.setSpacing(14)

        header = QVBoxLayout()
        header.setSpacing(4)
        title = QLabel("F Klavye Eğitim Müfredatı")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Temel sıradan başlayarak 24 aşamada bakmadan hızlı yazma becerisi kazanın.")
        subtitle.setObjectName("MutedText")
        header.addWidget(title)
        header.addWidget(subtitle)
        outer.addLayout(header)

        # Akıllı Zayıf Tuş Antrenmanı Kahraman Kartı
        hero = QFrame()
        hero.setObjectName("HeroCard")
        hero_lay = QHBoxLayout(hero)
        hero_lay.setContentsMargins(18, 14, 18, 14)
        hero_lay.setSpacing(16)

        hero_text = QVBoxLayout()
        hero_text.setSpacing(4)
        hero_title = QLabel("Akıllı Zayıf Tuş Antrenmanı")
        hero_title.setObjectName("SectionTitle")
        self.lbl_weak_summary = QLabel("Hata yaptığınız veya yavaş bastığınız tuşlar için otomatik alıştırma üretir.")
        self.lbl_weak_summary.setObjectName("MutedText")
        self.lbl_weak_summary.setWordWrap(True)
        hero_text.addWidget(hero_title)
        hero_text.addWidget(self.lbl_weak_summary)

        btn_adaptive = QPushButton("Zayıf Tuşları Çalış →")
        btn_adaptive.setObjectName("PrimaryBtn")
        btn_adaptive.clicked.connect(self.start_adaptive_requested.emit)

        hero_lay.addLayout(hero_text, 1)
        hero_lay.addWidget(btn_adaptive)
        outer.addWidget(hero)

        # Kaydırılabilir Modül ve Ders Listesi
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 4, 8, 16)
        self.container_layout.setSpacing(18)
        scroll.setWidget(self.container)
        outer.addWidget(scroll, 1)

    def refresh(self) -> None:
        # Zayıf tuş özetini güncelle
        weak = self.store.get_weak_keys(limit=6)
        if weak:
            keys_str = ", ".join(f"'{w['key']}' (%{w['accuracy']:.0f})" for w in weak)
            self.lbl_weak_summary.setText(f"Odaklanılacak tuşlarınız: {keys_str}")
        else:
            self.lbl_weak_summary.setText(
                "Birkaç ders tamamladığınızda en çok hata yaptığınız tuşlar burada otomatik hedeflenir."
            )

        # Mevcut kartları temizle
        while self.container_layout.count():
            item = self.container_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        best_scores = self.store.get_lesson_best_scores()

        for mod_name in MODULES:
            mod_lessons = [l for l in LESSONS if l.module == mod_name]
            if not mod_lessons:
                continue

            lbl_mod = QLabel(mod_name)
            lbl_mod.setObjectName("SectionTitle")
            self.container_layout.addWidget(lbl_mod)

            grid = QGridLayout()
            grid.setSpacing(12)
            for idx, lesson in enumerate(mod_lessons):
                card = self._make_lesson_card(lesson, best_scores.get(lesson.id))
                grid.addWidget(card, idx // 2, idx % 2)

            grid_host = QWidget()
            grid_host.setLayout(grid)
            self.container_layout.addWidget(grid_host)

        self.container_layout.addStretch(1)

    def _make_lesson_card(self, lesson: Lesson, stats: Optional[dict]) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)

        top_row = QHBoxLayout()
        lbl_num = QLabel(f"DERS {lesson.number:02d}")
        lbl_num.setObjectName("KpiLabel")
        top_row.addWidget(lbl_num)
        top_row.addStretch(1)

        if stats:
            stars = "★" * stats["best_stars"] + "☆" * (3 - stats["best_stars"])
            lbl_stars = QLabel(stars)
            lbl_stars.setStyleSheet("font-size: 14px; font-weight: 700; color: #F59E0B;")
            top_row.addWidget(lbl_stars)

        lbl_title = QLabel(lesson.title)
        lbl_title.setStyleSheet("font-size: 15px; font-weight: 700;")

        lbl_desc = QLabel(lesson.description)
        lbl_desc.setObjectName("MutedText")
        lbl_desc.setWordWrap(True)

        bottom_row = QHBoxLayout()
        if stats:
            meta_txt = f"En İyi: {stats['best_wpm']:.0f} KDK • %{stats['best_accuracy']:.0f}"
        else:
            keys_preview = " ".join(lesson.new_keys[:6]) if lesson.new_keys else "Karma"
            meta_txt = f"Hedef: {lesson.target_wpm} KDK • Tuşlar: {keys_preview}"
        lbl_meta = QLabel(meta_txt)
        lbl_meta.setObjectName("MutedText")

        btn_start = QPushButton("Tekrar Çalış" if stats and stats["passed"] else "Başla")
        btn_start.setObjectName("SecondaryBtn" if stats and stats["passed"] else "PrimaryBtn")
        btn_start.clicked.connect(lambda _=False, l=lesson: self.start_lesson_requested.emit(l))

        bottom_row.addWidget(lbl_meta, 1)
        bottom_row.addWidget(btn_start)

        lay.addLayout(top_row)
        lay.addWidget(lbl_title)
        lay.addWidget(lbl_desc, 1)
        lay.addLayout(bottom_row)
        return card
