"""Ana uygulama penceresi, sol gezinme rayı ve çoklu profil orkestrasyonu."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Dict, List, Optional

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
from pardus_f_klavye.core.profiles import ProfileManager
from pardus_f_klavye.core.sound import SoundManager
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.ui.analytics_view import AnalyticsView
from pardus_f_klavye.ui.curriculum_view import CurriculumView
from pardus_f_klavye.ui.game_view import GameView
from pardus_f_klavye.ui.settings_view import SettingsView
from pardus_f_klavye.ui.speed_exam_view import SpeedExamView
from pardus_f_klavye.ui.theme import apply_theme
from pardus_f_klavye.ui.typing_view import TypingView


def resolve_icon_path() -> Optional[Path]:
    names = ["pardus-f-klavye.ico", "pardus-f-klavye.svg"] if sys.platform == "win32" else [
        "pardus-f-klavye.svg",
        "pardus-f-klavye.ico",
    ]
    roots: List[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.append(Path(meipass) / "assets")
    roots.append(Path(__file__).resolve().parents[2] / "assets")
    for root in roots:
        for name in names:
            p = root / name
            if p.exists():
                return p
    sys_svg = Path("/usr/share/icons/hicolor/scalable/apps/pardus-f-klavye.svg")
    return sys_svg if sys_svg.exists() else None


class MainWindow(QMainWindow):
    """Pardus F Klavye ana penceresi."""

    def __init__(
        self,
        store: Optional[ProgressStore] = None,
        profile_manager: Optional[ProfileManager] = None,
    ) -> None:
        super().__init__()
        self.profile_manager = profile_manager
        self._owns_store = store is None
        if store is not None:
            self.store = store
            self.profile_name = "Varsayılan Öğrenci"
        elif profile_manager is not None:
            active = profile_manager.get_active_profile()
            self.profile_name = active["name"]
            self.store = ProgressStore(db_path=profile_manager.db_path_for(active["id"]))
        else:
            self.store = ProgressStore()
            self.profile_name = "Varsayılan Öğrenci"

        self.sound = SoundManager(enabled=self.store.get_setting("sound_enabled", True))
        self.theme_name = str(self.store.get_setting("theme", "dark"))

        self.setWindowTitle(APP_NAME)
        self.resize(1180, 790)
        self.setMinimumSize(940, 660)

        icon_path = resolve_icon_path()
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

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        icon_path = resolve_icon_path()
        if icon_path is not None:
            lbl_logo = QLabel()
            lbl_logo.setFixedSize(36, 36)
            lbl_logo.setPixmap(QIcon(str(icon_path)).pixmap(36, 36))
            brand_row.addWidget(lbl_logo)

        brand_text_col = QVBoxLayout()
        brand_text_col.setSpacing(1)
        brand_title = QLabel(APP_NAME)
        brand_title.setObjectName("BrandTitle")
        self.brand_sub = QLabel(f"v{VERSION} • {self.profile_name}")
        self.brand_sub.setObjectName("BrandSub")
        brand_text_col.addWidget(brand_title)
        brand_text_col.addWidget(self.brand_sub)
        brand_row.addLayout(brand_text_col, 1)

        rail_lay.addLayout(brand_row)
        rail_lay.addSpacing(18)

        nav_items = [
            "📚  Dersler",
            "⌨️  Pratik Alanı",
            "⏱️  Hız & Sınav",
            "🎮  Kelime Oyunu",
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
        self.typing_view = TypingView(
            self.store,
            self.sound,
            theme_name=self.theme_name,
            profile_name=self.profile_name,
        )
        self.speed_exam_view = SpeedExamView(self.store)
        self.game_view = GameView(self.store, self.sound, theme_name=self.theme_name)
        self.analytics_view = AnalyticsView(
            self.store,
            theme_name=self.theme_name,
            profile_name=self.profile_name,
        )
        self.settings_view = SettingsView(self.store, profile_manager=self.profile_manager)

        self.stack.addWidget(self.curriculum_view)   # 0
        self.stack.addWidget(self.typing_view)       # 1
        self.stack.addWidget(self.speed_exam_view)   # 2
        self.stack.addWidget(self.game_view)         # 3
        self.stack.addWidget(self.analytics_view)    # 4
        self.stack.addWidget(self.settings_view)     # 5

        root.addWidget(self.stack, 1)

    def _connect_signals(self) -> None:
        self.curriculum_view.start_lesson_requested.connect(self._start_lesson)
        self.curriculum_view.start_adaptive_requested.connect(self._start_adaptive)
        self.curriculum_view.start_syllable_requested.connect(self._start_syllable)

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
        self.settings_view.profile_switched.connect(self._on_profile_switched)

    def _switch_page(self, index: int) -> None:
        if index != 3 and self.game_view.arena.running:
            self.game_view.arena.stop_game()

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
            self.game_view.arena.setFocus()
        elif index == 4:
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

    def _start_syllable(self, drill: Dict[str, str]) -> None:
        self.typing_view.start_session(
            text=drill["text"],
            mode="adaptive",
            title=drill["title"],
            subtitle=drill["description"],
            target_wpm=30,
            target_accuracy=94.0,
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

    def _on_profile_switched(self, profile_id: str) -> None:
        if self.profile_manager is None:
            return
        if self._owns_store:
            self.store.close()
        active = self.profile_manager.get_active_profile()
        self.profile_name = active["name"]
        self.store = ProgressStore(db_path=self.profile_manager.db_path_for(profile_id))
        self._owns_store = True
        self.brand_sub.setText(f"v{VERSION} • {self.profile_name}")

        self.curriculum_view.set_store(self.store)
        self.typing_view.set_store(self.store, self.profile_name)
        self.speed_exam_view.store = self.store
        self.speed_exam_view._refresh_custom_list()
        self.game_view.set_store(self.store)
        self.analytics_view.set_store(self.store, self.profile_name)
        self.settings_view.set_store(self.store)

        new_theme = str(self.store.get_setting("theme", "dark"))
        self._apply_theme(new_theme)

    def _toggle_theme(self) -> None:
        order = ["dark", "light", "high_contrast"]
        idx = order.index(self.theme_name) if self.theme_name in order else 0
        new_theme = order[(idx + 1) % len(order)]
        self.store.set_setting("theme", new_theme)
        self.settings_view.load_from_store()
        self._apply_theme(new_theme)

    def _apply_theme(self, theme_name: str) -> None:
        self.theme_name = theme_name
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, theme_name)
        self.typing_view.set_theme(theme_name)
        self.game_view.set_theme(theme_name)
        self.analytics_view.set_theme(theme_name)
