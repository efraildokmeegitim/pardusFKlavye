"""Stüdyo kalitesinde Koyu ve Açık tema tasarım tokenları (WCAG AA uyumlu)."""

from __future__ import annotations

from typing import Dict
from PyQt6.QtWidgets import QApplication


DARK_TOKENS: Dict[str, str] = {
    "name": "dark",
    "bg_app": "#0F141B",
    "bg_rail": "#131A24",
    "bg_surface": "#18212E",
    "bg_elevated": "#1F2B3B",
    "bg_input": "#121821",
    "border": "#2A384C",
    "border_strong": "#3B4E68",
    "text_primary": "#EEF2F7",
    "text_secondary": "#9FB0C7",
    "text_muted": "#6E819B",
    "accent": "#22B8CF",
    "accent_hover": "#3BC9DB",
    "accent_soft": "#12343D",
    "accent_text": "#0B1117",
    "amber": "#F59E0B",
    "amber_soft": "#36270B",
    "success": "#10B981",
    "success_soft": "#0D3329",
    "danger": "#F43F5E",
    "danger_soft": "#3B121D",
    "key_bg": "#1D2836",
    "key_border": "#314258",
    "key_text": "#E6EDF6",
    "key_subtext": "#8597B0",
}

LIGHT_TOKENS: Dict[str, str] = {
    "name": "light",
    "bg_app": "#F4F6F9",
    "bg_rail": "#EBEEF3",
    "bg_surface": "#FFFFFF",
    "bg_elevated": "#F8FAFC",
    "bg_input": "#FFFFFF",
    "border": "#D9E1EC",
    "border_strong": "#B8C4D4",
    "text_primary": "#141D29",
    "text_secondary": "#475569",
    "text_muted": "#7A899E",
    "accent": "#0D7C8C",
    "accent_hover": "#0A6674",
    "accent_soft": "#E0F4F7",
    "accent_text": "#FFFFFF",
    "amber": "#D97706",
    "amber_soft": "#FEF3C7",
    "success": "#059669",
    "success_soft": "#D1FAE5",
    "danger": "#DC2626",
    "danger_soft": "#FEE2E2",
    "key_bg": "#FFFFFF",
    "key_border": "#CBD5E1",
    "key_text": "#1E293B",
    "key_subtext": "#64748B",
}

HIGH_CONTRAST_TOKENS: Dict[str, str] = {
    "name": "high_contrast",
    "bg_app": "#000000",
    "bg_rail": "#080808",
    "bg_surface": "#0E0E0E",
    "bg_elevated": "#181818",
    "bg_input": "#000000",
    "border": "#FFFFFF",
    "border_strong": "#FFD60A",
    "text_primary": "#FFFFFF",
    "text_secondary": "#F1F5F9",
    "text_muted": "#CBD5E1",
    "accent": "#FFD60A",
    "accent_hover": "#FFE45E",
    "accent_soft": "#2B2400",
    "accent_text": "#000000",
    "amber": "#FFD60A",
    "amber_soft": "#2B2400",
    "success": "#00F5D4",
    "success_soft": "#002B25",
    "danger": "#FF4D6D",
    "danger_soft": "#33000D",
    "key_bg": "#111111",
    "key_border": "#FFFFFF",
    "key_text": "#FFFFFF",
    "key_subtext": "#E2E8F0",
}


def get_tokens(theme_name: str) -> Dict[str, str]:
    if theme_name == "light":
        return LIGHT_TOKENS
    if theme_name == "high_contrast":
        return HIGH_CONTRAST_TOKENS
    return DARK_TOKENS


