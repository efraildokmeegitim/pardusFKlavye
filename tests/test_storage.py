"""SQLite3 ProgressStore testleri."""

import tempfile
import unittest
from pathlib import Path

from pardus_f_klavye.core.engine import KeyStatAccumulator, SessionResult
from pardus_f_klavye.core.storage import ProgressStore


class TestStorage(unittest.TestCase):
    def test_record_and_query_progress(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            store = ProgressStore(db_path=db_path)

            res = SessionResult(
                mode="lesson",
                lesson_id="m1_l1",
                title="Ders 1",
                duration_sec=25.0,
                gross_wpm=30.0,
                net_wpm=28.0,
                cpm=140.0,
                accuracy=95.0,
                total_typed=60,
                errors=3,
                max_streak=20,
                stars=2,
                passed=True,
                per_key_stats={
                    "a": KeyStatAccumulator(hits=20, misses=0, total_latency_ms=3000.0),
                    "ğ": KeyStatAccumulator(hits=5, misses=5, total_latency_ms=2500.0),
                },
            )
            store.record_session(res)

            best = store.get_lesson_best_scores()
            self.assertIn("m1_l1", best)
            self.assertEqual(best["m1_l1"]["best_stars"], 2)
            self.assertTrue(best["m1_l1"]["passed"])

            weak = store.get_weak_keys(limit=3)
            self.assertEqual(weak[0]["key"], "ğ")

            summary = store.get_summary_stats()
            self.assertEqual(summary["total_sessions"], 1)
            self.assertEqual(summary["completed_lessons"], 1)

            store.set_setting("theme", "light")
            self.assertEqual(store.get_setting("theme", "dark"), "light")

            store.reset_progress()
            self.assertEqual(store.get_summary_stats()["total_sessions"], 0)
            store.close()


if __name__ == "__main__":
    unittest.main()
