"""Dışarıdan (.txt, .json, .pdf) ek metin içe aktarma yardımcıları."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List


def _normalize_whitespace(raw: str) -> str:
    return " ".join(raw.split())


def _decode_text_bytes(raw_bytes: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1254", "latin-1"):
        try:
            return raw_bytes.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="replace")


def import_texts_from_file(path: Path | str) -> List[Dict[str, str]]:
    """Verilen .txt, .json veya .pdf dosyasından ek metin kayıtları çıkarır."""
    p = Path(path)
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"Dosya bulunamadı: {p}")

    suffix = p.suffix.lower()

    if suffix == ".txt":
        text = _normalize_whitespace(_decode_text_bytes(p.read_bytes()))
        if not text:
            return []
        return [{"title": p.stem, "category": "genel", "text": text}]

    if suffix == ".json":
        raw_str = _decode_text_bytes(p.read_bytes())
        data = json.loads(raw_str)
        items: List[Dict[str, str]] = []

        if isinstance(data, list):
            for idx, entry in enumerate(data, start=1):
                if isinstance(entry, str):
                    cleaned = _normalize_whitespace(entry)
                    if cleaned:
                        items.append({"title": f"{p.stem} #{idx}", "category": "genel", "text": cleaned})
                elif isinstance(entry, dict):
                    cleaned = _normalize_whitespace(str(entry.get("text") or entry.get("icerik") or ""))
                    if not cleaned:
                        continue
                    title = _normalize_whitespace(
                        str(entry.get("title") or entry.get("id") or f"{p.stem} #{idx}")
                    )
                    cat = _normalize_whitespace(str(entry.get("category") or "genel")) or "genel"
                    items.append({"title": title, "category": cat, "text": cleaned})
        elif isinstance(data, dict):
            cleaned = _normalize_whitespace(str(data.get("text") or data.get("icerik") or ""))
            if cleaned:
                title = _normalize_whitespace(str(data.get("title") or data.get("id") or p.stem))
                cat = _normalize_whitespace(str(data.get("category") or "genel")) or "genel"
                items.append({"title": title, "category": cat, "text": cleaned})

        return items

    if suffix == ".pdf":
        pdftotext = shutil.which("pdftotext")
        if not pdftotext:
            raise RuntimeError(
                "PDF içe aktarmak için sistemde 'pdftotext' (poppler-utils) kurulu olmalıdır."
            )
        proc = subprocess.run(
            [pdftotext, str(p), "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"PDF okunamadı: {proc.stderr.strip()}")
        cleaned = _normalize_whitespace(proc.stdout)
        if not cleaned:
            return []
        return [{"title": p.stem, "category": "pdf", "text": cleaned}]

    raise ValueError(f"Desteklenmeyen dosya türü: {suffix} (.txt, .json veya .pdf kullanın)")
