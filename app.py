#!/usr/bin/env python3
"""Story Splitter — Aplicação desktop autônoma para cortar vídeos em partes de 1 minuto."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QByteArray, QSize, Qt, QThread, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QDragEnterEvent, QDropEvent, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

BASE_DIR = Path(__file__).resolve().parent
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".ts", ".flv"}

# Lucide SVG icon paths (24x24 viewBox, stroke-width 2)
LUCIDE_ICONS: dict[str, str] = {
    "scissors": (
        '<circle cx="6" cy="6" r="3"/>'
        '<path d="M8.12 8.12 12 12"/>'
        '<path d="M20 4 8.12 15.88"/>'
        '<circle cx="6" cy="18" r="3"/>'
        '<path d="M14.8 14.8 20 20"/>'
    ),
    "film": (
        '<rect width="18" height="18" x="3" y="3" rx="2"/>'
        '<path d="M7 3v18"/>'
        '<path d="M3 7.5h4"/>'
        '<path d="M3 12h18"/>'
        '<path d="M3 16.5h4"/>'
        '<path d="M17 3v18"/>'
        '<path d="M17 7.5h4"/>'
        '<path d="M17 16.5h4"/>'
    ),
    "video": (
        '<path d="m16 13 5.223 3.482a.5.5 0 0 0 .777-.416V7.87a.5.5 0 0 0-.752-.432L16 10.5"/>'
        '<rect x="2" y="6" width="14" height="12" rx="2"/>'
    ),
    "folder-open": (
        '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/>'
    ),
    "check-circle": (
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="m9 12 2 2 4-4"/>'
    ),
    "alert-circle": (
        '<circle cx="12" cy="12" r="10"/>'
        '<line x1="12" x2="12" y1="8" y2="12"/>'
        '<line x1="12" x2="12.01" y1="16" y2="16"/>'
    ),
}


def lucide_pixmap(name: str, color: str = "#f3f4f6", size: int = 20) -> QPixmap:
    """Render a Lucide SVG icon into a crisp QPixmap."""
    body = LUCIDE_ICONS[name]
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return pixmap


def lucide_icon(name: str, color: str = "#f3f4f6", size: int = 18) -> QIcon:
    """Create a QIcon from a Lucide SVG icon."""
    return QIcon(lucide_pixmap(name, color=color, size=size))


STYLESHEET = """
QMainWindow, QWidget {
    background-color: #0e0e14;
    color: #f3f4f6;
    font-family: "Inter", sans-serif;
    font-size: 13px;
}
QFrame#Card {
    background-color: #161621;
    border: 1px solid #29293b;
    border-radius: 14px;
}
QFrame#DropZone {
    background-color: #13131d;
    border: 2px dashed #3e3e58;
    border-radius: 14px;
}
QFrame#DropZone[dragOver="true"] {
    background-color: rgba(225, 48, 108, 0.12);
    border-color: #e1306c;
}
QLabel#Title {
    font-size: 20px;
    font-weight: 700;
}
QLabel#Subtitle {
    color: #9ca3af;
    font-size: 13px;
}
QLabel#Muted {
    color: #9ca3af;
    font-size: 12px;
}
QLabel#MetaValue {
    font-size: 14px;
    font-weight: 600;
    color: #ffffff;
}
QComboBox, QSpinBox {
    background-color: #1f1f2e;
    border: 1px solid #323248;
    border-radius: 8px;
    padding: 7px 10px;
    color: #f3f4f6;
}
QComboBox:focus, QSpinBox:focus {
    border-color: #e1306c;
}
QPushButton {
    background-color: #232334;
    border: 1px solid #35354d;
    border-radius: 10px;
    padding: 9px 16px;
    font-weight: 600;
    color: #f3f4f6;
}
QPushButton:hover {
    background-color: #2c2c42;
}
QPushButton:disabled {
    opacity: 0.5;
    color: #6b7280;
}
QPushButton#PrimaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #833ab4, stop:0.55 #e1306c, stop:1 #f77737);
    border: none;
    color: #ffffff;
    font-size: 14px;
    padding: 11px 20px;
}
QPushButton#PrimaryBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #9444c7, stop:0.55 #ec3d78, stop:1 #f9864c);
}
QPushButton#SuccessBtn {
    background-color: #16a34a;
    border: none;
    color: #ffffff;
}
QPushButton#SuccessBtn:hover {
    background-color: #15803d;
}
QProgressBar {
    background-color: #1f1f2e;
    border: 1px solid #2e2e42;
    border-radius: 8px;
    text-align: center;
    height: 18px;
    color: #ffffff;
    font-weight: 600;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #833ab4, stop:0.55 #e1306c, stop:1 #f77737);
    border-radius: 7px;
}
QListWidget {
    background-color: #12121b;
    border: 1px solid #29293b;
    border-radius: 10px;
    padding: 6px;
}
QListWidget::item {
    padding: 8px 10px;
    border-bottom: 1px solid #1e1e2c;
}
QListWidget::item:selected {
    background-color: rgba(225, 48, 108, 0.2);
    border-radius: 6px;
}
"""


def probe_video(file_path: Path) -> dict[str, Any]:
    """Extract video metadata directly from local file using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(file_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "Erro ao executar ffprobe.")

    data = json.loads(proc.stdout or "{}")
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not v_stream:
        raise RuntimeError("Nenhuma trilha de vídeo encontrada no arquivo.")

    duration = float(fmt.get("duration") or v_stream.get("duration") or 0.0)
    width = int(v_stream.get("width") or 0)
    height = int(v_stream.get("height") or 0)
    size_bytes = int(fmt.get("size") or file_path.stat().st_size)

    return {
        "duration": round(duration, 2),
        "width": width,
        "height": height,
        "size_bytes": size_bytes,
    }


