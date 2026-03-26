#!/usr/bin/env python3
"""
剪映批量替换工具 v1.0
单文件版本，方便 PyInstaller 打包。
"""

import sys
import os
import json
import traceback

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit, QFileDialog,
    QListWidget, QListWidgetItem, QProgressBar, QGroupBox,
    QCheckBox, QComboBox, QMessageBox, QAbstractItemView,
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QDragEnterEvent, QDropEvent

import pyJianYingDraft as draft
from pyJianYingDraft import (
    DraftFolder, VideoMaterial, TrackType,
    ShrinkMode, ExtendMode,
)

VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.webm'}

# 配置文件路径（exe 同目录下）
if getattr(sys, 'frozen', False):
    _APP_DIR = os.path.dirname(sys.executable)
else:
    _APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(_APP_DIR, "config.json")


# ============================================================
#  后台工作线程
# ============================================================

class BatchWorker(QThread):
    progress = pyqtSignal(int, int, str)
    log = pyqtSignal(str)
    finished_signal = pyqtSignal(int, int)
    error = pyqtSignal(str)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            self._do_work()
        except Exception as e:
            self.error.emit(f"严重错误: {e}\n{traceback.format_exc()}")

    def _do_work(self):
        cfg = self.config
        draft_folder_path = cfg["draft_folder"]
        template_name = cfg["template_name"]
        video_files = cfg["video_files"]
        output_folder = cfg.get("output_folder", "")
        auto_export = cfg.get("auto_export", False)
        prefix = cfg.get("prefix", "batch")
        export_resolution = cfg.get("resolution", None)
        export_framerate = cfg.get("framerate", None)

        total = len(video_files)
        success_count = 0
        fail_count = 0
        generated_draft_names = []

        self.log.emit("===== 开始批量处理 =====")
        self.log.emit(f"草稿文件夹: {draft_folder_path}")
        self.log.emit(f"模板草稿: {template_name}")
        self.log.emit(f"视频数量: {total}")
        if output_folder:
            self.log.emit(f"输出目录: {output_folder}")
        self.log.emit("")

        folder = DraftFolder(draft_folder_path)

        # ===== 阶段1: 批量生成草稿 =====
        self.log.emit("--- 阶段1: 生成草稿 ---")
        for i, video_path in enumerate(video_files):
            if self._is_cancelled:
                self.log.emit("\n用户取消操作。")
                break

            video_name = os.path.splitext(os.path.basename(video_path))[0]
            new_draft_name = f"{prefix}_{i + 1:03d}_{video_name}"
            self.progress.emit(i, total, f"生成草稿: {video_name}")
            self.log.emit(f"[{i + 1}/{total}] {os.path.basename(video_path)}")

            try:
                script = folder.duplicate_as_template(
                    template_name, new_draft_name, allow_replace=True
                )
                video_track = script.get_imported_track(TrackType.video, index=0)
                new_material = VideoMaterial(video_path)
                self.log.emit(f"  素材时长: {new_material.duration / 1000000:.2f}s")

                script.replace_material_by_seg(
                    video_track, 0, new_material,
                    handle_shrink=ShrinkMode.cut_tail,
                    handle_extend=ExtendMode.cut_material_tail,
                )
                script.save()
                self.log.emit(f"  -> 草稿生成成功: {new_draft_name}")
                success_count += 1
                generated_draft_names.append(new_draft_name)
            except Exception as e:
                self.log.emit(f"  -> 失败: {e}")
                fail_count += 1

        self.log.emit(f"\n草稿生成完成: 成功 {success_count}, 失败 {fail_count}")

        # ===== 阶段2: 自动导出（可选） =====
        if auto_export and generated_draft_names and not self._is_cancelled:
            self._do_export(
                generated_draft_names, output_folder,
                export_resolution, export_framerate,
            )

        self.log.emit("\n===== 全部完成 =====")
        self.finished_signal.emit(success_count, fail_count)

    def _do_export(self, draft_names, output_folder, resolution, framerate):
        self.log.emit("\n--- 阶段2: 自动导出 ---")
        self.log.emit("正在连接剪映 (请确保剪映已打开且在目录页)...")

        try:
            ctrl = draft.JianyingController()
        except Exception as e:
            self.log.emit(f"错误: 无法连接到剪映: {e}")
            return

        os.makedirs(output_folder, exist_ok=True)
        export_total = len(draft_names)
        export_success = 0

        for i, name in enumerate(draft_names):
            if self._is_cancelled:
                self.log.emit("\n用户取消导出。")
                break

            output_path = os.path.join(output_folder, f"{name}.mp4")
            self.progress.emit(i, export_total, f"导出: {name}")
            self.log.emit(f"[{i + 1}/{export_total}] 导出: {name}")

            try:
                kwargs = {}
                if resolution:
                    kwargs["resolution"] = resolution
                if framerate:
                    kwargs["framerate"] = framerate
                ctrl.export_draft(name, output_path, **kwargs)
                self.log.emit(f"  -> 导出成功")
                export_success += 1
            except Exception as e:
                self.log.emit(f"  -> 导出失败: {e}")

        self.log.emit(f"\n导出完成: 成功 {export_success}/{export_total}")


