"""Pardus F Klavye uygulama giriş noktası."""

from __future__ import annotations

import sys
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from pardus_f_klavye import APP_ID, APP_NAME
from pardus_f_klavye.core.profiles import ProfileManager
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.ui.main_window import MainWindow, resolve_icon_path
from pardus_f_klavye.ui.theme import apply_theme


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName(APP_ID)
    icon_path = resolve_icon_path()
    if icon_path is not None:
        app.setWindowIcon(QIcon(str(icon_path)))

    pm = ProfileManager()
    active = pm.get_active_profile()
    store = ProgressStore(db_path=pm.db_path_for(active["id"]))
    theme_name = str(store.get_setting("theme", "dark"))
    apply_theme(app, theme_name)

    window = MainWindow(store=store, profile_manager=pm)
    window.show()
    exit_code = app.exec()
    window.store.close()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
