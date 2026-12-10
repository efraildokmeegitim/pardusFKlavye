"""Başarı rozetleri ve günlük çalışma hedefi hesaplayıcı."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List

from pardus_f_klavye.core.storage import ProgressStore


@dataclass(frozen=True)
class Badge:
    id: str
    title: str
    description: str
    icon: str
    earned: bool


def get_today_practice_minutes(store: ProgressStore) -> float:
    """Bugünkü toplam çalışma süresini dakika cinsinden döndürür."""
    today_prefix = date.today().isoformat()
    total_sec = 0.0
    for s in store.get_recent_sessions(limit=200):
        if str(s.get("created_at", "")).startswith(today_prefix):
            total_sec += float(s.get("duration_sec", 0.0))
    return round(total_sec / 60.0, 1)


def evaluate_badges(store: ProgressStore) -> List[Badge]:
    """Kullanıcının mevcut oturum ve istatistiklerine göre 10 başarı rozetini değerlendirir."""
    summary = store.get_summary_stats()
    sessions = store.get_recent_sessions(limit=500)
    lesson_best = store.get_lesson_best_scores()

    total_sessions = summary["total_sessions"]
    max_wpm = summary["max_wpm"]
    daily_streak = summary["daily_streak"]
    total_minutes = summary["total_duration_sec"] / 60.0

    has_perfect_acc = any(
        float(s.get("accuracy", 0.0)) >= 99.9 and int(s.get("total_typed", 0)) >= 40
        for s in sessions
    )
    has_zabit_pass = any(
        s.get("mode") == "zabit_exam" and bool(s.get("passed"))
        for s in sessions
    )
    m1_done = all(
        lesson_best.get(f"m1_l{i}", {}).get("passed", False)
        for i in range(1, 7)
    )
    game_high = int(store.get_setting("game_high_score", 0))

    return [
        Badge("ilk_adim", "İlk Adım", "İlk yazım oturumunu tamamladın.", "🌱", total_sessions >= 1),
        Badge("kusursuz", "Kusursuz Parmaklar", "En az 40 karakterde %100 doğruluk.", "💎", has_perfect_acc),
        Badge("hiz_30", "30 KDK Kulübü", "Net 30 KDK hızına ulaştın.", "⚡", max_wpm >= 30.0),
        Badge("hiz_50", "50 KDK Ustası", "Net 50 KDK hızını geçtin.", "🚀", max_wpm >= 50.0),
        Badge("hiz_70", "70 KDK Şampiyonu", "Net 70 KDK hız barajını aştın.", "🏆", max_wpm >= 70.0),
        Badge("zabit_90", "Zabıt Katibi Adayı", "3 dk sınavda 90+ net kelime barajını geçtin.", "⚖️", has_zabit_pass),
        Badge("seri_7", "7 Günlük Seri", "7 gün üst üste pratik yaptın.", "🔥", daily_streak >= 7),
        Badge("temel_usta", "Temel Sıra Ustası", "1. Modülün 6 dersini tamamladın.", "⌨️", m1_done),
        Badge("kelime_avcisi", "Kelime Avcısı", "Kelime Yağmuru oyununda 150+ puan aldın.", "🎮", game_high >= 150),
        Badge("maratoncu", "Maratoncu", "Toplam 60 dakika pratik süresini aştın.", "⏱️", total_minutes >= 60.0),
    ]
