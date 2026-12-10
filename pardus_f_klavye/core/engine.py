"""Saf Python yazım oturumu durum makinesi (ders, zamanlı hız, Zabıt Katipliği, adaptif, özel)."""

from __future__ import annotations

import difflib
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from pardus_f_klavye.core.layout import normalize_key_char


@dataclass
class KeyStatAccumulator:
    hits: int = 0
    misses: int = 0
    total_latency_ms: float = 0.0


@dataclass
class SessionResult:
    mode: str
    lesson_id: Optional[str]
    title: str
    duration_sec: float
    gross_wpm: float
    net_wpm: float
    cpm: float
    accuracy: float
    total_typed: int
    errors: int
    max_streak: int
    stars: int
    passed: bool
    zabit_correct_words: int = 0
    zabit_wrong_words: int = 0
    zabit_net_words: int = 0
    per_key_stats: Dict[str, KeyStatAccumulator] = field(default_factory=dict)


class TypingSessionEngine:
    """Tüm yazım modları için tek doğruluk kaynağı (single source of truth)."""

    def __init__(
        self,
        text: str,
        mode: str = "lesson",
        lesson_id: Optional[str] = None,
        title: str = "",
        time_limit_sec: Optional[int] = None,
        strict_mode: bool = True,
        target_wpm: int = 20,
        target_accuracy: float = 92.0,
    ) -> None:
        self._base_text = text.strip()
        self.text = self._base_text
        self.mode = mode  # lesson | timed | zabit_exam | adaptive | custom
        self.lesson_id = lesson_id
        self.title = title
        self.time_limit_sec = time_limit_sec
        self.strict_mode = strict_mode
        self.target_wpm = target_wpm
        self.target_accuracy = target_accuracy

        self.cursor: int = 0
        self.typed_chars: List[str] = []
        self.char_correct: List[bool] = []
        self.has_error_at_cursor: bool = False

        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.last_key_time: Optional[float] = None

        self.total_typed: int = 0
        self.correct_keystrokes: int = 0
        self.errors: int = 0
        self.streak: int = 0
        self.max_streak: int = 0
        self.finished: bool = False

        self.per_key_stats: Dict[str, KeyStatAccumulator] = {}

    @property
    def is_started(self) -> bool:
        return self.start_time is not None

    @property
    def expected_char(self) -> Optional[str]:
        if self.finished or self.cursor >= len(self.text):
            return None
        return self.text[self.cursor]

    def elapsed_seconds(self, now: Optional[float] = None) -> float:
        if self.start_time is None:
            return 0.0
        ref = self.end_time if self.end_time is not None else (now if now is not None else time.monotonic())
        return max(0.0, ref - self.start_time)

    def remaining_seconds(self, now: Optional[float] = None) -> Optional[float]:
        if self.time_limit_sec is None:
            return None
        return max(0.0, float(self.time_limit_sec) - self.elapsed_seconds(now))

    def _maybe_extend_text(self) -> None:
        if self.mode in ("timed", "zabit_exam") and self._base_text:
            if len(self.text) - self.cursor < 80:
                self.text = f"{self.text} {self._base_text}"

    def process_char(self, ch: str, now: Optional[float] = None) -> bool:
        """Girilen karakteri işler; doğruysa True, hatalıysa False döndürür."""
        if self.finished or not ch or self.cursor >= len(self.text):
            return False

        ts = now if now is not None else time.monotonic()
        if self.start_time is None:
            self.start_time = ts

        latency_ms = 0.0
        if self.last_key_time is not None:
            latency_ms = min(2000.0, max(0.0, (ts - self.last_key_time) * 1000.0))
        self.last_key_time = ts

        expected = self.text[self.cursor]
        stat_key = normalize_key_char(expected)
        stat = self.per_key_stats.setdefault(stat_key, KeyStatAccumulator())

        self.total_typed += 1
        is_correct = ch == expected

        if is_correct:
            self.correct_keystrokes += 1
            self.streak += 1
            if self.streak > self.max_streak:
                self.max_streak = self.streak
            stat.hits += 1
            if latency_ms > 0:
                stat.total_latency_ms += latency_ms

            self.typed_chars.append(ch)
            self.char_correct.append(True)
            self.cursor += 1
            self.has_error_at_cursor = False
            self._maybe_extend_text()

            if self.time_limit_sec is None and self.cursor >= len(self.text):
                self.finish(ts)
            return True

        # Hatalı tuşlama
        self.errors += 1
        self.streak = 0
        stat.misses += 1

        if self.strict_mode:
            self.has_error_at_cursor = True
        else:
            self.typed_chars.append(ch)
            self.char_correct.append(False)
            self.cursor += 1
            self.has_error_at_cursor = False
            self._maybe_extend_text()
            if self.time_limit_sec is None and self.cursor >= len(self.text):
                self.finish(ts)

        return False

    def process_backspace(self) -> bool:
        """Geri silme tuşunu işler."""
        if self.finished:
            return False
        if self.has_error_at_cursor:
            self.has_error_at_cursor = False
            return True
        if not self.strict_mode and self.cursor > 0:
            self.cursor -= 1
            if self.typed_chars:
                self.typed_chars.pop()
            if self.char_correct:
                self.char_correct.pop()
            return True
        return False

    def check_timeout(self, now: Optional[float] = None) -> bool:
        """Süreli modlarda süre dolduysa oturumu sonlandırır ve True döndürür."""
        if self.finished or self.time_limit_sec is None or self.start_time is None:
            return False
        ts = now if now is not None else time.monotonic()
        if ts - self.start_time >= self.time_limit_sec:
            self.finish(self.start_time + self.time_limit_sec)
            return True
        return False

    def finish(self, now: Optional[float] = None) -> None:
        if self.finished:
            return
        ts = now if now is not None else time.monotonic()
        if self.start_time is None:
            self.start_time = ts
        self.end_time = ts
        self.finished = True

    def gross_wpm(self, now: Optional[float] = None) -> float:
        elapsed = self.elapsed_seconds(now)
        if elapsed < 0.5:
            return 0.0
        minutes = elapsed / 60.0
        return (self.total_typed / 5.0) / minutes

    def net_wpm(self, now: Optional[float] = None) -> float:
        elapsed = self.elapsed_seconds(now)
        if elapsed < 0.5:
            return 0.0
        minutes = elapsed / 60.0
        if self.strict_mode:
            net_chars = max(0, self.cursor - self.errors)
        else:
            correct_chars = sum(1 for ok in self.char_correct if ok)
            wrong_chars = len(self.char_correct) - correct_chars
            net_chars = max(0, correct_chars - wrong_chars)
        return (net_chars / 5.0) / minutes

    def cpm(self, now: Optional[float] = None) -> float:
        elapsed = self.elapsed_seconds(now)
        if elapsed < 0.5:
            return 0.0
        return (self.correct_keystrokes / elapsed) * 60.0

    def accuracy(self) -> float:
        if self.total_typed == 0:
            return 100.0
        return (self.correct_keystrokes / self.total_typed) * 100.0

    def progress_ratio(self) -> float:
        if self.time_limit_sec is not None:
            return min(1.0, self.elapsed_seconds() / max(1.0, float(self.time_limit_sec)))
        if not self.text:
            return 0.0
        return min(1.0, self.cursor / len(self.text))

    def _compute_zabit_words(self) -> tuple[int, int, int]:
        """Yazılan kısmı kelime hizalaması (difflib) ile değerlendirir."""
        typed_str = "".join(self.typed_chars).strip()
        if not typed_str:
            return 0, 0, 0
        typed_words = typed_str.split()
        expected_words = self.text[: self.cursor].strip().split()
        return align_zabit_words(expected_words, typed_words)

    def build_result(self) -> SessionResult:
        duration = self.elapsed_seconds()
        gwpm = round(self.gross_wpm(), 1)
        nwpm = round(self.net_wpm(), 1)
        cpm_val = round(self.cpm(), 1)
        acc = round(self.accuracy(), 1)

        z_correct = 0
        z_wrong = 0
        z_net = 0
        passed = False
        stars = 0

        if self.mode == "zabit_exam":
            z_correct, z_wrong, z_net = self._compute_zabit_words()
            total_w = z_correct + z_wrong
            error_ratio = (z_wrong / total_w) if total_w > 0 else 1.0
            passed = z_net >= 90 and error_ratio <= 0.40
            if passed:
                stars = 3 if z_net >= 120 else (2 if z_net >= 100 else 1)
        else:
            passed = acc >= self.target_accuracy and nwpm >= self.target_wpm
            if acc >= self.target_accuracy and nwpm >= self.target_wpm * 1.25:
                stars = 3
            elif passed:
                stars = 2
            elif acc >= max(80.0, self.target_accuracy - 8.0):
                stars = 1

        return SessionResult(
            mode=self.mode,
            lesson_id=self.lesson_id,
            title=self.title,
            duration_sec=round(duration, 2),
            gross_wpm=gwpm,
            net_wpm=nwpm,
            cpm=cpm_val,
            accuracy=acc,
            total_typed=self.total_typed,
            errors=self.errors,
            max_streak=self.max_streak,
            stars=stars,
            passed=passed,
            zabit_correct_words=z_correct,
            zabit_wrong_words=z_wrong,
            zabit_net_words=z_net,
            per_key_stats=dict(self.per_key_stats),
        )


