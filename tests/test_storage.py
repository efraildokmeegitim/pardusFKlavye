"""SQLite3 ProgressStore testleri."""

import json
import tempfile
import unittest
from pathlib import Path

from pardus_f_klavye.core.engine import KeyStatAccumulator, SessionResult
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.core.text_importer import import_texts_from_file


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

    def test_custom_texts_crud_and_importer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "custom.db"
            store = ProgressStore(db_path=db_path)

            tid = store.add_custom_text("Deneme Metin", "Türkçe F klavye çalışması.", "Hukuk")
            items = store.list_custom_texts()
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["id"], tid)
            self.assertEqual(items[0]["category"], "Hukuk")

            # TXT (UTF-8) & CP1254
            txt_file = tmp_dir / "ornek.txt"
            txt_file.write_text("  Merhaba   Pardus\nF klavye  ", encoding="utf-8")
            imported_txt = import_texts_from_file(txt_file)
            self.assertEqual(len(imported_txt), 1)
            self.assertEqual(imported_txt[0]["text"], "Merhaba Pardus F klavye")

            cp_file = tmp_dir / "cp1254.txt"
            cp_file.write_bytes("Şule ılık çay içti".encode("cp1254"))
            imported_cp = import_texts_from_file(cp_file)
            self.assertEqual(imported_cp[0]["text"], "Şule ılık çay içti")

            # JSON
            json_file = tmp_dir / "ek.json"
            json_file.write_text(
                json.dumps([{"title": "Ek 1", "text": "Birinci ek metin", "category": "Zabıt"}]),
                encoding="utf-8",
            )
            imported_json = import_texts_from_file(json_file)
            self.assertEqual(len(imported_json), 1)
            self.assertEqual(imported_json[0]["title"], "Ek 1")

            store.delete_custom_text(tid)
            self.assertEqual(store.list_custom_texts(), [])
            store.close()


if __name__ == "__main__":
    unittest.main()
