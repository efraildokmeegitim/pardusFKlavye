"""TS 2117 / ISO-TR Türkçe F Klavye yerleşimi ve parmak eşlemeleri.

Pardus XKB `tr(f)` (/usr/share/X11/xkb/symbols/tr) ile birebir uyumludur.
Türkçe i/İ ve ı/I dönüşümlerinde Python .upper()/.lower() kullanılmaz;
tüm karakter eşlemeleri açık tablo üzerinden yapılır.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import sys
from typing import Dict, List, Optional, Tuple


class Finger(str, Enum):
    """On parmak kimlikleri."""

    L_PINKY = "L_PINKY"
    L_RING = "L_RING"
    L_MIDDLE = "L_MIDDLE"
    L_INDEX = "L_INDEX"
    R_INDEX = "R_INDEX"
    R_MIDDLE = "R_MIDDLE"
    R_RING = "R_RING"
    R_PINKY = "R_PINKY"
    THUMB = "THUMB"


LEFT_HAND_FINGERS = {
    Finger.L_PINKY,
    Finger.L_RING,
    Finger.L_MIDDLE,
    Finger.L_INDEX,
}

RIGHT_HAND_FINGERS = {
    Finger.R_INDEX,
    Finger.R_MIDDLE,
    Finger.R_RING,
    Finger.R_PINKY,
}

FINGER_NAMES_TR: Dict[Finger, str] = {
    Finger.L_PINKY: "Sol Serçe Parmağı",
    Finger.L_RING: "Sol Yüzük Parmağı",
    Finger.L_MIDDLE: "Sol Orta Parmak",
    Finger.L_INDEX: "Sol İşaret Parmağı",
    Finger.R_INDEX: "Sağ İşaret Parmağı",
    Finger.R_MIDDLE: "Sağ Orta Parmak",
    Finger.R_RING: "Sağ Yüzük Parmağı",
    Finger.R_PINKY: "Sağ Serçe Parmağı",
    Finger.THUMB: "Başparmak",
}

FINGER_COLORS: Dict[Finger, str] = {
    Finger.L_PINKY: "#E05A6D",   # Mercan gül
    Finger.L_RING: "#D97706",    # Sıcak kehribar
    Finger.L_MIDDLE: "#059669",  # Zümrüt yeşili
    Finger.L_INDEX: "#0D7C8C",   # Pardus turkuaz
    Finger.R_INDEX: "#2563EB",   # Safir mavi
    Finger.R_MIDDLE: "#0D9488",  # Deniz yeşili
    Finger.R_RING: "#CA8A04",    # Altın hardal
    Finger.R_PINKY: "#DB2777",   # Koyu fuşya
    Finger.THUMB: "#64748B",     # Nötr arduvaz
}


@dataclass(frozen=True)
class KeyDef:
    """Fiziksel bir tuşun F Klavye üzerindeki tanımı."""

    id: str
    row: int
    col: int
    scancode: int
    normal: str
    shift: str
    altgr: str = ""
    finger: Finger = Finger.THUMB
    width: float = 1.0
    label: str = ""
    is_home_bump: bool = False
    is_modifier: bool = False

    @property
    def display_primary(self) -> str:
        if self.label:
            return self.label
        return self.shift if self.shift and self.normal.isalpha() else self.normal

    @property
    def display_secondary(self) -> str:
        if self.label or not self.shift:
            return ""
        if self.normal.isalpha():
            return ""
        return self.shift


# ISO-105 Türkçe F Klavye Satırları (row 0..4)
KEYBOARD_ROWS: List[List[KeyDef]] = [
    # Satır 0: Sayı Satırı
    [
        KeyDef("TLDE", 0, 0, 49, "+", "*", "¬", Finger.L_PINKY, 1.0),
        KeyDef("AE01", 0, 1, 10, "1", "!", "¹", Finger.L_PINKY, 1.0),
        KeyDef("AE02", 0, 2, 11, "2", '"', "²", Finger.L_RING, 1.0),
        KeyDef("AE03", 0, 3, 12, "3", "^", "#", Finger.L_MIDDLE, 1.0),
        KeyDef("AE04", 0, 4, 13, "4", "$", "¼", Finger.L_INDEX, 1.0),
        KeyDef("AE05", 0, 5, 14, "5", "%", "½", Finger.L_INDEX, 1.0),
        KeyDef("AE06", 0, 6, 15, "6", "&", "¾", Finger.R_INDEX, 1.0),
        KeyDef("AE07", 0, 7, 16, "7", "'", "{", Finger.R_INDEX, 1.0),
        KeyDef("AE08", 0, 8, 17, "8", "(", "[", Finger.R_MIDDLE, 1.0),
        KeyDef("AE09", 0, 9, 18, "9", ")", "]", Finger.R_RING, 1.0),
        KeyDef("AE10", 0, 10, 19, "0", "=", "}", Finger.R_PINKY, 1.0),
        KeyDef("AE11", 0, 11, 20, "/", "?", "\\", Finger.R_PINKY, 1.0),
        KeyDef("AE12", 0, 12, 21, "-", "_", "|", Finger.R_PINKY, 1.0),
        KeyDef("BKSP", 0, 13, 22, "", "", "", Finger.R_PINKY, 2.0, label="⌫ Sil", is_modifier=True),
    ],
    # Satır 1: Üst Sıra
    [
        KeyDef("TAB", 1, 0, 23, "", "", "", Finger.L_PINKY, 1.5, label="Tab ⇥", is_modifier=True),
        KeyDef("AD01", 1, 1, 24, "f", "F", "@", Finger.L_PINKY, 1.0),
        KeyDef("AD02", 1, 2, 25, "g", "G", "", Finger.L_RING, 1.0),
        KeyDef("AD03", 1, 3, 26, "ğ", "Ğ", "", Finger.L_MIDDLE, 1.0),
        KeyDef("AD04", 1, 4, 27, "ı", "I", "¶", Finger.L_INDEX, 1.0),
        KeyDef("AD05", 1, 5, 28, "o", "O", "ô", Finger.L_INDEX, 1.0),
        KeyDef("AD06", 1, 6, 29, "d", "D", "¥", Finger.R_INDEX, 1.0),
        KeyDef("AD07", 1, 7, 30, "r", "R", "®", Finger.R_INDEX, 1.0),
        KeyDef("AD08", 1, 8, 31, "n", "N", "", Finger.R_MIDDLE, 1.0),
        KeyDef("AD09", 1, 9, 32, "h", "H", "°", Finger.R_RING, 1.0),
        KeyDef("AD10", 1, 10, 33, "p", "P", "£", Finger.R_PINKY, 1.0),
        KeyDef("AD11", 1, 11, 34, "q", "Q", "", Finger.R_PINKY, 1.0),
        KeyDef("AD12", 1, 12, 35, "w", "W", "~", Finger.R_PINKY, 1.0),
        KeyDef("RET_TOP", 1, 13, 36, "\n", "\n", "", Finger.R_PINKY, 1.5, label="Enter ↵", is_modifier=True),
    ],
    # Satır 2: Temel Sıra (Home Row)
    [
        KeyDef("CAPS", 2, 0, 66, "", "", "", Finger.L_PINKY, 1.75, label="Caps", is_modifier=True),
        KeyDef("AC01", 2, 1, 38, "u", "U", "û", Finger.L_PINKY, 1.0),
        KeyDef("AC02", 2, 2, 39, "i", "İ", "î", Finger.L_RING, 1.0),
        KeyDef("AC03", 2, 3, 40, "e", "E", "€", Finger.L_MIDDLE, 1.0),
        KeyDef("AC04", 2, 4, 41, "a", "A", "â", Finger.L_INDEX, 1.0, is_home_bump=True),
        KeyDef("AC05", 2, 5, 42, "ü", "Ü", "û", Finger.L_INDEX, 1.0),
        KeyDef("AC06", 2, 6, 43, "t", "T", "₺", Finger.R_INDEX, 1.0),
        KeyDef("AC07", 2, 7, 44, "k", "K", "", Finger.R_INDEX, 1.0, is_home_bump=True),
        KeyDef("AC08", 2, 8, 45, "m", "M", "µ", Finger.R_MIDDLE, 1.0),
        KeyDef("AC09", 2, 9, 46, "l", "L", "", Finger.R_RING, 1.0),
        KeyDef("AC10", 2, 10, 47, "y", "Y", "´", Finger.R_PINKY, 1.0),
        KeyDef("AC11", 2, 11, 48, "ş", "Ş", "#", Finger.R_PINKY, 1.0),
        KeyDef("BKSL", 2, 12, 51, "x", "X", "`", Finger.R_PINKY, 1.0),
        KeyDef("RET_HOME", 2, 13, 36, "\n", "\n", "", Finger.R_PINKY, 1.25, label="↵", is_modifier=True),
    ],
    # Satır 3: Alt Sıra
    [
        KeyDef("LSHF", 3, 0, 50, "", "", "", Finger.L_PINKY, 1.25, label="⇧ Shift", is_modifier=True),
        KeyDef("LSGT", 3, 1, 94, "<", ">", "|", Finger.L_PINKY, 1.0),
        KeyDef("AB01", 3, 2, 52, "j", "J", "«", Finger.L_PINKY, 1.0),
        KeyDef("AB02", 3, 3, 53, "ö", "Ö", "»", Finger.L_RING, 1.0),
        KeyDef("AB03", 3, 4, 54, "v", "V", "“", Finger.L_MIDDLE, 1.0),
        KeyDef("AB04", 3, 5, 55, "c", "C", "¢", Finger.L_INDEX, 1.0),
        KeyDef("AB05", 3, 6, 56, "ç", "Ç", "”", Finger.L_INDEX, 1.0),
        KeyDef("AB06", 3, 7, 57, "z", "Z", "", Finger.R_INDEX, 1.0),
        KeyDef("AB07", 3, 8, 58, "s", "S", "§", Finger.R_MIDDLE, 1.0),
        KeyDef("AB08", 3, 9, 59, "b", "B", "×", Finger.R_RING, 1.0),
        KeyDef("AB09", 3, 10, 60, ".", ":", "÷", Finger.R_PINKY, 1.0),
        KeyDef("AB10", 3, 11, 61, ",", ";", "·", Finger.R_PINKY, 1.0),
        KeyDef("RSHF", 3, 12, 62, "", "", "", Finger.R_PINKY, 2.75, label="Shift ⇧", is_modifier=True),
    ],
    # Satır 4: Boşluk Satırı
    [
        KeyDef("LCTL", 4, 0, 37, "", "", "", Finger.L_PINKY, 1.5, label="Ctrl", is_modifier=True),
        KeyDef("LALT", 4, 1, 64, "", "", "", Finger.THUMB, 1.25, label="Alt", is_modifier=True),
        KeyDef("SPCE", 4, 2, 65, " ", " ", "", Finger.THUMB, 7.25, label="Boşluk"),
        KeyDef("RALT", 4, 3, 108, "", "", "", Finger.THUMB, 1.5, label="AltGr", is_modifier=True),
        KeyDef("RCTL", 4, 4, 105, "", "", "", Finger.R_PINKY, 2.5, label="Ctrl", is_modifier=True),
    ],
]

ALL_KEYS: List[KeyDef] = [k for row in KEYBOARD_ROWS for k in row]
KEY_BY_ID: Dict[str, KeyDef] = {k.id: k for k in ALL_KEYS}

# Karakter -> (KeyDef, need_shift, need_altgr)
CHAR_TO_KEY: Dict[str, Tuple[KeyDef, bool, bool]] = {}
for _k in ALL_KEYS:
    if _k.normal and not _k.is_modifier:
        CHAR_TO_KEY.setdefault(_k.normal, (_k, False, False))
    if _k.shift and not _k.is_modifier and _k.shift != _k.normal:
        CHAR_TO_KEY.setdefault(_k.shift, (_k, True, False))
    if _k.altgr and not _k.is_modifier:
        CHAR_TO_KEY.setdefault(_k.altgr, (_k, False, True))

# Boşluk ve Enter için açık eşlemeler
CHAR_TO_KEY[" "] = (KEY_BY_ID["SPCE"], False, False)
CHAR_TO_KEY["\n"] = (KEY_BY_ID["RET_HOME"], False, False)

# Fiziksel X11/evdev scancode -> KeyDef (Linux Sanal F Klavye modu)
SCANCODE_TO_KEY: Dict[int, KeyDef] = {}
for _k in ALL_KEYS:
    if _k.scancode not in SCANCODE_TO_KEY:
        SCANCODE_TO_KEY[_k.scancode] = _k

# Windows PS/2 Set 1 donanım tarama kodları -> KeyDef (Windows Sanal F Klavye modu)
_WIN_KEY_SCANCODES: Dict[str, int] = {
    "TLDE": 41, "AE01": 2, "AE02": 3, "AE03": 4, "AE04": 5, "AE05": 6,
    "AE06": 7, "AE07": 8, "AE08": 9, "AE09": 10, "AE10": 11, "AE11": 12,
    "AE12": 13, "BKSP": 14,
    "TAB": 15, "AD01": 16, "AD02": 17, "AD03": 18, "AD04": 19, "AD05": 20,
    "AD06": 21, "AD07": 22, "AD08": 23, "AD09": 24, "AD10": 25, "AD11": 26,
    "AD12": 27, "RET_TOP": 28,
    "CAPS": 58, "AC01": 30, "AC02": 31, "AC03": 32, "AC04": 33, "AC05": 34,
    "AC06": 35, "AC07": 36, "AC08": 37, "AC09": 38, "AC10": 39, "AC11": 40,
    "BKSL": 43, "RET_HOME": 28,
    "LSHF": 42, "LSGT": 86, "AB01": 44, "AB02": 45, "AB03": 46, "AB04": 47,
    "AB05": 48, "AB06": 49, "AB07": 50, "AB08": 51, "AB09": 52, "AB10": 53,
    "RSHF": 54,
    "SPCE": 57,
}
WIN_SCANCODE_TO_KEY: Dict[int, KeyDef] = {
    win_sc: KEY_BY_ID[key_id]
    for key_id, win_sc in _WIN_KEY_SCANCODES.items()
    if key_id in KEY_BY_ID
}


def get_opposite_shift_key_id(finger: Finger) -> Optional[str]:
    """Sol el tuşu için sağ Shift, sağ el tuşu için sol Shift önerir."""
    if finger in LEFT_HAND_FINGERS:
        return "RSHF"
    if finger in RIGHT_HAND_FINGERS:
        return "LSHF"
    return None


def get_opposite_shift_finger(finger: Finger) -> Optional[Finger]:
    if finger in LEFT_HAND_FINGERS:
        return Finger.R_PINKY
    if finger in RIGHT_HAND_FINGERS:
        return Finger.L_PINKY
    return None


def get_key_guidance(ch: str) -> Tuple[Optional[KeyDef], bool, bool, List[Finger], str]:
    """Verilen hedef karakter için tuş, değiştirici ve Türkçe parmak rehberi döndürür."""
    info = CHAR_TO_KEY.get(ch)
    if info is None:
        return None, False, False, [], ""

    key_def, need_shift, need_altgr = info
    fingers = [key_def.finger]
    parts = [FINGER_NAMES_TR[key_def.finger]]

    if need_shift:
        shift_finger = get_opposite_shift_finger(key_def.finger)
        if shift_finger is not None:
            fingers.append(shift_finger)
            parts.append(f"{FINGER_NAMES_TR[shift_finger]} (Shift)")
    elif need_altgr:
        fingers.append(Finger.THUMB)
        parts.append("Sağ Başparmak (AltGr)")

    display_char = "Boşluk" if ch == " " else ("Enter" if ch == "\n" else ch)
    instruction = f"{' + '.join(parts)} → {display_char}"
    return key_def, need_shift, need_altgr, fingers, instruction


def resolve_input(
    scancode: int,
    text: str,
    shift_pressed: bool,
    altgr_pressed: bool,
    virtual_f_mode: bool = True,
    platform_name: Optional[str] = None,
) -> Optional[str]:
    """Klavye olayından üretilen Türkçe F karakterini çözümler.

    - virtual_f_mode=True: Fiziksel Q/F klavye fark etmeksizin Linux (X11/evdev)
      veya Windows tarama kodunu doğrudan Türkçe F Klavye karakterine çevirir.
    - virtual_f_mode=False: Sistem klavyesinin (ör. `setxkbmap tr f` veya Windows
      Türkçe F) ürettiği `text` karakterini doğrudan kullanır.
    """
    if not virtual_f_mode:
        if text == "\r":
            return "\n"
        return text if text else None

    plat = platform_name or sys.platform
    is_win = plat == "win32"
    sc_map = WIN_SCANCODE_TO_KEY if is_win else SCANCODE_TO_KEY
    enter_sc = 28 if is_win else 36

    key_def = sc_map.get(scancode)
    if key_def is None or key_def.is_modifier:
        if scancode == enter_sc:  # Return
            return "\n"
        return text if text and len(text) == 1 and ord(text) >= 32 else None

    if altgr_pressed and key_def.altgr:
        return key_def.altgr
    if shift_pressed and key_def.shift:
        return key_def.shift
    return key_def.normal or None


# Türkçe F Klavyede harf bazlı temel küçük harf normalizasyonu (ısı haritası ve istatistik için)
_UPPER_TO_LOWER_TR: Dict[str, str] = {
    "İ": "i",
    "I": "ı",
    "Ğ": "ğ",
    "Ü": "ü",
    "Ş": "ş",
    "Ö": "ö",
    "Ç": "ç",
}


def normalize_key_char(ch: str) -> str:
    """Karakteri istatistik anahtarına (küçük harf veya tuş simgesi) çevirir."""
    if not ch:
        return ""
    if ch in _UPPER_TO_LOWER_TR:
        return _UPPER_TO_LOWER_TR[ch]
    if "A" <= ch <= "Z":
        return chr(ord(ch) + 32)
    info = CHAR_TO_KEY.get(ch)
    if info is not None:
        key_def, _, _ = info
        if key_def.normal:
            return key_def.normal
    return ch