def align_zabit_words(expected_words: List[str], typed_words: List[str]) -> tuple[int, int, int]:
    """Kelime atlama veya ekleme hatalarını kaydırmadan doğru/yanlış/net kelime hesaplar."""
    if not typed_words:
        return 0, 0, 0
    matcher = difflib.SequenceMatcher(a=expected_words, b=typed_words, autojunk=False)
    correct = 0
    wrong = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            correct += j2 - j1
        elif tag in ("replace", "insert"):
            wrong += j2 - j1
        elif tag == "delete":
            # Metin sonundaki yazılmamış kelimeler değil, aradan atlanan kelimeler yanlış sayılır
            if j1 < len(typed_words):
                wrong += i2 - i1
    net = max(0, correct - wrong)
    return correct, wrong, net


def evaluate_free_text_exam(
    reference_text: str,
    typed_text: str,
    duration_sec: float,
    title: str = "İki Pencere Sınavı",
) -> SessionResult:
    """İki Pencere (serbest yazım) sınavını Adalet Bakanlığı kurallarıyla değerlendirir."""
    ref_words = reference_text.split()
    typed_words = typed_text.split()
    correct, wrong, net = align_zabit_words(ref_words, typed_words)

    total_w = correct + wrong
    error_ratio = (wrong / total_w) if total_w > 0 else 1.0
    passed = net >= 90 and error_ratio <= 0.40
    stars = (3 if net >= 120 else (2 if net >= 100 else 1)) if passed else 0

    safe_dur = max(1.0, duration_sec)
    minutes = safe_dur / 60.0
    total_chars = len(typed_text)
    gwpm = round((total_chars / 5.0) / minutes, 1)
    acc = round((correct / total_w) * 100.0, 1) if total_w > 0 else 0.0
    nwpm = round(gwpm * (acc / 100.0), 1)
    cpm_val = round((total_chars / safe_dur) * 60.0, 1)

    return SessionResult(
        mode="zabit_exam",
        lesson_id=None,
        title=title,
        duration_sec=round(safe_dur, 2),
        gross_wpm=gwpm,
        net_wpm=nwpm,
        cpm=cpm_val,
        accuracy=acc,
        total_typed=total_chars,
        errors=wrong,
        max_streak=correct,
        stars=stars,
        passed=passed,
        zabit_correct_words=correct,
        zabit_wrong_words=wrong,
        zabit_net_words=net,
    )
