"""Prosedürel mekanik tuş, hata ve ders tamamlama sesleri yöneticisi."""

from __future__ import annotations

import math
import os
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, Optional

from PyQt6.QtCore import QUrl

try:
    from PyQt6.QtMultimedia import QSoundEffect
except Exception:  # pragma: no cover - ses modülü yoksa sessiz düş
    QSoundEffect = None  # type: ignore


def _write_wav(path: Path, samples: list[float], sample_rate: int = 22050) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def _ensure_sound_assets() -> Dict[str, Path]:
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA")
        base = Path(local_app) if local_app else Path.home() / "AppData" / "Local"
        sound_dir = base / "PardusFKlavye" / "cache" / "sounds"
    else:
        xdg_cache = os.environ.get("XDG_CACHE_HOME")
        base = Path(xdg_cache) if xdg_cache else Path.home() / ".cache"
        sound_dir = base / "pardus-f-klavye" / "sounds"
    sr = 22050

    click_path = sound_dir / "click.wav"
    if not click_path.exists():
        # Kısa, yumuşak mekanik tuş tıkı (28ms)
        n = int(sr * 0.028)
        samples = [
            0.22 * math.exp(-i / (sr * 0.005)) * math.sin(2 * math.pi * (950 - 300 * (i / n)) * i / sr)
            for i in range(n)
        ]
        _write_wav(click_path, samples, sr)

    error_path = sound_dir / "error.wav"
    if not error_path.exists():
        # Yumuşak düşük tonlu hata uyarısı (90ms)
        n = int(sr * 0.090)
        samples = [
            0.28 * math.exp(-i / (sr * 0.025)) * math.sin(2 * math.pi * 195 * i / sr)
            for i in range(n)
        ]
        _write_wav(error_path, samples, sr)

    finish_path = sound_dir / "finish.wav"
    if not finish_path.exists():
        # İki notalı nazik başarı akoru (320ms)
        n = int(sr * 0.320)
        samples = []
        for i in range(n):
            t = i / sr
            freq = 523.25 if t < 0.14 else 659.25
            env = math.exp(-(t if t < 0.14 else t - 0.14) / 0.11)
            samples.append(0.24 * env * math.sin(2 * math.pi * freq * t))
        _write_wav(finish_path, samples, sr)

    metronome_path = sound_dir / "metronome.wav"
    if not metronome_path.exists():
        # Kısa tahta vuruşlu metronom tıkı (22ms)
        n = int(sr * 0.022)
        samples = [
            0.26 * math.exp(-i / (sr * 0.004)) * math.sin(2 * math.pi * 1250 * i / sr)
            for i in range(n)
        ]
        _write_wav(metronome_path, samples, sr)

    return {
        "click": click_path,
        "error": error_path,
        "finish": finish_path,
        "metronome": metronome_path,
    }


class SoundManager:
    """Ses aygıtı olmayan veya headless ortamlarda dahi güvenli çalışan ses oynatıcı."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._effects: Dict[str, object] = {}
        self._initialized = False

    def _lazy_init(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        if QSoundEffect is None:
            return
        try:
            assets = _ensure_sound_assets()
            for name, path in assets.items():
                effect = QSoundEffect()
                effect.setSource(QUrl.fromLocalFile(str(path)))
                effect.setVolume(0.35 if name == "click" else 0.45)
                self._effects[name] = effect
        except Exception:
            self._effects.clear()

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        try:
            self._lazy_init()
            effect = self._effects.get(name)
            if effect is not None:
                effect.play()
        except Exception:
            pass


class DictationSpeaker:
    """Türkçe metni sesli dikte için arka planda okur (spd-say / espeak / Windows TTS)."""

    def __init__(self) -> None:
        self._proc: Optional[subprocess.Popen[str]] = None

    @staticmethod
    def is_available() -> bool:
        if sys.platform == "win32":
            return shutil.which("powershell") is not None
        return any(shutil.which(cmd) for cmd in ("spd-say", "espeak-ng", "espeak"))

    def speak(self, text: str) -> bool:
        self.stop()
        cleaned = " ".join(text.split())[:1500]
        if not cleaned:
            return False
        try:
            if sys.platform == "win32":
                safe = cleaned.replace("'", " ")
                ps_cmd = (
                    "Add-Type -AssemblyName System.Speech; "
                    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                    f"$s.Speak('{safe}')"
                )
                self._proc = subprocess.Popen(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return True

            if shutil.which("spd-say"):
                self._proc = subprocess.Popen(
                    ["spd-say", "-l", "tr", "-r", "-20", cleaned],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return True
            for bin_name in ("espeak-ng", "espeak"):
                if shutil.which(bin_name):
                    self._proc = subprocess.Popen(
                        [bin_name, "-v", "tr", "-s", "135", cleaned],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    return True
        except Exception:
            self._proc = None
        return False

    def stop(self) -> None:
        if self._proc is not None:
            try:
                self._proc.terminate()
            except Exception:
                pass
            self._proc = None
        if sys.platform.startswith("linux") and shutil.which("spd-say"):
            try:
                subprocess.run(["spd-say", "-C"], capture_output=True, timeout=1)
            except Exception:
                pass
