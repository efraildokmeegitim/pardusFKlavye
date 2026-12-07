"""Ana uygulama penceresi ve sol gezinme rayı."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye import APP_NAME, VERSION
from pardus_f_klavye.core.curriculum import LESSON_BY_ID, Lesson, generate_adaptive_drill
from pardus_f_klavye.core.sound import SoundManager
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.ui.analytics_view import AnalyticsView
from pardus_f_klavye.ui.curriculum_view import CurriculumView
from pardus_f_klavye.ui.settings_view import SettingsView
from pardus_f_klavye.ui.speed_exam_view import SpeedExamView
from pardus_f_klavye.ui.theme import apply_theme
from pardus_f_klavye.ui.typing_view import TypingView


def _resolve_icon_path() -> Optional[Path]:
    candidates = [
        Path(__file__).resolve().parents[2] / "assets" / "pardus-f-klavye.svg",
        Path("/usr/share/icons/hicolor/scalable/apps/pardus-f-klavye.svg"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


class MainWindow(QMainWindow):
    """Pardus F Klavye ana penceresi."""

    def __init__(self, store: Optional[ProgressStore] = None) -> None:
        super().__init__()
        self.store = store or ProgressStore()
        self.sound = SoundManager(enabled=self.store.get_setting("sound_enabled", True))
        self.theme_name = str(self.store.get_setting("theme", "dark"))

        self.setWindowTitle(APP_NAME)
        self.resize(1160, 780)
        self.setMinimumSize(940, 660)

        icon_path = _resolve_icon_path()
        if icon_path is not None:
            self.setWindowIcon(QIcon(str(icon_path)))

        self._build_ui()
        self._connect_signals()
        self._switch_page(0)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sol Gezinme Rayı
        rail = QFrame()
        rail.setObjectName("NavRail")
        rail.setFixedWidth(226)
        rail_lay = QVBoxLayout(rail)
        rail_lay.setContentsMargins(14, 20, 14, 16)
        rail_lay.setSpacing(6)

        brand_title = QLabel(APP_NAME)
        brand_title.setObjectName("BrandTitle")
        brand_sub = QLabel(f"TS 2117 • v{VERSION}")
        brand_sub.setObjectName("BrandSub")
        rail_lay.addWidget(brand_title)
        rail_lay.addWidget(brand_sub)
        rail_lay.addSpacing(18)

        nav_items = [
            "📚  Dersler",
            "⌨️  Pratik Alanı",
            "⏱️  Hız & Sınav",
            "📊  İstatistikler",
            "⚙️  Ayarlar",
        ]
        self._nav_buttons: List[QPushButton] = []
        for idx, label in enumerate(nav_items):
            btn = QPushButton(label)
            btn.setObjectName("NavBtn")
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.clicked.connect(lambda _=False, i=idx: self._switch_page(i))
            self._nav_buttons.append(btn)
            rail_lay.addWidget(btn)

        rail_lay.addStretch(1)

        self.btn_theme_toggle = QPushButton("🌗  Tema Değiştir")
        self.btn_theme_toggle.setObjectName("SecondaryBtn")
        self.btn_theme_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_theme_toggle.clicked.connect(self._toggle_theme)
        rail_lay.addWidget(self.btn_theme_toggle)

        root.addWidget(rail)

        # Sayfa Yığını
        self.stack = QStackedWidget()
        self.curriculum_view = CurriculumView(self.store)
        self.typing_view = TypingView(self.store, self.sound, theme_name=self.theme_name)
        self.speed_exam_view = SpeedExamView(self.store)
        self.analytics_view = AnalyticsView(self.store, theme_name=self.theme_name)
        self.settings_view = SettingsView(self.store)

        self.stack.addWidget(self.curriculum_view)   # 0
        self.stack.addWidget(self.typing_view)       # 1
        self.stack.addWidget(self.speed_exam_view)   # 2
        self.stack.addWidget(self.analytics_view)    # 3
        self.stack.addWidget(self.settings_view)     # 4

        root.addWidget(self.stack, 1)

    def _connect_signals(self) -> None:
        self.curriculum_view.start_lesson_requested.connect(self._start_lesson)
        self.curriculum_view.start_adaptive_requested.connect(self._start_adaptive)

        self.speed_exam_view.start_timed_requested.connect(self._start_timed)
        self.speed_exam_view.start_zabit_requested.connect(self._start_zabit)
        self.speed_exam_view.start_custom_requested.connect(self._start_custom)

        self.analytics_view.start_adaptive_requested.connect(self._start_adaptive)

        self.typing_view.session_completed.connect(self._on_session_completed)
        self.typing_view.request_next_lesson.connect(self._on_next_lesson)
        self.typing_view.settings_changed.connect(self.settings_view.load_from_store)

        self.settings_view.theme_changed.connect(self._apply_theme)
        self.settings_view.settings_updated.connect(self.typing_view.sync_settings)
        self.settings_view.progress_reset.connect(self._on_progress_reset)

    def _switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self._nav_buttons):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        if index == 0:
            self.curriculum_view.refresh()
        elif index == 1:
            self.typing_view.canvas.setFocus()
        elif index == 3:
            self.analytics_view.refresh()

    def _start_lesson(self, lesson: Lesson) -> None:
        self.typing_view.start_session(
            text=lesson.text,
            mode="lesson",
            lesson_id=lesson.id,
            title=f"Ders {lesson.number}: {lesson.title}",
            target_wpm=lesson.target_wpm,
            target_accuracy=lesson.target_accuracy,
        )
        self._switch_page(1)

    def _start_adaptive(self) -> None:
        weak = self.store.get_weak_keys(limit=6)
        keys = [w["key"] for w in weak]
        drill_text = generate_adaptive_drill(keys, length=380)
        key_label = ", ".join(keys) if keys else "Türkçe özel harfler (ğ, ş, ü, ö, ç, ı)"
        self.typing_view.start_session(
            text=drill_text,
            mode="adaptive",
            title="Akıllı Zayıf Tuş Antrenmanı",
            subtitle=f"Hedeflenen tuşlar: {key_label}",
            target_wpm=25,
            target_accuracy=94.0,
        )
        self._switch_page(1)

    def _start_timed(self, text: str, title: str, duration_sec: int) -> None:
        self.typing_view.start_session(
            text=text,
            mode="timed",
            title=title,
            time_limit_sec=duration_sec,
            target_wpm=35,
            target_accuracy=94.0,
        )
        self._switch_page(1)

    def _start_zabit(self, text: str, title: str) -> None:
        self.typing_view.start_session(
            text=text,
            mode="zabit_exam",
            title=title,
            time_limit_sec=180,
            target_wpm=40,
            target_accuracy=95.0,
        )
        self._switch_page(1)

    def _start_custom(self, text: str, title: str) -> None:
        self.typing_view.start_session(
            text=text,
            mode="custom",
            title=title,
            subtitle="Özel metin pratiği",
            target_wpm=25,
            target_accuracy=93.0,
        )
        self._switch_page(1)

    def _on_next_lesson(self, lesson_id: str) -> None:
        lesson = LESSON_BY_ID.get(lesson_id)
        if lesson is not None:
            self._start_lesson(lesson)

    def _on_session_completed(self, _result) -> None:
        self.curriculum_view.refresh()
        self.analytics_view.refresh()

    def _on_progress_reset(self) -> None:
        self.curriculum_view.refresh()
        self.analytics_view.refresh()

    def _toggle_theme(self) -> None:
        new_theme = "light" if self.theme_name == "dark" else "dark"
        self.store.set_setting("theme", new_theme)
        self.settings_view.load_from_store()
        self._apply_theme(new_theme)

    def _apply_theme(self, theme_name: str) -> None:
        self.theme_name = theme_name
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, theme_name)
        self.typing_view.set_theme(theme_name)
        self.analytics_view.set_theme(theme_name)
