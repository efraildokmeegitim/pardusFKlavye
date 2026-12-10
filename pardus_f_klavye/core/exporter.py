"""CSV oturum dışa aktarma ve PDF performans karnesi / sınav belgesi üretici."""

from __future__ import annotations

import csv
import html
from datetime import datetime
from pathlib import Path
from typing import Optional

from PyQt6.QtGui import QTextDocument
from PyQt6.QtPrintSupport import QPrinter

from pardus_f_klavye.core.engine import SessionResult
from pardus_f_klavye.core.storage import ProgressStore


def export_sessions_csv(store: ProgressStore, out_path: Path | str) -> Path:
    """Tüm oturum geçmişini UTF-8 BOM CSV olarak kaydeder (Excel / LibreOffice Calc uyumlu)."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sessions = store.get_recent_sessions(limit=5000)

    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow([
            "Tarih",
            "Mod",
            "Oturum",
            "Net KDK",
            "Brüt KDK",
            "Doğruluk (%)",
            "Hata",
            "Süre (sn)",
            "Zabıt Net Kelime",
            "Durum",
        ])
        for s in sessions:
            writer.writerow([
                str(s.get("created_at", "")).replace("T", " "),
                str(s.get("mode", "")),
                str(s.get("title", "")),
                f"{float(s.get('net_wpm', 0.0)):.1f}",
                f"{float(s.get('gross_wpm', 0.0)):.1f}",
                f"{float(s.get('accuracy', 0.0)):.1f}",
                int(s.get("errors", 0)),
                f"{float(s.get('duration_sec', 0.0)):.1f}",
                int(s.get("zabit_net_words", 0)),
                "Başarılı" if s.get("passed") else "Geliştirilebilir",
            ])
    return path


def export_report_pdf(
    store: ProgressStore,
    profile_name: str,
    out_path: Path | str,
    last_result: Optional[SessionResult] = None,
) -> Path:
    """Kullanıcı performans karnesi veya sınav sonuç belgesini PDF olarak üretir."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    summary = store.get_summary_stats()
    sessions = store.get_recent_sessions(limit=15)
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M")

    result_block = ""
    if last_result is not None:
        if last_result.mode == "zabit_exam":
            status = "GEÇTİ (90+ Net Barajı Sağlandı)" if last_result.passed else "BARAJ ALTINDA"
            extra = (
                f"Doğru Kelime: {last_result.zabit_correct_words} | "
                f"Yanlış Kelime: {last_result.zabit_wrong_words} | "
                f"Net Kelime: <b>{last_result.zabit_net_words}</b>"
            )
        else:
            status = "Başarılı" if last_result.passed else "Geliştirilebilir"
            extra = f"En Uzun Seri: {last_result.max_streak}"
        result_block = f"""
        <div style="border:1px solid #0D7C8C;border-radius:8px;padding:12px;margin-bottom:16px;background:#F0FAFB;">
            <h2 style="margin:0 0 6px 0;color:#0D7C8C;">Son Sınav / Oturum Sonucu: {html.escape(status)}</h2>
            <p style="margin:4px 0;"><b>Başlık:</b> {html.escape(last_result.title)}</p>
            <p style="margin:4px 0;"><b>Net Hız:</b> {last_result.net_wpm:.1f} KDK (Brüt {last_result.gross_wpm:.1f}) &nbsp;|&nbsp;
            <b>Doğruluk:</b> %{last_result.accuracy:.1f} &nbsp;|&nbsp; <b>Hata:</b> {last_result.errors}</p>
            <p style="margin:4px 0;">{extra}</p>
        </div>
        """

    rows_html = []
    for s in sessions:
        dt = html.escape(str(s.get("created_at", ""))[:16].replace("T", " "))
        title = html.escape(str(s.get("title", "")))
        nwpm = f"{float(s.get('net_wpm', 0.0)):.1f}"
        acc = f"%{float(s.get('accuracy', 0.0)):.1f}"
        dur = f"{float(s.get('duration_sec', 0.0)):.0f} sn"
        rows_html.append(
            f"<tr><td>{dt}</td><td>{title}</td><td align='right'>{nwpm}</td>"
            f"<td align='right'>{acc}</td><td align='right'>{dur}</td></tr>"
        )

    doc_html = f"""
    <html>
    <body style="font-family:Ubuntu,Segoe UI,DejaVu Sans,sans-serif;color:#141D29;font-size:11pt;">
        <h1 style="color:#0D7C8C;margin-bottom:2px;">Pardus F Klavye — Performans Raporu</h1>
        <p style="color:#475569;margin-top:0;">Öğrenci / Profil: <b>{html.escape(profile_name)}</b> &nbsp;|&nbsp; Tarih: {now_str}</p>
        <hr style="border:none;border-top:1px solid #CBD5E1;margin:12px 0;" />
        {result_block}
        <h3 style="margin-bottom:6px;">Genel Özet</h3>
        <table width="100%" cellpadding="6" cellspacing="0" border="1" style="border-collapse:collapse;border-color:#CBD5E1;">
            <tr style="background:#F1F5F9;">
                <th>Toplam Oturum</th>
                <th>Ortalama KDK</th>
                <th>En Yüksek KDK</th>
                <th>Ortalama Doğruluk</th>
                <th>Tamamlanan Ders</th>
            </tr>
            <tr>
                <td align="center">{summary['total_sessions']}</td>
                <td align="center">{summary['avg_wpm']:.1f}</td>
                <td align="center">{summary['max_wpm']:.1f}</td>
                <td align="center">%{summary['avg_accuracy']:.1f}</td>
                <td align="center">{summary['completed_lessons']} / 24</td>
            </tr>
        </table>

        <h3 style="margin-top:18px;margin-bottom:6px;">Son Oturumlar</h3>
        <table width="100%" cellpadding="5" cellspacing="0" border="1" style="border-collapse:collapse;border-color:#CBD5E1;font-size:10pt;">
            <tr style="background:#F1F5F9;">
                <th align="left">Tarih</th>
                <th align="left">Oturum</th>
                <th align="right">Net KDK</th>
                <th align="right">Doğruluk</th>
                <th align="right">Süre</th>
            </tr>
            {"".join(rows_html) if rows_html else "<tr><td colspan='5' align='center'>Henüz oturum kaydı yok.</td></tr>"}
        </table>
    </body>
    </html>
    """

    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(path))

    doc = QTextDocument()
    doc.setHtml(doc_html)
    doc.print(printer)
    return path
