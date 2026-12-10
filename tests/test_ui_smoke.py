"""PyQt6 arayüz duman (smoke) testleri (offscreen)."""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.ui.main_window import MainWindow
from pardus_f_klavye.ui.theme import apply_theme


class TestUISmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_main_window_initializes_and_switches_pages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ProgressStore(db_path=Path(tmp) / "ui.db")
            apply_theme(self.app, "dark")
            win = MainWindow(store=store)
            for idx in range(6):
                win._switch_page(idx)
            win._toggle_theme()
            win.close()
            store.close()


if __name__ == "__main__":
    unittest.main()
