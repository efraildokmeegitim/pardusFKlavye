"""Pardus / Linux X11 sistem klavye düzeni algılama ve hızlı geçiş yardımcıları."""

from __future__ import annotations

import shutil
import subprocess
import sys
from typing import Optional


def detect_linux_layout() -> Optional[str]:
    """Linux üzerinde etkin XKB düzenini döndürür ('f', 'q' veya None)."""
    if not sys.platform.startswith("linux"):
        return None
    if not shutil.which("setxkbmap"):
        return None
    try:
        proc = subprocess.run(
            ["setxkbmap", "-query"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if proc.returncode != 0:
            return None
        layout_val = ""
        variant_val = ""
        for line in proc.stdout.splitlines():
            if line.startswith("layout:"):
                layout_val = line.split(":", 1)[1].strip()
            elif line.startswith("variant:"):
                variant_val = line.split(":", 1)[1].strip()
        if "tr" in layout_val:
            return "f" if variant_val.startswith("f") else "q"
    except Exception:
        return None
    return None


def set_linux_layout(variant: str) -> bool:
    """Linux X11 sistem klavyesini Türkçe F ('f') veya Türkçe Q ('q') yapar."""
    if not sys.platform.startswith("linux"):
        return False
    if not shutil.which("setxkbmap"):
        return False
    cmd = ["setxkbmap", "tr", "f"] if variant == "f" else ["setxkbmap", "tr"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
        return proc.returncode == 0
    except Exception:
        return False
