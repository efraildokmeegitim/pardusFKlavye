"""Çoklu kullanıcı profili yönetimi (sınıf, ev ve laboratuvar kullanımı için)."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional


def default_app_data_dir() -> Path:
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        data_dir = base / "PardusFKlavye"
    else:
        xdg_data = os.environ.get("XDG_DATA_HOME")
        base = Path(xdg_data) if xdg_data else Path.home() / ".local" / "share"
        data_dir = base / "pardus-f-klavye"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip().lower()).strip("_")
    return slug or "ogrenci"


class ProfileManager:
    """profiles.json üzerinden çoklu öğrenci/kullanıcı profillerini yönetir."""

    def __init__(self, base_dir: Optional[Path | str] = None) -> None:
        self.base_dir = Path(base_dir) if base_dir is not None else default_app_data_dir()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._meta_path = self.base_dir / "profiles.json"
        self._data: Dict[str, object] = self._load()

    def _load(self) -> Dict[str, object]:
        if self._meta_path.exists():
            try:
                loaded = json.loads(self._meta_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and loaded.get("profiles"):
                    return loaded
            except Exception:
                pass
        data: Dict[str, object] = {
            "active_id": "default",
            "profiles": [
                {"id": "default", "name": "Varsayılan Öğrenci", "db": "progress.db"}
            ],
        }
        self._save(data)
        return data

    def _save(self, data: Optional[Dict[str, object]] = None) -> None:
        target = data if data is not None else self._data
        self._meta_path.write_text(
            json.dumps(target, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def list_profiles(self) -> List[Dict[str, str]]:
        return list(self._data.get("profiles", []))  # type: ignore[arg-type]

    def get_active_profile(self) -> Dict[str, str]:
        active_id = str(self._data.get("active_id", "default"))
        profiles = self.list_profiles()
        for p in profiles:
            if p["id"] == active_id:
                return p
        return profiles[0]

    def set_active_profile(self, profile_id: str) -> bool:
        if any(p["id"] == profile_id for p in self.list_profiles()):
            self._data["active_id"] = profile_id
            self._save()
            return True
        return False

    def create_profile(self, name: str) -> Dict[str, str]:
        cleaned = " ".join(name.split()) or "Yeni Öğrenci"
        existing_ids = {p["id"] for p in self.list_profiles()}
        base_slug = _slugify(cleaned)
        pid = base_slug
        counter = 2
        while pid in existing_ids:
            pid = f"{base_slug}_{counter}"
            counter += 1
        entry = {
            "id": pid,
            "name": cleaned,
            "db": f"profile_{pid}.db",
        }
        profiles = self.list_profiles()
        profiles.append(entry)
        self._data["profiles"] = profiles
        self._data["active_id"] = pid
        self._save()
        return entry

    def delete_profile(self, profile_id: str) -> bool:
        if profile_id == "default":
            return False
        profiles = self.list_profiles()
        remaining = [p for p in profiles if p["id"] != profile_id]
        if len(remaining) == len(profiles):
            return False
        removed = next((p for p in profiles if p["id"] == profile_id), None)
        self._data["profiles"] = remaining
        if self._data.get("active_id") == profile_id:
            self._data["active_id"] = "default"
        self._save()
        if removed:
            db_file = self.base_dir / removed["db"]
            if db_file.exists():
                try:
                    db_file.unlink()
                except Exception:
                    pass
        return True

    def db_path_for(self, profile_id: Optional[str] = None) -> Path:
        pid = profile_id or str(self._data.get("active_id", "default"))
        for p in self.list_profiles():
            if p["id"] == pid:
                return self.base_dir / p["db"]
        return self.base_dir / "progress.db"
