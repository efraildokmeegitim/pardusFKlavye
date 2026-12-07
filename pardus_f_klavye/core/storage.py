"""SQLite3 tabanlı kalıcı ilerleme, tuş ısı haritası ve ayar depolaması."""

from __future__ import annotations

import os
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from pardus_f_klavye.core.engine import SessionResult


def default_db_path() -> Path:
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        data_dir = base / "PardusFKlavye"
    else:
        xdg_data = os.environ.get("XDG_DATA_HOME")
        base = Path(xdg_data) if xdg_data else Path.home() / ".local" / "share"
        data_dir = base / "pardus-f-klavye"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "progress.db"


class ProgressStore:
    """Kullanıcı oturumlarını, tuş bazlı doğruluk/gecikme verilerini ve ayarları yönetir."""

    def __init__(self, db_path: Optional[Path | str] = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else default_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self._conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                mode TEXT NOT NULL,
                lesson_id TEXT,
                title TEXT NOT NULL,
                duration_sec REAL NOT NULL,
                gross_wpm REAL NOT NULL,
                net_wpm REAL NOT NULL,
                cpm REAL NOT NULL,
                accuracy REAL NOT NULL,
                total_typed INTEGER NOT NULL,
                errors INTEGER NOT NULL,
                max_streak INTEGER NOT NULL,
                stars INTEGER NOT NULL DEFAULT 0,
                passed INTEGER NOT NULL DEFAULT 0,
                zabit_net_words INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS key_stats (
                key_char TEXT PRIMARY KEY,
                hits INTEGER NOT NULL DEFAULT 0,
                misses INTEGER NOT NULL DEFAULT 0,
                total_latency_ms REAL NOT NULL DEFAULT 0.0
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS custom_texts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'genel',
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def record_session(self, result: SessionResult) -> int:
        now_iso = datetime.now().isoformat(timespec="seconds")
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO sessions (
                created_at, mode, lesson_id, title, duration_sec,
                gross_wpm, net_wpm, cpm, accuracy, total_typed,
                errors, max_streak, stars, passed, zabit_net_words
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now_iso,
                result.mode,
                result.lesson_id,
                result.title,
                result.duration_sec,
                result.gross_wpm,
                result.net_wpm,
                result.cpm,
                result.accuracy,
                result.total_typed,
                result.errors,
                result.max_streak,
                result.stars,
                1 if result.passed else 0,
                result.zabit_net_words,
            ),
        )
        session_id = int(cur.lastrowid)

        for key_char, acc in result.per_key_stats.items():
            if not key_char:
                continue
            cur.execute(
                """
                INSERT INTO key_stats (key_char, hits, misses, total_latency_ms)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(key_char) DO UPDATE SET
                    hits = key_stats.hits + excluded.hits,
                    misses = key_stats.misses + excluded.misses,
                    total_latency_ms = key_stats.total_latency_ms + excluded.total_latency_ms
                """,
                (key_char, acc.hits, acc.misses, acc.total_latency_ms),
            )

        self._conn.commit()
        return session_id

    def get_lesson_best_scores(self) -> Dict[str, Dict[str, Any]]:
        cur = self._conn.cursor()
        rows = cur.execute(
            """
            SELECT
                lesson_id,
                MAX(net_wpm) AS best_wpm,
                MAX(accuracy) AS best_accuracy,
                MAX(stars) AS best_stars,
                MAX(passed) AS passed,
                COUNT(*) AS attempts
            FROM sessions
            WHERE lesson_id IS NOT NULL
            GROUP BY lesson_id
            """
        ).fetchall()
        return {
            row["lesson_id"]: {
                "best_wpm": float(row["best_wpm"] or 0.0),
                "best_accuracy": float(row["best_accuracy"] or 0.0),
                "best_stars": int(row["best_stars"] or 0),
                "passed": bool(row["passed"]),
                "attempts": int(row["attempts"] or 0),
            }
            for row in rows
        }

    def get_recent_sessions(self, limit: int = 30) -> List[Dict[str, Any]]:
        cur = self._conn.cursor()
        rows = cur.execute(
            """
            SELECT * FROM sessions
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_key_heatmap(self) -> Dict[str, Dict[str, float]]:
        cur = self._conn.cursor()
        rows = cur.execute("SELECT * FROM key_stats").fetchall()
        heatmap: Dict[str, Dict[str, float]] = {}
        for row in rows:
            hits = int(row["hits"])
            misses = int(row["misses"])
            total = hits + misses
            if total == 0:
                continue
            accuracy = (hits / total) * 100.0
            avg_latency = (float(row["total_latency_ms"]) / hits) if hits > 0 else 0.0
            heatmap[row["key_char"]] = {
                "hits": hits,
                "misses": misses,
                "total": total,
                "accuracy": round(accuracy, 1),
                "avg_latency_ms": round(avg_latency, 1),
            }
        return heatmap

    def get_weak_keys(self, limit: int = 6) -> List[Dict[str, Any]]:
        heatmap = self.get_key_heatmap()
        candidates: List[Dict[str, Any]] = []
        for key_char, data in heatmap.items():
            if key_char == " " or data["total"] < 3:
                continue
            # Zayıflık puanı: hata oranı ağırlıklı + yüksek gecikme cezası
            error_rate = 100.0 - data["accuracy"]
            latency_penalty = max(0.0, (data["avg_latency_ms"] - 220.0) / 35.0)
            weakness_score = error_rate * 2.0 + latency_penalty
            candidates.append(
                {
                    "key": key_char,
                    "accuracy": data["accuracy"],
                    "avg_latency_ms": data["avg_latency_ms"],
                    "total": data["total"],
                    "misses": data["misses"],
                    "score": round(weakness_score, 2),
                }
            )
        candidates.sort(key=lambda item: (item["score"], item["misses"]), reverse=True)
        return candidates[:limit]

    def get_summary_stats(self) -> Dict[str, Any]:
        cur = self._conn.cursor()
        row = cur.execute(
            """
            SELECT
                COUNT(*) AS total_sessions,
                COALESCE(AVG(net_wpm), 0.0) AS avg_wpm,
                COALESCE(MAX(net_wpm), 0.0) AS max_wpm,
                COALESCE(AVG(accuracy), 0.0) AS avg_accuracy,
                COALESCE(SUM(duration_sec), 0.0) AS total_duration_sec
            FROM sessions
            """
        ).fetchone()
        completed_lessons = cur.execute(
            """
            SELECT COUNT(DISTINCT lesson_id) AS cnt
            FROM sessions
            WHERE lesson_id IS NOT NULL AND passed = 1
            """
        ).fetchone()["cnt"]
        return {
            "total_sessions": int(row["total_sessions"] or 0),
            "avg_wpm": round(float(row["avg_wpm"] or 0.0), 1),
            "max_wpm": round(float(row["max_wpm"] or 0.0), 1),
            "avg_accuracy": round(float(row["avg_accuracy"] or 0.0), 1),
            "total_duration_sec": float(row["total_duration_sec"] or 0.0),
            "completed_lessons": int(completed_lessons or 0),
            "daily_streak": self.get_daily_streak(),
        }

    def get_daily_streak(self) -> int:
        cur = self._conn.cursor()
        rows = cur.execute(
            "SELECT DISTINCT substr(created_at, 1, 10) AS day FROM sessions ORDER BY day DESC"
        ).fetchall()
        if not rows:
            return 0
        days = {date.fromisoformat(r["day"]) for r in rows if r["day"]}
        today = date.today()
        cursor_day = today if today in days else (today - timedelta(days=1))
        if cursor_day not in days:
            return 0
        streak = 0
        while cursor_day in days:
            streak += 1
            cursor_day -= timedelta(days=1)
        return streak

    def get_setting(self, key: str, default: Any = None) -> Any:
        cur = self._conn.cursor()
        row = cur.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        if row is None:
            return default
        raw = row["value"]
        if isinstance(default, bool):
            return raw.lower() in ("1", "true", "yes", "on")
        if isinstance(default, int):
            try:
                return int(raw)
            except ValueError:
                return default
        if isinstance(default, float):
            try:
                return float(raw)
            except ValueError:
                return default
        return raw

    def set_setting(self, key: str, value: Any) -> None:
        str_val = "true" if isinstance(value, bool) and value else (
            "false" if isinstance(value, bool) else str(value)
        )
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, str_val),
        )
        self._conn.commit()

    def reset_progress(self) -> None:
        cur = self._conn.cursor()
        cur.execute("DELETE FROM sessions")
        cur.execute("DELETE FROM key_stats")
        self._conn.commit()

    def add_custom_text(self, title: str, text: str, category: str = "genel") -> int:
        now_iso = datetime.now().isoformat(timespec="seconds")
        cleaned_title = " ".join(title.split()) or "Ek Metin"
        cleaned_text = " ".join(text.split())
        cleaned_cat = " ".join(category.split()) or "genel"
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO custom_texts (title, category, text, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (cleaned_title, cleaned_cat, cleaned_text, now_iso),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def list_custom_texts(self) -> List[Dict[str, Any]]:
        cur = self._conn.cursor()
        rows = cur.execute(
            "SELECT id, title, category, text, created_at FROM custom_texts ORDER BY id DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_custom_text(self, text_id: int) -> None:
        cur = self._conn.cursor()
        cur.execute("DELETE FROM custom_texts WHERE id = ?", (text_id,))
        self._conn.commit()