# ============================================================
#  支持拖拽的文件列表
# ============================================================

class DropListWidget(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isfile(path):
                if os.path.splitext(path)[1].lower() in VIDEO_EXTENSIONS:
                    files.append(path)
            elif os.path.isdir(path):
                for f in sorted(os.listdir(path)):
                    if os.path.splitext(f)[1].lower() in VIDEO_EXTENSIONS:
                        files.append(os.path.join(path, f))

        existing = {self.item(i).data(Qt.UserRole) for i in range(self.count())}
        for f in files:
            if f not in existing:
                item = QListWidgetItem(os.path.basename(f))
                item.setData(Qt.UserRole, f)
                item.setToolTip(f)
                self.addItem(item)


# ============================================================
#  主窗口
# ============================================================

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker = None
        self._init_ui()
        self._load_config()

    # ---------- UI 构建 ----------

    def _init_ui(self):
        self.setWindowTitle("剪映批量替换工具 v1.0")
        self.setMinimumSize(800, 700)
        self.resize(900, 750)

        central = QWidget()
        self.setCentralWidget(central)
        lay = QVBoxLayout(central)
        lay.setSpacing(8)
        lay.setContentsMargins(12, 12, 12, 12)

        # --- 模板设置 ---
        grp = QGroupBox("模板设置")
        g = QGridLayout(grp)

        g.addWidget(QLabel("草稿文件夹:"), 0, 0)
        self.draft_folder_edit = QLineEdit()
        self.draft_folder_edit.setPlaceholderText(
            "选择剪映草稿文件夹，通常在 JianyingPro Drafts 或 剪映设置→草稿位置"
        )
        g.addWidget(self.draft_folder_edit, 0, 1)
        b = QPushButton("浏览...")
        b.setFixedWidth(80)
        b.clicked.connect(self._browse_draft_folder)
        g.addWidget(b, 0, 2)

        g.addWidget(QLabel("模板草稿:"), 1, 0)
        self.template_combo = QComboBox()
        self.template_combo.setMinimumWidth(200)
        g.addWidget(self.template_combo, 1, 1)
        b = QPushButton("刷新")
        b.setFixedWidth(80)
        b.clicked.connect(self._refresh_templates)
        g.addWidget(b, 1, 2)

        lay.addWidget(grp)

        # --- 素材列表 ---
        grp = QGroupBox("替换素材 (拖拽视频文件/文件夹到此处，或点击添加)")
        v = QVBoxLayout(grp)

        self.file_list = DropListWidget()
        self.file_list.setMinimumHeight(180)
        v.addWidget(self.file_list)

        h = QHBoxLayout()
        for label, slot in [
            ("添加文件", self._add_files),
            ("添加文件夹", self._add_folder),
            ("移除选中", self._remove_selected),
            ("清空列表", self.file_list.clear),
        ]:
            b = QPushButton(label)
            b.clicked.connect(slot)
            h.addWidget(b)

        h.addStretch()
        self.file_count_label = QLabel("共 0 个文件")
        h.addWidget(self.file_count_label)
        v.addLayout(h)

        self.file_list.model().rowsInserted.connect(self._update_count)
        self.file_list.model().rowsRemoved.connect(self._update_count)

        lay.addWidget(grp)

        # --- 输出设置 ---
        grp = QGroupBox("输出设置")
        g = QGridLayout(grp)

        g.addWidget(QLabel("输出文件夹:"), 0, 0)
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("导出视频的保存位置（不开启自动导出时可不填）")
        g.addWidget(self.output_edit, 0, 1)
        b = QPushButton("浏览...")
        b.setFixedWidth(80)
        b.clicked.connect(self._browse_output)
        g.addWidget(b, 0, 2)

        g.addWidget(QLabel("草稿前缀:"), 1, 0)
        self.prefix_edit = QLineEdit("batch")
        self.prefix_edit.setMaximumWidth(200)
        g.addWidget(self.prefix_edit, 1, 1)

        h = QHBoxLayout()
        self.auto_export_cb = QCheckBox("自动导出视频 (需要剪映5.9已打开在目录页)")
        h.addWidget(self.auto_export_cb)
        h.addSpacing(20)
        h.addWidget(QLabel("分辨率:"))
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(["1080P", "4K", "2K", "720P", "480P"])
        self.resolution_combo.setFixedWidth(80)
        h.addWidget(self.resolution_combo)
        h.addSpacing(10)
        h.addWidget(QLabel("帧率:"))
        self.framerate_combo = QComboBox()
        self.framerate_combo.addItems(["60fps", "30fps", "25fps", "24fps"])
        self.framerate_combo.setFixedWidth(80)
        h.addWidget(self.framerate_combo)
        h.addStretch()
        g.addLayout(h, 2, 0, 1, 3)

        lay.addWidget(grp)

        # --- 进度 ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%v / %m")
        self.progress_bar.setValue(0)
        lay.addWidget(self.progress_bar)

        self.status_label = QLabel("就绪")
        lay.addWidget(self.status_label)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 9))
        self.log_text.setMinimumHeight(120)
        self.log_text.setMaximumHeight(200)
        lay.addWidget(self.log_text)

        # --- 按钮 ---
        h = QHBoxLayout()
        h.addStretch()

        self.btn_start = QPushButton("  开始处理  ")
        self.btn_start.setFixedHeight(40)
        self.btn_start.setFont(QFont("", 11, QFont.Bold))
        self.btn_start.setStyleSheet(
            "QPushButton{background:#4CAF50;color:#fff;border-radius:6px;padding:0 24px}"
            "QPushButton:hover{background:#45a049}"
            "QPushButton:disabled{background:#ccc;color:#666}"
        )
        self.btn_start.clicked.connect(self._start)
        h.addWidget(self.btn_start)

        self.btn_cancel = QPushButton("  取消  ")
        self.btn_cancel.setFixedHeight(40)
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.setStyleSheet(
            "QPushButton{background:#f44336;color:#fff;border-radius:6px;padding:0 24px}"
            "QPushButton:hover{background:#d32f2f}"
            "QPushButton:disabled{background:#ccc;color:#666}"
        )
        self.btn_cancel.clicked.connect(self._cancel)
        h.addWidget(self.btn_cancel)

        h.addStretch()
        lay.addLayout(h)

    # ---------- 浏览 & 文件操作 ----------

    def _browse_draft_folder(self):
        p = QFileDialog.getExistingDirectory(self, "选择剪映草稿文件夹")
        if p:
            self.draft_folder_edit.setText(p)
            self._refresh_templates()

    def _refresh_templates(self):
        folder_path = self.draft_folder_edit.text().strip()
        self.template_combo.clear()
        if not folder_path or not os.path.isdir(folder_path):
            QMessageBox.warning(self, "Error", f"Path does not exist:\n{folder_path}")
            return

        # Auto-detect: if user selected a draft folder itself, go up one level
        if os.path.isfile(os.path.join(folder_path, "draft_content.json")):
            parent = os.path.dirname(folder_path)
            self.draft_folder_edit.setText(parent)
            folder_path = parent

        total_drafts = 0
        encrypted_count = 0

        try:
            subdirs = sorted(os.listdir(folder_path))
        except OSError:
            return

        for d in subdirs:
            draft_json = os.path.join(folder_path, d, "draft_content.json")
            if not os.path.isfile(draft_json):
                continue
            total_drafts += 1
            try:
                with open(draft_json, "r", encoding="utf-8") as f:
                    json.load(f)
                self.template_combo.addItem(d)
            except Exception:
                encrypted_count += 1

        if self.template_combo.count() == 0 and total_drafts > 0:
            QMessageBox.warning(
                self, "No templates found",
                f"Found {total_drafts} draft(s), but {encrypted_count} "
                f"are encrypted (JianYing 6+).\n\n"
                "Please use JianYing 5.9 to create the template."
            )
        elif self.template_combo.count() == 0 and total_drafts == 0:
            QMessageBox.information(
                self, "No templates found",
                f"No drafts found in:\n{folder_path}\n\n"
                "Please select the folder that CONTAINS your draft folders.\n"
                "e.g. 'JianyingPro Drafts' not a specific draft inside it."
            )

    def _browse_output(self):
        p = QFileDialog.getExistingDirectory(self, "选择输出文件夹")
        if p:
            self.output_edit.setText(p)

    def _add_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择视频文件", "",
            "视频文件 (*.mp4 *.mov *.avi *.mkv *.flv *.wmv *.webm);;所有文件 (*)"
        )
        for f in files:
            item = QListWidgetItem(os.path.basename(f))
            item.setData(Qt.UserRole, f)
            item.setToolTip(f)
            self.file_list.addItem(item)

    def _add_folder(self):
        p = QFileDialog.getExistingDirectory(self, "选择包含视频的文件夹")
        if not p:
            return
        n = 0
        for f in sorted(os.listdir(p)):
            if os.path.splitext(f)[1].lower() in VIDEO_EXTENSIONS:
                full = os.path.join(p, f)
                item = QListWidgetItem(f)
                item.setData(Qt.UserRole, full)
                item.setToolTip(full)
                self.file_list.addItem(item)
                n += 1
        if n == 0:
            QMessageBox.information(self, "提示", "该文件夹中未找到视频文件")

    def _remove_selected(self):
        for item in self.file_list.selectedItems():
            self.file_list.takeItem(self.file_list.row(item))

    def _update_count(self):
        self.file_count_label.setText(f"共 {self.file_list.count()} 个文件")

    # ---------- 批量处理 ----------

    def _start(self):
        draft_folder = self.draft_folder_edit.text().strip()
        if not draft_folder or not os.path.isdir(draft_folder):
            QMessageBox.warning(self, "错误", "请选择有效的草稿文件夹")
            return
        template_name = self.template_combo.currentText()
        if not template_name:
            QMessageBox.warning(self, "错误", "请选择模板草稿")
            return
        if self.file_list.count() == 0:
            QMessageBox.warning(self, "错误", "请添加至少一个视频文件")
            return

        auto_export = self.auto_export_cb.isChecked()
        output_folder = self.output_edit.text().strip()
        if auto_export and not output_folder:
            QMessageBox.warning(self, "错误", "开启自动导出时需要指定输出文件夹")
            return

        # 验证模板可读
        dj = os.path.join(draft_folder, template_name, "draft_content.json")
        if os.path.exists(dj):
            try:
                with open(dj, "r", encoding="utf-8") as f:
                    json.load(f)
            except (json.JSONDecodeError, UnicodeDecodeError):
                QMessageBox.warning(
                    self, "错误",
                    "模板草稿的 draft_content.json 是加密的。\n"
                    "请使用剪映 5.9 及以下版本创建的草稿。"
                )
                return

        video_files = [
            self.file_list.item(i).data(Qt.UserRole)
            for i in range(self.file_list.count())
        ]

        resolution = framerate = None
        if auto_export:
            try:
                from pyJianYingDraft import ExportResolution, ExportFramerate
                res_map = {v.value: v for v in ExportResolution}
                fps_map = {v.value: v for v in ExportFramerate}
                resolution = res_map.get(self.resolution_combo.currentText())
                framerate = fps_map.get(self.framerate_combo.currentText())
            except ImportError:
                pass

        config = {
            "draft_folder": draft_folder,
            "template_name": template_name,
            "video_files": video_files,
            "output_folder": output_folder,
            "auto_export": auto_export,
            "prefix": self.prefix_edit.text().strip() or "batch",
            "resolution": resolution,
            "framerate": framerate,
        }

        self._save_config()
        self.log_text.clear()
        self.progress_bar.setMaximum(len(video_files))
        self.progress_bar.setValue(0)
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.status_label.setText("处理中...")

        self.worker = BatchWorker(config)
        self.worker.progress.connect(self._on_progress)
        self.worker.log.connect(self._on_log)
        self.worker.finished_signal.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _cancel(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.status_label.setText("正在取消...")
            self.btn_cancel.setEnabled(False)

    def _on_progress(self, cur, total, msg):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(cur + 1)
        self.status_label.setText(msg)

    def _on_log(self, msg):
        self.log_text.append(msg)
        sb = self.log_text.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _on_finished(self, success, fail):
        self.btn_start.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.progress_bar.setValue(self.progress_bar.maximum())
        self.status_label.setText(f"完成! 成功: {success}, 失败: {fail}")
        QMessageBox.information(self, "完成", f"批量处理完成!\n\n成功: {success}\n失败: {fail}")

    def _on_error(self, msg):
        self.btn_start.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.status_label.setText("出错")
        self.log_text.append(f"\n{msg}")
        QMessageBox.critical(self, "错误", msg)

    # ---------- 配置持久化 ----------

    def _save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "draft_folder": self.draft_folder_edit.text(),
                    "output_folder": self.output_edit.text(),
                    "prefix": self.prefix_edit.text(),
                    "auto_export": self.auto_export_cb.isChecked(),
                    "resolution": self.resolution_combo.currentText(),
                    "framerate": self.framerate_combo.currentText(),
                }, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def _load_config(self):
        if not os.path.exists(CONFIG_FILE):
            return
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                c = json.load(f)
            self.draft_folder_edit.setText(c.get("draft_folder", ""))
            self.output_edit.setText(c.get("output_folder", ""))
            self.prefix_edit.setText(c.get("prefix", "batch"))
            self.auto_export_cb.setChecked(c.get("auto_export", False))
            idx = self.resolution_combo.findText(c.get("resolution", "1080P"))
            if idx >= 0:
                self.resolution_combo.setCurrentIndex(idx)
            idx = self.framerate_combo.findText(c.get("framerate", "60fps"))
            if idx >= 0:
                self.framerate_combo.setCurrentIndex(idx)
            if self.draft_folder_edit.text():
                self._refresh_templates()
        except (OSError, json.JSONDecodeError):
            pass

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            r = QMessageBox.question(
                self, "确认退出", "正在处理中，确定要退出吗？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if r == QMessageBox.No:
                event.ignore()
                return
            self.worker.cancel()
            self.worker.wait(3000)
        self._save_config()
        event.accept()


# ============================================================
#  入口
# ============================================================

def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