def build_stylesheet(tokens: Dict[str, str]) -> str:
    t = tokens
    return f"""
    QMainWindow, QWidget {{
        background-color: {t["bg_app"]};
        color: {t["text_primary"]};
        font-family: "Ubuntu", "Cantarell", "Segoe UI", "DejaVu Sans", sans-serif;
        font-size: 14px;
    }}

    QFrame#NavRail {{
        background-color: {t["bg_rail"]};
        border-right: 1px solid {t["border"]};
    }}

    QLabel#BrandTitle {{
        font-size: 16px;
        font-weight: 700;
        color: {t["text_primary"]};
    }}

    QLabel#BrandSub {{
        font-size: 11px;
        color: {t["text_muted"]};
    }}

    QPushButton#NavBtn {{
        background-color: transparent;
        color: {t["text_secondary"]};
        border: none;
        border-radius: 10px;
        padding: 11px 14px;
        text-align: left;
        font-size: 14px;
        font-weight: 500;
    }}
    QPushButton#NavBtn:hover {{
        background-color: {t["bg_elevated"]};
        color: {t["text_primary"]};
    }}
    QPushButton#NavBtn[active="true"] {{
        background-color: {t["accent_soft"]};
        color: {t["accent"]};
        font-weight: 700;
        border-left: 3px solid {t["accent"]};
    }}

    QFrame#Card {{
        background-color: {t["bg_surface"]};
        border: 1px solid {t["border"]};
        border-radius: 14px;
    }}

    QFrame#HeroCard {{
        background-color: {t["bg_surface"]};
        border: 1px solid {t["accent"]};
        border-radius: 16px;
    }}

    QFrame#KpiTile {{
        background-color: {t["bg_surface"]};
        border: 1px solid {t["border"]};
        border-radius: 12px;
    }}

    QLabel#PageTitle {{
        font-size: 24px;
        font-weight: 700;
        color: {t["text_primary"]};
    }}

    QLabel#SectionTitle {{
        font-size: 16px;
        font-weight: 700;
        color: {t["text_primary"]};
    }}

    QLabel#MutedText {{
        color: {t["text_secondary"]};
        font-size: 13px;
    }}

    QLabel#KpiValue {{
        font-size: 22px;
        font-weight: 700;
        color: {t["text_primary"]};
    }}

    QLabel#KpiLabel {{
        font-size: 11px;
        font-weight: 600;
        color: {t["text_muted"]};
        text-transform: uppercase;
    }}

    QPushButton#PrimaryBtn {{
        background-color: {t["accent"]};
        color: {t["accent_text"]};
        border: none;
        border-radius: 10px;
        padding: 10px 18px;
        font-weight: 700;
        font-size: 13px;
    }}
    QPushButton#PrimaryBtn:hover {{
        background-color: {t["accent_hover"]};
    }}

    QPushButton#SecondaryBtn {{
        background-color: {t["bg_elevated"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
        padding: 8px 14px;
        font-weight: 600;
        font-size: 13px;
    }}
    QPushButton#SecondaryBtn:hover {{
        border-color: {t["accent"]};
    }}

    QPushButton#DangerBtn {{
        background-color: {t["danger_soft"]};
        color: {t["danger"]};
        border: 1px solid {t["danger"]};
        border-radius: 10px;
        padding: 8px 14px;
        font-weight: 600;
        font-size: 13px;
    }}

    QPushButton#PillToggle {{
        background-color: {t["bg_elevated"]};
        color: {t["text_secondary"]};
        border: 1px solid {t["border"]};
        border-radius: 16px;
        padding: 6px 12px;
        font-size: 12px;
        font-weight: 600;
    }}
    QPushButton#PillToggle:checked {{
        background-color: {t["accent_soft"]};
        color: {t["accent"]};
        border-color: {t["accent"]};
    }}

    QComboBox, QSpinBox, QPlainTextEdit, QTextEdit, QLineEdit {{
        background-color: {t["bg_input"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
        padding: 8px 12px;
    }}
    QComboBox:focus, QSpinBox:focus, QPlainTextEdit:focus, QLineEdit:focus {{
        border-color: {t["accent"]};
    }}

    QScrollArea {{
        border: none;
        background-color: transparent;
    }}

    QTableWidget {{
        background-color: {t["bg_surface"]};
        border: 1px solid {t["border"]};
        border-radius: 12px;
        gridline-color: {t["border"]};
    }}
    QHeaderView::section {{
        background-color: {t["bg_elevated"]};
        color: {t["text_secondary"]};
        border: none;
        border-bottom: 1px solid {t["border"]};
        padding: 8px;
        font-weight: 700;
        font-size: 12px;
    }}

    QListWidget {{
        background-color: {t["bg_input"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
        padding: 4px;
    }}
    QListWidget::item {{
        padding: 7px 10px;
        border-radius: 6px;
    }}
    QListWidget::item:selected {{
        background-color: {t["accent_soft"]};
        color: {t["accent"]};
        font-weight: 700;
    }}

    QTabWidget::pane {{
        border: none;
    }}
    QTabBar::tab {{
        background-color: {t["bg_elevated"]};
        color: {t["text_secondary"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
        padding: 8px 18px;
        margin-right: 8px;
        font-weight: 600;
    }}
    QTabBar::tab:selected {{
        background-color: {t["accent_soft"]};
        color: {t["accent"]};
        border-color: {t["accent"]};
    }}
    """


def apply_theme(app: QApplication, theme_name: str) -> Dict[str, str]:
    tokens = get_tokens(theme_name)
    app.setStyleSheet(build_stylesheet(tokens))
    return tokens
