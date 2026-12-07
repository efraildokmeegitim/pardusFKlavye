"""TypingSessionEngine ve adaptif alıştırma üreteci testleri."""

import unittest

from pardus_f_klavye.core.curriculum import (
    LESSONS,
    SPEED_TEXTS,
    ZABIT_TEXTS,
    generate_adaptive_drill,
    load_adalet_texts,
)
from pardus_f_klavye.core.engine import TypingSessionEngine


class TestEngine(unittest.TestCase):
    def test_strict_mode_lesson_completion(self) -> None:
        engine = TypingSessionEngine("ak", mode="lesson", lesson_id="m1_l1", strict_mode=True, target_wpm=10)
        self.assertFalse(engine.is_started)

        # Yanlış tuş ilerlememeli
        self.assertFalse(engine.process_char("z", now=100.0))
        self.assertTrue(engine.is_started)
        self.assertTrue(engine.has_error_at_cursor)
        self.assertEqual(engine.cursor, 0)
        self.assertEqual(engine.errors, 1)

        # Doğru tuşlarla tamamlama
        self.assertTrue(engine.process_char("a", now=100.3))
        self.assertEqual(engine.cursor, 1)
        self.assertFalse(engine.has_error_at_cursor)

        self.assertTrue(engine.process_char("k", now=101.0))
        self.assertTrue(engine.finished)

        res = engine.build_result()
        self.assertEqual(res.total_typed, 3)
        self.assertEqual(res.errors, 1)
        self.assertAlmostEqual(res.accuracy, 66.7, places=1)

    def test_zabit_exam_word_scoring(self) -> None:
        words = ["kelime"] * 95
        text = " ".join(words)
        engine = TypingSessionEngine(
            text=text,
            mode="zabit_exam",
            time_limit_sec=180,
            strict_mode=False,
        )
        t = 10.0
        for ch in text:
            t += 0.1
            engine.process_char(ch, now=t)
        engine.finish(now=190.0)
        res = engine.build_result()
        self.assertEqual(res.zabit_correct_words, 95)
        self.assertEqual(res.zabit_wrong_words, 0)
        self.assertEqual(res.zabit_net_words, 95)
        self.assertTrue(res.passed)

    def test_curriculum_has_24_lessons(self) -> None:
        self.assertEqual(len(LESSONS), 24)

    def test_adaptive_drill_targets_weak_keys(self) -> None:
        drill = generate_adaptive_drill(["ğ", "ş"], length=100)
        self.assertGreaterEqual(len(drill), 80)
        self.assertTrue(any(c in drill for c in ("ğ", "ş")))

    def test_texts_are_sufficiently_long(self) -> None:
        for lesson in LESSONS:
            self.assertGreaterEqual(
                len(lesson.text),
                280,
                f"Lesson {lesson.id} text is too short: {len(lesson.text)}",
            )
        self.assertGreaterEqual(len(SPEED_TEXTS), 20)
        for item in SPEED_TEXTS:
            self.assertGreaterEqual(
                len(item["text"]),
                800,
                f"Speed text {item['id']} is too short: {len(item['text'])}",
            )
        self.assertGreaterEqual(len(ZABIT_TEXTS), 190)
        adalet_db = load_adalet_texts()
        total_adalet = sum(
            len(items)
            for years in adalet_db.values()
            for items in years.values()
        )
        self.assertGreaterEqual(total_adalet, 350)
        for cat_years in adalet_db.values():
            for items in cat_years.values():
                for item in items:
                    self.assertGreaterEqual(
                        len(item["text"]),
                        400,
                        f"Adalet text {item['id']} is too short: {len(item['text'])}",
                    )

    def test_module1_strict_key_progression(self) -> None:
        unlocked = {" "}
        m1_lessons = [l for l in LESSONS if l.id.startswith("m1_")]
        self.assertEqual(len(m1_lessons), 6)
        for lesson in m1_lessons:
            unlocked.update(lesson.new_keys)
            unexpected = set(lesson.text) - unlocked
            self.assertEqual(
                unexpected,
                set(),
                f"Lesson {lesson.id} contains unlocked-violating chars: {unexpected}",
            )


if __name__ == "__main__":
    unittest.main()
