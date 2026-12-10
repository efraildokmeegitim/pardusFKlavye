"""İstatistikler, günlük hedef, başarı rozetleri, gelişim grafiği, ısı haritası ve dışa aktarma."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pardus_f_klavye.core.curriculum import LESSONS
from pardus_f_klavye.core.exporter import export_report_pdf, export_sessions_csv
from pardus_f_klavye.core.gamification import evaluate_badges, get_today_practice_minutes
from pardus_f_klavye.core.storage import ProgressStore
from pardus_f_klavye.ui.keyboard_widget import KeyboardWidget
from pardus_f_klavye.ui.theme import get_tokens


class TrendChartWidget(QWidget):
    """Son oturumların Net KDK eğrisini çizen QPainter grafiği."""

    def __init__(self, theme_name: str = "dark", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.tokens = get_tokens(theme_name)
        self._sessions: List[Dict] = []
        self.setMinimumHeight(180)

    def set_theme(self, theme_name: str) -> None:
        self.tokens = get_tokens(theme_name)
        self.update()

    def set_sessions(self, sessions: List[Dict]) -> None:
        self._sessions = list(reversed(sessions))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        t = self.tokens

        painter.setPen(QPen(QColor(t["border"]), 1))
        painter.setBrush(QColor(t["bg_surface"]))
        painter.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 14, 14)

        if len(self._sessions) < 2:
            painter.setPen(QColor(t["text_muted"]))
            painter.setFont(QFont("Ubuntu", 12))
            painter.drawText(
                QRectF(0, 0, w, h),
                Qt.AlignmentFlag.AlignCenter,
                "Gelişim grafiği için en az 2 oturum tamamlayın.",
            )
            return

        pad_l, pad_r, pad_t, pad_b = 46.0, 24.0, 24.0, 28.0
        plot_w = max(10.0, w - pad_l - pad_r)
        plot_h = max(10.0, h - pad_t - pad_b)

        wpms = [float(s.get("net_wpm", 0.0)) for s in self._sessions]
        max_wpm = max(40.0, max(wpms) * 1.15)

        painter.setFont(QFont("Ubuntu", 9))
        for step in range(5):
            ratio = step / 4.0
            y = pad_t + plot_h * (1.0 - ratio)
            painter.setPen(QPen(QColor(t["border"]), 1, Qt.PenStyle.DashLine))
            painter.drawLine(QPointF(pad_l, y), QPointF(pad_l + plot_w, y))
            painter.setPen(QColor(t["text_muted"]))
            val = int(max_wpm * ratio)
            painter.drawText(QRectF(6, y - 8, 34, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(val))

        n = len(self._sessions)
        pts: List[QPointF] = []
        for i, wpm in enumerate(wpms):
            x = pad_l + (i / (n - 1)) * plot_w
            y = pad_t + plot_h * (1.0 - min(1.0, wpm / max_wpm))
            pts.append(QPointF(x, y))

        path = QPainterPath()
        path.moveTo(pts[0])
        for p in pts[1:]:
            path.lineTo(p)

        accent = QColor(t["accent"])
        painter.setPen(QPen(accent, 2.5))
        painter.drawPath(path)

        painter.setBrush(accent)
        painter.setPen(QPen(QColor(t["bg_surface"]), 1.5))
        for p in pts:
            painter.drawEllipse(p, 4.0, 4.0)


class AnalyticsView(QWidget):
    """Kullanıcı performans özeti, rozetler, günlük hedef, ısı haritası ve dışa aktarma."""

    start_adaptive_requested = pyqtSignal()

    def __init__(
        self,
        store: ProgressStore,
        theme_name: str = "dark",
        profile_name: str = "Varsayılan Öğrenci",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.store = store
        self.theme_name = theme_name
        self.profile_name = profile_name
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 18, 24, 18)
        outer.setSpacing(12)

        hdr = QHBoxLayout()
        col = QVBoxLayout()
        title = QLabel("Performans, Rozetler ve Tuş Analizi")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Günlük hedefinizi, rozetlerinizi, tuş ısı haritanızı ve raporlarınızı yönetin.")
        subtitle.setObjectName("MutedText")
        col.addWidget(title)
        col.addWidget(subtitle)
        hdr.addLayout(col, 1)

        btn_pdf = QPushButton("📄 PDF Karne İndir")
        btn_pdf.setObjectName("SecondaryBtn")
        btn_pdf.clicked.connect(self._export_pdf)

        btn_csv = QPushButton("📊 CSV Dışa Aktar")
        btn_csv.setObjectName("SecondaryBtn")
        btn_csv.clicked.connect(self._export_csv)

        hdr.addWidget(btn_pdf)
        hdr.addWidget(btn_csv)
        outer.addLayout(hdr)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 4, 8, 16)
        lay.setSpacing(16)

        # 4 KPI Kartı
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self.kpi_avg_wpm = self._make_kpi("ORTALAMA KDK", "0")
        self.kpi_max_wpm = self._make_kpi("EN YÜKSEK KDK", "0")
        self.kpi_acc = self._make_kpi("GENEL DOĞRULUK", "%0")
        self.kpi_done = self._make_kpi("TAMAMLANAN DERS", f"0 / {len(LESSONS)}")
        for frame, _ in (self.kpi_avg_wpm, self.kpi_max_wpm, self.kpi_acc, self.kpi_done):
            kpi_row.addWidget(frame, 1)
        lay.addLayout(kpi_row)

        # Günlük Hedef Kartı
        goal_card = QFrame()
        goal_card.setObjectName("Card")
        g_lay = QVBoxLayout(goal_card)
        g_lay.setContentsMargins(16, 12, 16, 12)
        g_lay.setSpacing(6)
        self.lbl_goal = QLabel("Bugünkü Çalışma: 0 / 15 dk")
        self.lbl_goal.setObjectName("SectionTitle")
        self.bar_goal = QProgressBar()
        self.bar_goal.setMaximum(100)
        self.bar_goal.setFixedHeight(10)
        self.bar_goal.setTextVisible(False)
        g_lay.addWidget(self.lbl_goal)
        g_lay.addWidget(self.bar_goal)
        lay.addWidget(goal_card)

        # Başarı Rozetleri
        lbl_badges = QLabel("Başarı Rozetleri")
        lbl_badges.setObjectName("SectionTitle")
        lay.addWidget(lbl_badges)
        self.badges_host = QWidget()
        self.badges_grid = QGridLayout(self.badges_host)
        self.badges_grid.setContentsMargins(0, 0, 0, 0)
        self.badges_grid.setSpacing(10)
        lay.addWidget(self.badges_host)

        # Gelişim Grafiği
        lbl_chart = QLabel("Hız Gelişim Grafiği (Net KDK)")
        lbl_chart.setObjectName("SectionTitle")
        lay.addWidget(lbl_chart)
        self.chart = TrendChartWidget(theme_name=self.theme_name)
        lay.addWidget(self.chart)

        # Klavye Isı Haritası
        hm_header = QHBoxLayout()
        lbl_hm = QLabel("F Klavye Tuş Doğruluğu Isı Haritası")
        lbl_hm.setObjectName("SectionTitle")
        lbl_hm_legend = QLabel("Yeşil ≥%96  •  Turkuaz ≥%90  •  Kehribar ≥%82  •  Kırmızı <%82")
        lbl_hm_legend.setObjectName("MutedText")
        hm_header.addWidget(lbl_hm)
        hm_header.addStretch(1)
        hm_header.addWidget(lbl_hm_legend)
        lay.addLayout(hm_header)

        self.heatmap_kb = KeyboardWidget(mode="heatmap", theme_name=self.theme_name)
        lay.addWidget(self.heatmap_kb)

        # Zayıf Tuşlar Kartı
        weak_card = QFrame()
        weak_card.setObjectName("Card")
        w_lay = QVBoxLayout(weak_card)
        w_lay.setContentsMargins(18, 14, 18, 14)
        w_lay.setSpacing(10)

        w_top = QHBoxLayout()
        lbl_w = QLabel("En Çok Hata Yapılan / Yavaş Tuşlar")
        lbl_w.setObjectName("SectionTitle")
        btn_drill = QPushButton("Bu Tuşlarla Antrenman Yap →")
        btn_drill.setObjectName("PrimaryBtn")
        btn_drill.clicked.connect(self.start_adaptive_requested.emit)
        w_top.addWidget(lbl_w)
        w_top.addStretch(1)
        w_top.addWidget(btn_drill)
        w_lay.addLayout(w_top)

        self.lbl_weak_list = QLabel("Henüz yeterli tuş verisi toplanmadı.")
        self.lbl_weak_list.setObjectName("MutedText")
        self.lbl_weak_list.setWordWrap(True)
        w_lay.addWidget(self.lbl_weak_list)
        lay.addWidget(weak_card)

        # Son Oturumlar Tablosu
        lbl_hist = QLabel("Son Oturumlar")
        lbl_hist.setObjectName("SectionTitle")
        lay.addWidget(lbl_hist)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Tarih", "Oturum", "Net KDK", "Doğruluk", "Süre"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setMinimumHeight(210)
        lay.addWidget(self.table)

        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

    def _make_kpi(self, label: str, initial: str) -> tuple[QFrame, QLabel]:
        frame = QFrame()
        frame.setObjectName("KpiTile")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(4)
        l_top = QLabel(label)
        l_top.setObjectName("KpiLabel")
        l_val = QLabel(initial)
        l_val.setObjectName("KpiValue")
        lay.addWidget(l_top)
        lay.addWidget(l_val)
        return frame, l_val

    def set_theme(self, theme_name: str) -> None:
        self.theme_name = theme_name
        self.chart.set_theme(theme_name)
        self.heatmap_kb.set_theme(theme_name)

    def set_store(self, store: ProgressStore, profile_name: str) -> None:
        self.store = store
        self.profile_name = profile_name
        self.refresh()

    def refresh(self) -> None:
        summary = self.store.get_summary_stats()
        self.kpi_avg_wpm[1].setText(f"{summary['avg_wpm']:.1f}")
        self.kpi_max_wpm[1].setText(f"{summary['max_wpm']:.1f}")
        self.kpi_acc[1].setText(f"%{summary['avg_accuracy']:.1f}")
        self.kpi_done[1].setText(f"{summary['completed_lessons']} / {len(LESSONS)}  (Seri: {summary['daily_streak']} gün)")

        goal_min = max(5, int(self.store.get_setting("daily_goal_minutes", 15)))
        today_min = get_today_practice_minutes(self.store)
        pct = min(100, int((today_min / goal_min) * 100))
        self.lbl_goal.setText(f"Bugünkü Çalışma Hedefi: {today_min:.1f} / {goal_min} dk (%{pct})")
        self.bar_goal.setValue(pct)

        # Rozetleri güncelle
        while self.badges_grid.count():
            item = self.badges_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        for idx, b in enumerate(evaluate_badges(self.store)):
            card = QFrame()
            card.setObjectName("HeroCard" if b.earned else "Card")
            b_lay = QVBoxLayout(card)
            b_lay.setContentsMargins(10, 8, 10, 8)
            b_lay.setSpacing(2)
            l_t = QLabel(f"{b.icon}  {b.title}")
            l_t.setStyleSheet("font-weight:700;font-size:13px;" + ("" if b.earned else "opacity:0.55;"))
            l_d = QLabel(b.description)
            l_d.setObjectName("MutedText")
            l_d.setWordWrap(True)
            b_lay.addWidget(l_t)
            b_lay.addWidget(l_d)
            self.badges_grid.addWidget(card, idx // 5, idx % 5)

        sessions = self.store.get_recent_sessions(limit=25)
        self.chart.set_sessions(sessions)

        heatmap = self.store.get_key_heatmap()
        self.heatmap_kb.set_heatmap_data(heatmap)

        weak = self.store.get_weak_keys(limit=6)
        if weak:
            lines = [
                f"• '{w['key']}' tuşu: %{w['accuracy']:.1f} doğruluk, "
                f"{int(w['avg_latency_ms'])} ms ort. tepki ({int(w['misses'])} hata)"
                for w in weak
            ]
            self.lbl_weak_list.setText("\n".join(lines))
        else:
            self.lbl_weak_list.setText("Henüz yeterli tuş verisi toplanmadı.")

        self.table.setRowCount(len(sessions))
        for r, s in enumerate(sessions):
            dt = str(s.get("created_at", ""))[:16].replace("T", " ")
            self.table.setItem(r, 0, QTableWidgetItem(dt))
            self.table.setItem(r, 1, QTableWidgetItem(str(s.get("title", ""))))
            self.table.setItem(r, 2, QTableWidgetItem(f"{float(s.get('net_wpm', 0)):.1f}"))
            self.table.setItem(r, 3, QTableWidgetItem(f"%{float(s.get('accuracy', 0)):.1f}"))
            self.table.setItem(r, 4, QTableWidgetItem(f"{float(s.get('duration_sec', 0)):.0f} sn"))

    def _export_pdf(self) -> None:
        out_path, _ = QFileDialog.getSaveFileName(
            self, "PDF Karne Kaydet", str(Path.home() / "pardus-f-klavye-karne.pdf"), "PDF (*.pdf)"
        )
        if not out_path:
            return
        try:
            export_report_pdf(self.store, self.profile_name, out_path)
            QMessageBox.information(self, "Başarılı", f"PDF karne kaydedildi:\n{out_path}")
        except Exception as exc:
            QMessageBox.warning(self, "Hata", f"PDF oluşturulamadı: {exc}")

    def _export_csv(self) -> None:
        out_path, _ = QFileDialog.getSaveFileName(
            self, "CSV Dışa Aktar", str(Path.home() / "pardus-f-klavye-oturumlar.csv"), "CSV (*.csv)"
        )
        if not out_path:
            return
        try:
            export_sessions_csv(self.store, out_path)
            QMessageBox.information(self, "Başarılı", f"CSV dosyası kaydedildi:\n{out_path}")
        except Exception as exc:
            QMessageBox.warning(self, "Hata", f"CSV dışa aktarılamadı: {exc}")