def sanitize_stem(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._-")
    return cleaned[:60] or "story"


def format_duration(sec: float) -> str:
    total = round(sec)
    m, s = divmod(total, 60)
    return f"{m}m {s:02d}s"


def format_bytes(size: int) -> str:
    mb = size / (1024 * 1024)
    if mb >= 1024:
        return f"{mb / 1024:.2f} GB"
    return f"{mb:.1f} MB"


class SplitWorker(QThread):
    """Background thread running ffmpeg directly on the local video file."""

    progress_changed = pyqtSignal(int, str)
    finished_ok = pyqtSignal(list, str)
    failed = pyqtSignal(str)

    def __init__(
        self,
        input_path: Path,
        output_dir: Path,
        segment_seconds: int,
        mode: str,
        total_duration: float,
    ) -> None:
        super().__init__()
        self.input_path = input_path
        self.output_dir = output_dir
        self.segment_seconds = segment_seconds
        self.mode = mode
        self.total_duration = max(total_duration, 0.1)
        self._proc: subprocess.Popen[str] | None = None
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()

    def run(self) -> None:
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            stem = sanitize_stem(self.input_path.stem)
            output_pattern = str(self.output_dir / f"{stem}_parte_%03d.mp4")

            if self.mode == "fast":
                cmd = [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(self.input_path),
                    "-c",
                    "copy",
                    "-map",
                    "0:v:0",
                    "-map",
                    "0:a:0?",
                    "-f",
                    "segment",
                    "-segment_time",
                    str(self.segment_seconds),
                    "-reset_timestamps",
                    "1",
                    "-movflags",
                    "+faststart",
                    "-progress",
                    "pipe:1",
                    "-nostats",
                    output_pattern,
                ]
            else:
                cmd = [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(self.input_path),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "20",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "128k",
                    "-map",
                    "0:v:0",
                    "-map",
                    "0:a:0?",
                    "-force_key_frames",
                    f"expr:gte(t,n_forced*{self.segment_seconds})",
                    "-f",
                    "segment",
                    "-segment_time",
                    str(self.segment_seconds),
                    "-reset_timestamps",
                    "1",
                    "-movflags",
                    "+faststart",
                    "-progress",
                    "pipe:1",
                    "-nostats",
                    output_pattern,
                ]

            self.progress_changed.emit(0, "Iniciando corte com ffmpeg...")
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )

            if self._proc.stdout is not None:
                for line in self._proc.stdout:
                    if self._cancelled:
                        break
                    line = line.strip()
                    if line.startswith("out_time_us="):
                        try:
                            out_us = int(line.split("=", 1)[1])
                            pct = min(99, max(0, int((out_us / 1_000_000.0) / self.total_duration * 100)))
                            self.progress_changed.emit(pct, f"Processando vídeo... {pct}%")
                        except ValueError:
                            pass

            stderr_out = self._proc.stderr.read() if self._proc.stderr else ""
            ret = self._proc.wait()

            if self._cancelled:
                self.failed.emit("Corte cancelado pelo usuário.")
                return
            if ret != 0:
                self.failed.emit(f"ffmpeg falhou (código {ret}):\n{stderr_out[-500:]}")
                return

            parts = sorted(self.output_dir.glob(f"{stem}_parte_*.mp4"))
            if not parts:
                self.failed.emit("Nenhuma parte foi gerada.")
                return

            results = []
            for idx, p in enumerate(parts, start=1):
                try:
                    meta = probe_video(p)
                    dur = meta["duration"]
                    size = meta["size_bytes"]
                except Exception:
                    dur = 0.0
                    size = p.stat().st_size
                results.append({"index": idx, "path": p, "duration": dur, "size_bytes": size})

            self.progress_changed.emit(100, "Concluído!")
            self.finished_ok.emit(results, str(self.output_dir))
        except Exception as exc:
            self.failed.emit(str(exc))


