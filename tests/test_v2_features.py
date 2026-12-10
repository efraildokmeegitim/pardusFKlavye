"""v2.0.0 özellik testleri: profiller, rozetler, serbest sınav, heceler, PDF/CSV dışa aktarma, yüksek kontrast ve oyun."""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from pardus_f_klavye.core.curriculum import SYLLABLE_DRILLS
from pardus_f_klavye.core.engine import KeyStatAccumulator, SessionResult, evaluate_free_text_exam
from pardus_f_klavye.core.exporter import export_report_pdf, export_sessions_csv
from pardus_f_klavye.core.gamification import evaluate_badges, get_today_practice_minutes
from pardus_f_klavye.core.profiles import ProfileManager
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.ui.theme import get_tokens


class TestV2Features(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_profile_manager_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pm = ProfileManager(base_dir=tmp)
            self.assertEqual(pm.get_active_profile()["id"], "default")
            created = pm.create_profile("Ayşe Yılmaz")
            self.assertEqual(pm.get_active_profile()["id"], created["id"])
            self.assertTrue(pm.db_path_for(created["id"]).name.startswith("profile_"))
            self.assertTrue(pm.set_active_profile("default"))
            self.assertTrue(pm.delete_profile(created["id"]))
            self.assertFalse(pm.delete_profile("default"))

    def test_syllable_drills_and_free_exam_alignment(self) -> None:
        self.assertGreaterEqual(len(SYLLABLE_DRILLS), 6)
        for d in SYLLABLE_DRILLS:
            self.assertGreaterEqual(len(d["text"]), 300)

        # 100 kelimelik metinde 1 kelime atlansa bile geri kalan 99 kelime doğru sayılmalı
        ref_words = [f"kelime{i}" for i in range(100)]
        typed_words = ref_words[:20] + ref_words[21:]  # kelime20 atlandı
        res = evaluate_free_text_exam(" ".join(ref_words), " ".join(typed_words), 180.0)
        self.assertEqual(res.zabit_correct_words, 99)
        self.assertEqual(res.zabit_wrong_words, 1)
        self.assertEqual(res.zabit_net_words, 98)
        self.assertTrue(res.passed)

    def test_badges_and_pdf_csv_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            store = ProgressStore(db_path=tmp_dir / "v2.db")
            res = SessionResult(
                mode="zabit_exam",
                lesson_id=None,
                title="Zabıt Deneme",
                duration_sec=180.0,
                gross_wpm=55.0,
                net_wpm=52.0,
                cpm=260.0,
                accuracy=100.0,
                total_typed=400,
                errors=0,
                max_streak=400,
                stars=3,
                passed=True,
                zabit_correct_words=110,
                zabit_wrong_words=2,
                zabit_net_words=108,
                per_key_stats={"a": KeyStatAccumulator(hits=50, misses=0, total_latency_ms=5000.0)},
            )
            store.record_session(res)

            self.assertGreaterEqual(get_today_practice_minutes(store), 2.9)
            badges = {b.id: b.earned for b in evaluate_badges(store)}
            self.assertTrue(badges["ilk_adim"])
            self.assertTrue(badges["kusursuz"])
            self.assertTrue(badges["hiz_50"])
            self.assertTrue(badges["zabit_90"])

            csv_path = export_sessions_csv(store, tmp_dir / "out.csv")
            self.assertTrue(csv_path.exists())
            self.assertIn("Zabıt Deneme", csv_path.read_text(encoding="utf-8-sig"))

            pdf_path = export_report_pdf(store, "Ayşe", tmp_dir / "out.pdf", last_result=res)
            self.assertTrue(pdf_path.exists())
            self.assertTrue(pdf_path.read_bytes().startswith(b"%PDF-"))
            store.close()

    def test_high_contrast_tokens(self) -> None:
        hc = get_tokens("high_contrast")
        self.assertEqual(hc["bg_app"], "#000000")
        self.assertEqual(hc["text_primary"], "#FFFFFF")


if __name__ == "__main__":
    unittest.main()