class DropZoneFrame(QFrame):
    """Drag-and-drop area accepting local video files directly."""

    file_dropped = pyqtSignal(Path)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(140)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)

        icon = QLabel()
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setPixmap(lucide_pixmap("film", color="#e1306c", size=38))
        icon.setStyleSheet("background: transparent;")

        title = QLabel("Arraste e solte seu vídeo aqui")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: 700; background: transparent;")

        hint = QLabel("ou clique para escolher um arquivo local (MP4, MOV, MKV, WEBM...)")
        hint.setObjectName("Muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("background: transparent;")

        layout.addWidget(icon)
        layout.addWidget(title)
        layout.addWidget(hint)

    def _extract_video_path(self, event: QDragEnterEvent | QDropEvent) -> Path | None:
        mime = event.mimeData()
        if not mime.hasUrls():
            return None
        for url in mime.urls():
            if url.isLocalFile():
                p = Path(url.toLocalFile())
                if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS:
                    return p
        return None

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._extract_video_path(event) is not None:
            self.setProperty("dragOver", True)
            self.style().polish(self)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: Any) -> None:
        self.setProperty("dragOver", False)
        self.style().polish(self)

    def dropEvent(self, event: QDropEvent) -> None:
        self.setProperty("dragOver", False)
        self.style().polish(self)
        path = self._extract_video_path(event)
        if path is not None:
            self.file_dropped.emit(path)
            event.acceptProposedAction()

    def mousePressEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            file_str, _ = QFileDialog.getOpenFileName(
                self,
                "Selecionar vídeo",
                str(Path.home()),
                "Vídeos (*.mp4 *.mov *.mkv *.webm *.avi *.m4v);;Todos os arquivos (*)",
            )
            if file_str:
                self.file_dropped.emit(Path(file_str))


class StorySplitterWindow(QMainWindow):
    """Main standalone desktop window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Story Splitter — Cortar Vídeos para Stories (1 min)")
        icon_path = BASE_DIR / "icon.svg"
        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(780, 700)
        self.setMinimumSize(640, 580)

        self.current_file: Path | None = None
        self.current_meta: dict[str, Any] | None = None
        self.output_dir: Path | None = None
        self.worker: SplitWorker | None = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        # Header
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        header_icon = QLabel()
        header_icon.setPixmap(lucide_pixmap("scissors", color="#e1306c", size=24))
        title_col = QVBoxLayout()
        title_lbl = QLabel("Story Splitter")
        title_lbl.setObjectName("Title")
        sub_lbl = QLabel("Aplicação local autônoma • Sem upload • Salva direto no seu computador")
        sub_lbl.setObjectName("Subtitle")
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)
        header_row.addWidget(header_icon)
        header_row.addLayout(title_col)
        header_row.addStretch()
        root.addLayout(header_row)

        # Drop zone
        self.dropzone = DropZoneFrame()
        self.dropzone.file_dropped.connect(self.load_video)
        root.addWidget(self.dropzone)

        # Config card
        self.config_card = QFrame()
        self.config_card.setObjectName("Card")
        cfg_layout = QVBoxLayout(self.config_card)
        cfg_layout.setContentsMargins(16, 14, 16, 14)
        cfg_layout.setSpacing(12)

        file_row = QHBoxLayout()
        file_row.setSpacing(8)
        self.file_icon_lbl = QLabel()
        self.file_icon_lbl.setPixmap(lucide_pixmap("video", color="#9ca3af", size=18))
        self.file_label = QLabel("Nenhum vídeo selecionado")
        self.file_label.setStyleSheet("font-size: 14px; font-weight: 700;")
        self.file_label.setWordWrap(True)
        file_row.addWidget(self.file_icon_lbl)
        file_row.addWidget(self.file_label, 1)
        cfg_layout.addLayout(file_row)

        meta_row = QHBoxLayout()
        self.dur_lbl = QLabel("Duração: --")
        self.res_lbl = QLabel("Resolução: --")
        self.size_lbl = QLabel("Tamanho: --")
        self.est_lbl = QLabel("Partes: --")
        for lbl in (self.dur_lbl, self.res_lbl, self.size_lbl, self.est_lbl):
            lbl.setObjectName("MetaValue")
            meta_row.addWidget(lbl)
        cfg_layout.addLayout(meta_row)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(12)

        dur_col = QVBoxLayout()
        dur_title = QLabel("Duração por Story (segundos)")
        dur_title.setObjectName("Muted")
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(5, 600)
        self.duration_spin.setValue(60)
        self.duration_spin.setSuffix(" s")
        self.duration_spin.valueChanged.connect(self.update_estimate)
        dur_col.addWidget(dur_title)
        dur_col.addWidget(self.duration_spin)
        controls_row.addLayout(dur_col)

        mode_col = QVBoxLayout()
        mode_title = QLabel("Modo de corte")
        mode_title.setObjectName("Muted")
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Preciso (H.264/AAC — Recomendado p/ Instagram)", "accurate")
        self.mode_combo.addItem("Rápido (Sem re-encode — Instantâneo)", "fast")
        mode_col.addWidget(mode_title)
        mode_col.addWidget(self.mode_combo, 1)
        controls_row.addLayout(mode_col, 2)
        cfg_layout.addLayout(controls_row)

        out_row = QHBoxLayout()
        self.out_label = QLabel("Pasta de saída: --")
        self.out_label.setObjectName("Muted")
        self.out_label.setWordWrap(True)
        self.choose_out_btn = QPushButton("Alterar pasta...")
        self.choose_out_btn.clicked.connect(self.choose_output_dir)
        out_row.addWidget(self.out_label, 1)
        out_row.addWidget(self.choose_out_btn)
        cfg_layout.addLayout(out_row)

        btn_row = QHBoxLayout()
        self.split_btn = QPushButton("Cortar Vídeo em Partes")
        self.split_btn.setIcon(lucide_icon("scissors", color="#ffffff", size=18))
        self.split_btn.setIconSize(QSize(18, 18))
        self.split_btn.setObjectName("PrimaryBtn")
        self.split_btn.setEnabled(False)
        self.split_btn.clicked.connect(self.start_split)
        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self.cancel_split)
        btn_row.addWidget(self.split_btn, 1)
        btn_row.addWidget(self.cancel_btn)
        cfg_layout.addLayout(btn_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_lbl = QLabel("")
        self.status_lbl.setObjectName("Muted")
        self.status_lbl.setVisible(False)
        cfg_layout.addWidget(self.progress_bar)
        cfg_layout.addWidget(self.status_lbl)

        root.addWidget(self.config_card)

        # Results card
        self.results_card = QFrame()
        self.results_card.setObjectName("Card")
        self.results_card.setVisible(False)
        res_layout = QVBoxLayout(self.results_card)
        res_layout.setContentsMargins(16, 14, 16, 14)
        res_layout.setSpacing(10)

        res_header = QHBoxLayout()
        res_header.setSpacing(8)
        self.res_icon = QLabel()
        self.res_icon.setPixmap(lucide_pixmap("check-circle", color="#22c55e", size=20))
        self.res_title = QLabel("Partes geradas")
        self.res_title.setStyleSheet("font-size: 15px; font-weight: 700;")
        self.open_folder_btn = QPushButton("Abrir Pasta")
        self.open_folder_btn.setIcon(lucide_icon("folder-open", color="#ffffff", size=17))
        self.open_folder_btn.setIconSize(QSize(17, 17))
        self.open_folder_btn.setObjectName("SuccessBtn")
        self.open_folder_btn.clicked.connect(self.open_output_folder)
        res_header.addWidget(self.res_icon)
        res_header.addWidget(self.res_title)
        res_header.addStretch()
        res_header.addWidget(self.open_folder_btn)
        res_layout.addLayout(res_header)

        self.parts_list = QListWidget()
        self.parts_list.itemDoubleClicked.connect(self.open_part_file)
        res_layout.addWidget(self.parts_list)

        root.addWidget(self.results_card, 1)

    def load_video(self, path: Path) -> None:
        if not path.is_file():
            QMessageBox.warning(self, "Arquivo inválido", "O arquivo selecionado não existe.")
            return
        try:
            meta = probe_video(path)
        except Exception as exc:
            QMessageBox.critical(self, "Erro ao ler vídeo", str(exc))
            return

        self.current_file = path
        self.current_meta = meta
        self.output_dir = path.parent / f"{sanitize_stem(path.stem)}_stories"

        self.file_icon_lbl.setPixmap(lucide_pixmap("video", color="#e1306c", size=18))
        self.file_label.setText(path.name)
        self.dur_lbl.setText(f"Duração: {format_duration(meta['duration'])}")
        res_text = f"{meta['width']}×{meta['height']}" if meta["width"] and meta["height"] else "--"
        self.res_lbl.setText(f"Resolução: {res_text}")
        self.size_lbl.setText(f"Tamanho: {format_bytes(meta['size_bytes'])}")
        self.out_label.setText(f"Pasta de saída: {self.output_dir}")
        self.update_estimate()

        self.split_btn.setEnabled(True)
        self.results_card.setVisible(False)

    def update_estimate(self) -> None:
        if not self.current_meta:
            return
        dur = self.current_meta["duration"]
        seg = self.duration_spin.value()
        count = max(1, int((dur + seg - 0.01) // seg))
        self.est_lbl.setText(f"Partes: ~{count}")

    def choose_output_dir(self) -> None:
        start_dir = str(self.output_dir or Path.home())
        chosen = QFileDialog.getExistingDirectory(self, "Escolher pasta de saída", start_dir)
        if chosen:
            self.output_dir = Path(chosen)
            self.out_label.setText(f"Pasta de saída: {self.output_dir}")

    def start_split(self) -> None:
        if not self.current_file or not self.current_meta or not self.output_dir:
            return

        self.split_btn.setEnabled(False)
        self.choose_out_btn.setEnabled(False)
        self.cancel_btn.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.status_lbl.setText("Preparando...")
        self.status_lbl.setVisible(True)
        self.results_card.setVisible(False)

        self.worker = SplitWorker(
            input_path=self.current_file,
            output_dir=self.output_dir,
            segment_seconds=self.duration_spin.value(),
            mode=self.mode_combo.currentData(),
            total_duration=self.current_meta["duration"],
        )
        self.worker.progress_changed.connect(self.on_progress)
        self.worker.finished_ok.connect(self.on_finished)
        self.worker.failed.connect(self.on_failed)
        self.worker.start()

    def cancel_split(self) -> None:
        if self.worker:
            self.worker.cancel()

    def on_progress(self, pct: int, msg: str) -> None:
        self.progress_bar.setValue(pct)
        self.status_lbl.setText(msg)

    def on_finished(self, results: list[dict[str, Any]], out_dir: str) -> None:
        self.split_btn.setEnabled(True)
        self.choose_out_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.status_lbl.setText(f"{len(results)} partes salvas em {out_dir}")

        self.parts_list.clear()
        total = len(results)
        for part in results:
            p: Path = part["path"]
            text = (
                f"Parte {part['index']:02d}/{total:02d}  —  {p.name}   "
                f"({format_duration(part['duration'])} • {format_bytes(part['size_bytes'])})"
            )
            item = QListWidgetItem(lucide_icon("video", color="#9ca3af", size=16), text)
            item.setData(Qt.ItemDataRole.UserRole, str(p))
            self.parts_list.addItem(item)

        self.res_title.setText(f"{total} {'parte pronta' if total == 1 else 'partes prontas'} (duplo clique para abrir)")
        self.results_card.setVisible(True)

    def on_failed(self, err: str) -> None:
        self.split_btn.setEnabled(True)
        self.choose_out_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.progress_bar.setVisible(False)
        self.status_lbl.setText(f"Erro: {err}")
        QMessageBox.warning(self, "Aviso", err)

    def open_output_folder(self) -> None:
        if self.output_dir and self.output_dir.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.output_dir)))

    def open_part_file(self, item: QListWidgetItem) -> None:
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if file_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))


def main() -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        app = QApplication(sys.argv)
        QMessageBox.critical(None, "Dependência ausente", "ffmpeg e ffprobe precisam estar instalados no sistema.")
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setFont(QFont("Inter", 10))
    app.setStyleSheet(STYLESHEET)
    icon_path = BASE_DIR / "icon.svg"
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = StorySplitterWindow()
    window.show()

    if len(sys.argv) > 1:
        arg_path = Path(sys.argv[1])
        if arg_path.is_file():
            window.load_video(arg_path)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
