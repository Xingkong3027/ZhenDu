from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
import queue
import uuid

from PySide6.QtCore import QMimeData, QRect, QSize, QSignalBlocker, Qt, QThreadPool, QUrl, Signal
from PySide6.QtGui import QBrush, QColor, QDesktopServices, QFont, QIcon, QKeySequence, QPalette, QPixmap, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                              QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
                              QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
                              QMenu, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSpinBox,
                              QSizePolicy, QSplitter, QStyle, QStyledItemDelegate, QStyleOptionViewItem,
                              QTabWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from . import __version__
from .config import JobConfig, Store, atomic_json, parse_time, time_text
from .language import UserError, language, t, translate_standard_widgets
from .media import ProbeCache
from .output_sizes import format_size
from .paths import resource_path
from .player import Player
from .shell import ShellIntegration
from .source_settings import SourceSettings, config_from_draft, draft_from_config
from .workers import ProbeTask, Task, TaskWorker


STYLE = """
QWidget { color: #e5edf4; font-family: 'Segoe UI', 'Microsoft YaHei UI'; font-size: 13px; }
QMainWindow, QDialog { background: #10171f; }
QLabel { background: transparent; }
QLabel#brand { font-size: 27px; font-weight: 700; color: #63dfc5; }
QLabel#muted, QLabel#playerMessage { color: #91a4b6; }
QLabel#timecode { color: #bdcede; font-family: Consolas; font-size: 12px; }
QLabel#section { font-size: 15px; font-weight: 600; }
QGroupBox { background: #18222d; border: 1px solid #2a3745; border-radius: 10px; margin-top: 9px; padding-top: 14px; }
QGroupBox::title { subcontrol-origin: margin; left: 13px; padding: 0 5px; color: #bdcede; }
QPushButton { background: #23313f; border: 1px solid #33475a; border-radius: 6px; padding: 7px 10px; }
QPushButton:hover { background: #304357; border-color: #608096; }
QPushButton:pressed { background: #1a2733; }
QPushButton:disabled { color: #657687; border-color: #27333f; background: #1b2631; }
QPushButton#primary { background: #51d7b8; color: #09251f; border: none; font-weight: 700; padding: 10px 18px; }
QPushButton#primary:hover { background: #7ee9ce; }
QPushButton#danger { color: #ffb0a2; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background: #111c26; border: 1px solid #334252; border-radius: 5px; padding: 6px; min-height: 19px; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color: #51d7b8; }
QComboBox QAbstractItemView { background: #20303e; selection-background-color: #2d695c; }
QMenu { background: #18222d; color: #e5edf4; border: 1px solid #41556a; padding: 5px; }
QMenu::item { background: transparent; color: #e5edf4; padding: 8px 22px; border-radius: 4px; }
QMenu::item:selected { background: #24594f; color: #ffffff; }
QMenu::item:disabled { color: #718496; }
QMenu::separator { background: #334252; height: 1px; margin: 4px 8px; }
QTreeWidget, QListWidget, QPlainTextEdit { background: #141e28; border: 1px solid #2a3745; border-radius: 7px; alternate-background-color: #182532; }
QTreeWidget::item, QListWidget::item { padding: 7px 5px; }
QTreeWidget::item:selected, QListWidget::item:selected { background: #24594f; }
QTreeWidget#taskResults::item:selected, QListWidget::item:selected { color: #ffffff; }
QHeaderView::section { background: #1f2d3a; color: #a9bdcf; border: none; padding: 6px; }
QTabWidget::pane { background: #18222d; border: 1px solid #2a3745; border-radius: 8px; }
QTabBar::tab { background: #192633; padding: 10px 13px; color: #9fb3c5; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: #70e3c8; border-bottom-color: #51d7b8; }
QScrollArea { border: none; background: transparent; }
QWidget#tabBody { background: #18222d; }
QLabel:disabled, QCheckBox:disabled { color: #718496; }
QLabel#muted:disabled { color: #607181; }
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled { color: #657687; background: #17212b; border-color: #283642; }
QScrollBar { background: #17232e; border: none; margin: 0; }
QScrollBar:vertical { width: 8px; }
QScrollBar:horizontal { height: 8px; }
QScrollBar::handle { background: #41556a; border-radius: 4px; }
QScrollBar::handle:hover { background: #5b748a; }
QScrollBar::handle:vertical { min-height: 25px; }
QScrollBar::handle:horizontal { min-width: 25px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: #17232e; }
QAbstractScrollArea::corner { background: #17232e; }
QTabBar QToolButton { background: #23313f; border: 1px solid #33475a; }
QProgressBar { border: none; background: #233442; border-radius: 4px; height: 9px; text-align: center; }
QProgressBar::chunk { background: #51d7b8; border-radius: 4px; }
QSlider::groove:horizontal { height: 5px; background: #324354; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #51d7b8; border-radius: 2px; }
QSlider::handle:horizontal { width: 13px; margin: -5px 0; border-radius: 6px; background: #81ecd2; }
QCheckBox { spacing: 7px; }
QCheckBox::indicator, QTreeWidget::indicator, QListWidget::indicator { width: 16px; height: 16px; border: 1px solid #577084; border-radius: 3px; background: #12202b; }
QCheckBox::indicator:checked, QTreeWidget::indicator:checked, QListWidget::indicator:checked { background: #51d7b8; border-color: #51d7b8; image: url(CHECK_ICON); }
QCheckBox::indicator:hover, QTreeWidget::indicator:hover, QListWidget::indicator:hover { border-color: #81ecd2; }
QCheckBox::indicator:disabled { background: #23313f; border-color: #3b4d5e; }
QSplitter::handle { background: #10171f; width: 7px; height: 7px; }
QToolTip { background: #243746; color: #e5edf4; border: 1px solid #4b6379; padding: 6px; }
""".replace("CHECK_ICON", '"' + resource_path("assets/check.svg").as_posix() + '"')


def error_message(parent, error):
    text = error.localized() if isinstance(error, UserError) else str(error)
    QMessageBox.warning(parent, t("帧渡", "ZhenDu"), text)


MEDIA_PATH = Qt.ItemDataRole.UserRole + 2
MEDIA_DETAILS = Qt.ItemDataRole.UserRole + 3
TASK_DETAILS = Qt.ItemDataRole.UserRole + 4
TASK_OUTPUT = Qt.ItemDataRole.UserRole + 5


class MediaRowDelegate(QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        brush = index.data(Qt.ItemDataRole.ForegroundRole)
        option.palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#e5edf4"))
        if isinstance(brush, QBrush) and brush.style() != Qt.BrushStyle.NoBrush:
            option.palette.setBrush(QPalette.ColorRole.Text, brush)
            option.palette.setBrush(QPalette.ColorRole.HighlightedText, brush)

    def sizeHint(self, option, index):
        return QSize(0, 78 if index.data(TASK_OUTPUT) else 66)

    def paint(self, painter, option, index):
        row = QStyleOptionViewItem(option)
        self.initStyleOption(row, index)
        widget = row.widget
        style = widget.style() if widget else QApplication.style()
        filename = row.text
        thumbnail = QIcon(row.icon)
        row.text = ""
        row.icon = QIcon()
        row.features &= ~QStyleOptionViewItem.ViewItemFeature.HasDecoration
        area = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, row, widget)
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, row, painter, widget)
        painter.save()
        painter.setClipRect(option.rect)
        path = index.data(MEDIA_PATH)
        left = area.left() + 5
        if path:
            cover = QRect(left, row.rect.center().y() - 22, 66, 44)
            painter.fillRect(cover, QColor("#203140"))
            if thumbnail.isNull():
                painter.setPen(QColor("#91a4b6"))
                painter.drawText(cover, Qt.AlignmentFlag.AlignCenter, "▶")
            else:
                thumbnail.paint(painter, cover)
            left = cover.right() + 8
        lines = [(filename, row.palette.color(QPalette.ColorRole.Text), True)]
        if details := index.data(MEDIA_DETAILS):
            lines.append((details, QColor("#c1d2e1"), False))
        if status := index.data(TASK_DETAILS):
            lines.append((status, QColor("#9debd8"), False))
        if output := index.data(TASK_OUTPUT):
            lines.append((output, QColor("#9debd8"), False))
        if path:
            lines.append((path, QColor("#a1b4c7"), False))
        top = row.rect.center().y() - len(lines) * 15 // 2
        for line, color, bold in lines:
            font = QFont(row.font)
            font.setBold(bold)
            if not bold:
                font.setPixelSize(11)
            painter.setFont(font)
            painter.setPen(color)
            width = max(0, row.rect.right() - left - 4)
            metrics = painter.fontMetrics()
            display = metrics.elidedText(line, Qt.TextElideMode.ElideMiddle if line == path else Qt.TextElideMode.ElideRight, width)
            painter.drawText(QRect(left, top, width, 15), Qt.AlignmentFlag.AlignVCenter, display)
            top += 15
        painter.restore()

class SettingsDialog(QDialog):
    changed = Signal()

    def __init__(self, store, shell, parent=None):
        super().__init__(parent)
        self.store, self.shell = store, shell
        self.setWindowTitle(t("设置", "Settings"))
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.language_combo = QComboBox()
        self.language_combo.addItem(language.automatic_label(), "auto")
        self.language_combo.addItem("简体中文", "zh_CN")
        self.language_combo.addItem("English", "en")
        self.language_combo.setCurrentIndex(self.language_combo.findData(store.data["language"]))
        form.addRow(t("界面语言", "Interface language"), self.language_combo)
        layout.addLayout(form)
        note = QLabel(t("自动模式：简体／繁体中文系统使用简体中文，其他系统使用 English。",
                        "Automatic: Simplified or Traditional Chinese systems use Simplified Chinese; other systems use English."))
        note.setWordWrap(True)
        note.setObjectName("muted")
        layout.addWidget(note)
        output_group = QGroupBox(t("输出方式", "Output layout"))
        output_layout = QVBoxLayout(output_group)
        self.task_subfolders = QCheckBox(t("为每个任务创建子文件夹", "Create a subfolder for each task"))
        self.task_subfolders.setChecked(store.data.get("task_subfolders", False))
        output_layout.addWidget(self.task_subfolders)
        output_note = QLabel(t("默认关闭：视频直接保存在输出目录；未选择目录时保存在原视频旁。开启后使用原来的独立任务文件夹。重名时自动编号，不覆盖源文件。",
                               "Off by default: save videos directly in the output folder, or beside the source if no folder is selected. Enable to keep separate task folders. Existing files are never overwritten."))
        output_note.setWordWrap(True)
        output_note.setObjectName("muted")
        output_layout.addWidget(output_note)
        layout.addWidget(output_group)
        group = QGroupBox(t("资源管理器右键菜单", "File Explorer context menu"))
        group_layout = QVBoxLayout(group)
        self.shell_status = QLabel()
        self.shell_status.setWordWrap(True)
        group_layout.addWidget(self.shell_status)
        row = QHBoxLayout()
        register = QPushButton(t("注册／修复菜单", "Register / repair menu"))
        unregister = QPushButton(t("撤销右键菜单", "Remove context menu"))
        unregister.setObjectName("danger")
        register.clicked.connect(self.register_menu)
        unregister.clicked.connect(self.unregister_menu)
        row.addWidget(register)
        row.addWidget(unregister)
        group_layout.addLayout(row)
        details = QLabel(t("只为当前用户添加视频菜单。移动程序后可重新注册；Windows 11 中通过“显示更多选项”访问。",
                           "Adds video commands for the current user. Register again after moving the app. On Windows 11, use Show more options."))
        details.setWordWrap(True)
        details.setObjectName("muted")
        group_layout.addWidget(details)
        layout.addWidget(group)
        config_note = QLabel(t("预设与设置位置：{path}", "Presets and settings: {path}", path=str(store.root)))
        config_note.setWordWrap(True)
        config_note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(config_note)
        buttons = QDialogButtonBox()
        apply = buttons.addButton(t("应用并关闭", "Apply and close"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(t("取消", "Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        apply.clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.refresh_status()

    def refresh_status(self):
        owner = self.shell.owner()
        self.shell_status.setText(t("尚未注册。", "Not registered.") if not owner else
                                 t("当前菜单指向：{path}", "Current menu points to: {path}", path=self.shell.registered_path()))

    def register_menu(self):
        try:
            self.shell.register()
            self.refresh_status()
        except Exception as error:
            error_message(self, error)

    def unregister_menu(self):
        try:
            force = False
            if self.shell.owner() and not self.shell.owns_menu():
                answer = QMessageBox.question(self, t("撤销菜单", "Remove menu"),
                                              t("菜单由另一份程序注册：{path}\n是否撤销这份菜单？", "The menu belongs to another copy: {path}\nRemove that menu?", path=self.shell.registered_path()))
                if answer != QMessageBox.StandardButton.Yes:
                    return
                force = True
            self.shell.unregister(force)
            self.refresh_status()
        except Exception as error:
            error_message(self, error)

    def apply(self):
        try:
            self.store.data["language"] = self.language_combo.currentData()
            self.store.data["task_subfolders"] = self.task_subfolders.isChecked()
            self.store.save()
            language.selection = self.store.data["language"]
            self.shell.refresh_if_owned()
            self.changed.emit()
            self.accept()
        except Exception as error:
            error_message(self, error)


class SavePresetDialog(QDialog):
    def __init__(self, store, config, current_id=None, parent=None):
        super().__init__(parent)
        self.store, self.config, self.current_id = store, config, current_id
        self.setWindowTitle(t("保存预设", "Save preset"))
        layout = QVBoxLayout(self)
        self.name = QLineEdit()
        self.name.setPlaceholderText(t("例如：上传用 1080p", "For example: 1080p upload"))
        preset = store.get_preset(current_id)
        if preset:
            self.name.setText(store.preset_name(preset))
        layout.addWidget(QLabel(t("预设名称", "Preset name")))
        layout.addWidget(self.name)
        self.context = QCheckBox(t("显示在资源管理器右键菜单", "Show in File Explorer context menu"))
        self.context.setChecked(True)
        self.task = QCheckBox(t("同时保存分割规则", "Include split settings"))
        self.task.setChecked(config.split)
        self.clip = QCheckBox(t("同时保存固定 A/B 时间（用于相同时长素材）", "Include fixed A/B times (for matching source durations)"))
        self.overwrite = QCheckBox(t("更新当前预设", "Update the current preset"))
        self.overwrite.setEnabled(bool(preset))
        for widget in (self.context, self.task, self.clip, self.overwrite):
            layout.addWidget(widget)
        buttons = QDialogButtonBox()
        save = buttons.addButton(t("保存", "Save"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(t("取消", "Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        save.clicked.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self):
        try:
            self.store.save_preset(self.name.text(), self.config, self.context.isChecked(), self.task.isChecked(),
                                   self.clip.isChecked(), self.current_id if self.overwrite.isChecked() else None)
            self.accept()
        except Exception as error:
            error_message(self, error)


class PresetManager(QDialog):
    chosen = Signal(str)

    def __init__(self, store, shell, parent=None):
        super().__init__(parent)
        self.store, self.shell = store, shell
        self.setWindowTitle(t("管理预设", "Manage presets"))
        self.resize(620, 430)
        layout = QVBoxLayout(self)
        help_label = QLabel(t("勾选的预设显示在右键菜单中；上下移动可调整菜单顺序。", "Checked presets appear in the context menu. Move them up or down to change the order."))
        help_label.setWordWrap(True)
        layout.addWidget(help_label)
        self.list = QListWidget()
        layout.addWidget(self.list)
        self.refresh()
        self.list.itemChanged.connect(self.toggle_context)
        row = QHBoxLayout()
        for chinese, english, callback in (("应用", "Apply", self.choose), ("重命名", "Rename", self.rename),
                                           ("删除", "Delete", self.delete), ("↑", "↑", lambda: self.move(-1)),
                                           ("↓", "↓", lambda: self.move(1))):
            button = QPushButton(t(chinese, english))
            button.clicked.connect(callback)
            row.addWidget(button)
        layout.addLayout(row)
        row = QHBoxLayout()
        for chinese, english, callback in (("导入…", "Import…", self.import_presets), ("导出…", "Export…", self.export_presets),
                                           ("关闭", "Close", self.accept)):
            button = QPushButton(t(chinese, english))
            button.clicked.connect(callback)
            row.addWidget(button)
        layout.addLayout(row)

    def refresh(self):
        with QSignalBlocker(self.list):
            self.list.clear()
            for preset in self.store.presets:
                item = QListWidgetItem(self.store.preset_name(preset))
                item.setData(Qt.ItemDataRole.UserRole, preset["id"])
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if preset.get("context") else Qt.CheckState.Unchecked)
                self.list.addItem(item)

    def commit(self):
        self.store.save()
        self.shell.refresh_if_owned()
        self.refresh()

    def current(self):
        item = self.list.currentItem()
        return self.store.get_preset(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def choose(self):
        if preset := self.current():
            self.chosen.emit(preset["id"])
            self.accept()

    def toggle_context(self, item):
        try:
            self.store.get_preset(item.data(Qt.ItemDataRole.UserRole))["context"] = item.checkState() == Qt.CheckState.Checked
            self.store.save()
            self.shell.refresh_if_owned()
        except Exception as error:
            error_message(self, error)

    def rename(self):
        if preset := self.current():
            name, accepted = QInputDialog.getText(self, t("重命名", "Rename"), t("预设名称", "Preset name"), text=self.store.preset_name(preset))
            if accepted and name.strip():
                preset["name"] = name.strip()[:80]
                self.commit()

    def delete(self):
        if preset := self.current():
            if QMessageBox.question(self, t("删除预设", "Delete preset"), t("删除“{name}”？", "Delete “{name}”?", name=self.store.preset_name(preset))) == QMessageBox.StandardButton.Yes:
                self.store.data["presets"] = [item for item in self.store.presets if item["id"] != preset["id"]]
                self.commit()

    def move(self, delta):
        row = self.list.currentRow()
        target = row + delta
        if row >= 0 and 0 <= target < len(self.store.presets):
            self.store.presets[row], self.store.presets[target] = self.store.presets[target], self.store.presets[row]
            self.commit()
            self.list.setCurrentRow(target)

    def import_presets(self):
        filename, _ = QFileDialog.getOpenFileName(self, t("导入预设", "Import presets"), "", "JSON (*.json)")
        if not filename:
            return
        try:
            data = json.loads(Path(filename).read_text(encoding="utf-8"))
            if data.get("schema_version") != 1 or not isinstance(data.get("presets"), list):
                raise ValueError(t("不支持的预设文件。", "Unsupported preset file."))
            imported = []
            for preset in data["presets"]:
                Store.validate_preset(preset)
                value = dict(preset)
                value["id"] = uuid.uuid4().hex
                imported.append(value)
            self.store.data["presets"].extend(imported)
            self.commit()
        except Exception as error:
            error_message(self, error)

    def export_presets(self):
        filename, _ = QFileDialog.getSaveFileName(self, t("导出预设", "Export presets"), "zhendu-presets.json", "JSON (*.json)")
        if filename:
            try:
                atomic_json(filename, {"schema_version": 1, "presets": self.store.presets})
            except Exception as error:
                error_message(self, error)


class MainWindow(QMainWindow):
    def __init__(self, store, shell=None):
        super().__init__()
        self.store = store
        self.shell = shell or ShellIntegration(store)
        self.cache = ProbeCache()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(2)
        self.probes = {}
        self.files = {}
        self.media_infos = {}
        self.media_covers = {}
        self.task_media_rows = {}
        self.output_dialog = None
        self.output_media_rows = {}
        self.jobs = {}
        self.batch_ids = []
        self.active_source = ""
        self._loading_settings = True
        self.task_queue = queue.Queue()
        self.worker = None
        self.current_path = ""
        self.previewing_result = False
        self._source_preview_path = ""
        self.bindings = []
        self.combos = []
        self.tab_titles = []
        self.setAcceptDrops(True)
        self.setWindowIcon(QIcon(str(resource_path("assets/zhendu.ico"))))
        available = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1360, available.width() - 50), min(760, available.height() - 50))
        self.setMinimumSize(1180, 610)
        self.setStyleSheet(STYLE)
        self.build_ui()
        try:
            initial = JobConfig.from_dict(store.data.get("last_config", {}))
            initial.split = False
            self.apply_config(initial)
        except (ValueError, TypeError, UserError):
            self.apply_config(JobConfig())
        self.source_settings = SourceSettings(self.editor_values())
        self._loading_settings = False
        self.retranslate()
        if store.load_warning:
            self.append_log(t("设置文件已备份并恢复默认值：{error}", "Settings were backed up and reset: {error}", error=store.load_warning))

    def bind(self, widget, chinese, english, method="setText"):
        self.bindings.append((widget, method, chinese, english))
        getattr(widget, method)(t(chinese, english))
        return widget

    def label(self, chinese, english, object_name=None):
        widget = self.bind(QLabel(), chinese, english)
        if object_name:
            widget.setObjectName(object_name)
        return widget

    def button(self, chinese, english, callback, object_name=None):
        widget = self.bind(QPushButton(), chinese, english)
        widget.clicked.connect(callback)
        if object_name:
            widget.setObjectName(object_name)
        return widget

    def check(self, chinese, english):
        return self.bind(QCheckBox(), chinese, english)

    def combo(self, choices):
        widget = QComboBox()
        self.combos.append((widget, choices))
        for value, chinese, english in choices:
            widget.addItem(t(chinese, english), value)
        return widget

    def form_row(self, form, chinese, english, widget):
        form.addRow(self.label(chinese, english), widget)

    def tab(self, chinese, english):
        area = QScrollArea()
        area.setWidgetResizable(True)
        body = QWidget()
        body.setObjectName("tabBody")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(15, 18, 15, 15)
        layout.setSpacing(14)
        area.setWidget(body)
        index = self.tabs.addTab(area, t(chinese, english))
        self.tab_titles.append((index, chinese, english))
        return layout

    def build_ui(self):
        body = QWidget()
        self.setCentralWidget(body)
        root = QVBoxLayout(body)
        root.setContentsMargins(18, 14, 18, 16)
        root.setSpacing(12)
        header = QHBoxLayout()
        self.brand = self.label("帧渡", "ZhenDu", "brand")
        header.addWidget(self.brand)
        header.addWidget(self.label("视频压缩 · 截取 · 分割", "Compress · Trim · Split", "muted"))
        header.addStretch()
        header.addWidget(QLabel("v" + __version__))
        header.addWidget(self.button("设置", "Settings", self.open_settings))
        root.addLayout(header)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(self.splitter, 1)
        lists_panel = QWidget()
        lists = QGridLayout(lists_panel)
        lists.setContentsMargins(0, 0, 0, 0)
        lists.setColumnStretch(0, 1)
        lists.setColumnStretch(1, 1)
        lists.setRowStretch(1, 1)
        lists.setHorizontalSpacing(10)
        lists.addWidget(self.label("素材列表", "Sources", "section"), 0, 0)
        task_header = QHBoxLayout()
        task_header.addWidget(self.label("任务队列", "Tasks", "section"))
        task_header.addStretch()
        self.task_details_button = self.button("详情", "Details", self.show_task_details)
        task_header.addWidget(self.task_details_button)
        lists.addLayout(task_header, 0, 1)
        self.file_tree = QTreeWidget()
        self.file_tree.setColumnCount(1)
        self.file_tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.file_tree.setRootIsDecorated(False)
        self.file_tree.currentItemChanged.connect(self.select_preview)
        self.file_tree.itemClicked.connect(lambda item, _: self.select_preview(item, None))
        self.file_tree.itemChanged.connect(lambda *_: self.update_sync_ui())
        lists.addWidget(self.file_tree, 1, 0)
        row = QHBoxLayout()
        row.addWidget(self.button("添加视频", "Add videos", self.add_dialog))
        row.addWidget(self.button("移除", "Remove", self.remove_files))
        lists.addLayout(row, 2, 0)
        help_label = self.label("拖入视频，勾选要处理的素材。", "Drop videos and check the sources to process.", "muted")
        help_label.setWordWrap(True)
        help_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        lists.addWidget(help_label, 3, 0)
        lists_panel.setMinimumWidth(456)
        self.splitter.addWidget(lists_panel)
        middle = QWidget()
        middle_layout = QVBoxLayout(middle)
        middle_layout.setContentsMargins(4, 0, 4, 0)
        middle_layout.setSpacing(10)
        self.source_title = self.label("预览", "Preview", "section")
        self.source_title.setWordWrap(True)
        middle_layout.addWidget(self.source_title)
        self.info_label = QLabel()
        self.info_label.setObjectName("muted")
        self.info_label.setWordWrap(True)
        middle_layout.addWidget(self.info_label)
        self.player = Player()
        self.player.surface.setMinimumHeight(150)
        self.player.video.setMinimumHeight(150)
        self.player.video.setMaximumHeight(300)
        self.player.surface.setMaximumHeight(250)
        self.player.error.connect(self.append_log)
        self.player.mark_start.connect(self.set_a)
        self.player.mark_end.connect(self.set_b)
        self.player.loaded.connect(self.player_loaded)
        middle_layout.addWidget(self.player, 3)
        middle_layout.addWidget(self.label("处理日志", "Processing log", "section"))
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(1200)
        middle_layout.addWidget(self.log_view, 2)
        queue_actions = QHBoxLayout()
        self.clear_tasks_button = self.button("清空", "Clear", self.clear_task_list)
        queue_actions.addWidget(self.clear_tasks_button)
        queue_actions.addWidget(self.button("重试失败", "Retry failed", self.retry_failed))
        output_folder = self.button("打开输出", "Folder", self.open_output)
        self.bind(output_folder, "打开输出文件夹", "Open output folder", "setToolTip")
        queue_actions.addWidget(output_folder)
        lists.addLayout(queue_actions, 2, 1)
        self.task_tree = QTreeWidget()
        self.task_tree.setObjectName("taskResults")
        self.task_tree.setColumnCount(4)
        self.task_tree.setRootIsDecorated(False)
        self.task_tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        for column in (1, 2, 3):
            self.task_tree.hideColumn(column)
        for tree in (self.file_tree, self.task_tree):
            tree.setHeaderHidden(True)
            tree.setIndentation(12)
            tree.setItemDelegate(MediaRowDelegate(tree))
            tree.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
            tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.task_tree.itemDoubleClicked.connect(self.activate_result)
        self.task_tree.itemSelectionChanged.connect(self.refresh_result_actions)
        self.task_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.task_tree.customContextMenuRequested.connect(self.result_menu)
        shortcut = QShortcut(QKeySequence.StandardKey.Copy, self.task_tree)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(self.copy_selected_results)
        lists.addWidget(self.task_tree, 1, 1)
        result_actions = QHBoxLayout()
        self.copy_result_button = self.button("复制文件", "Copy files", self.copy_selected_results)
        self.open_video_button = self.button("打开视频", "Open", self.open_result)
        self.bind(self.open_video_button, "用系统播放器打开视频", "Open video in the system player", "setToolTip")
        self.preview_result_button = self.button("预览", "Preview", self.preview_result)
        for button in (self.copy_result_button, self.open_video_button, self.preview_result_button):
            result_actions.addWidget(button)
        lists.addLayout(result_actions, 3, 1)
        self.source_task_grid = lists
        self.task_toolbars = (queue_actions, result_actions)
        middle.setMinimumWidth(330)
        self.splitter.addWidget(middle)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(4, 0, 0, 0)
        right_layout.addWidget(self.label("处理设置", "Processing", "section"))
        self.config_target = QLabel()
        self.config_target.setWordWrap(True)
        self.config_target.setObjectName("muted")
        right_layout.addWidget(self.config_target)
        row = QHBoxLayout()
        self.preset_combo = QComboBox()
        row.addWidget(self.preset_combo, 1)
        row.addWidget(self.button("应用", "Apply", self.apply_selected_preset))
        right_layout.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(self.button("保存为预设", "Save preset", self.save_preset))
        row.addWidget(self.button("管理", "Manage", self.manage_presets))
        right_layout.addLayout(row)
        self.tabs = QTabWidget()
        self.tabs.setUsesScrollButtons(False)
        self.tabs.setElideMode(Qt.TextElideMode.ElideRight)
        right_layout.addWidget(self.tabs, 1)
        right.setMinimumWidth(300)
        right.setMaximumWidth(430)
        self.splitter.addWidget(right)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setSizes([585, 385, 342])
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 1)
        compression = self.tab("压缩", "Compress")
        self.sync_buttons = {}
        self.add_sync_option(compression, "compression")
        self.compress = self.check("启用视频压缩", "Encode / compress video")
        compression.addWidget(self.compress)
        self.video_settings = QWidget()
        form = QFormLayout(self.video_settings)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(11)
        self.codec = self.combo([("h264", "H.264", "H.264"), ("hevc", "H.265", "H.265"), ("vp9", "VP9", "VP9"), ("av1", "AV1", "AV1")])
        self.backend = self.combo([("cpu", "软件 · CPU", "Software · CPU"), ("nvenc", "NVIDIA · NVENC", "NVIDIA · NVENC"),
                                   ("qsv", "Intel · QSV", "Intel · QSV"), ("amf", "AMD · AMF", "AMD · AMF")])
        self.speed = self.combo([(value, chinese, english) for value, chinese, english in
                                 (("ultrafast", "极快", "Ultra fast"), ("veryfast", "很快", "Very fast"), ("fast", "较快", "Fast"),
                                  ("medium", "中等", "Medium"), ("slow", "慢", "Slow"), ("veryslow", "很慢", "Very slow"))])
        self.quality = QSpinBox()
        self.quality.setRange(0, 63)
        self.quality.setValue(20)
        self.width, self.height = QSpinBox(), QSpinBox()
        for widget in (self.width, self.height):
            widget.setRange(0, 16384)
            widget.setSingleStep(2)
        self.fps = QDoubleSpinBox()
        self.fps.setRange(0, 240)
        self.fps.setDecimals(3)
        self.color = self.combo([("source", "保持原始", "Keep source"), ("limited", "有限范围", "Limited range"), ("full", "全范围", "Full range")])
        for chinese, english, widget in (("编码格式", "Codec", self.codec), ("编码设备", "Encoder", self.backend),
                                         ("速度", "Speed", self.speed), ("质量（越小越高）", "Quality (lower is better)", self.quality)):
            self.form_row(form, chinese, english, widget)
        compression.addWidget(self.video_settings)
        self.advanced = self.check("调整分辨率／帧率／色彩", "Resize / FPS / color")
        compression.addWidget(self.advanced)
        self.advanced_video = QWidget()
        advanced_form = QFormLayout(self.advanced_video)
        advanced_form.setContentsMargins(0, 0, 0, 0)
        for chinese, english, widget in (("目标宽度", "Target width", self.width), ("目标高度", "Target height", self.height),
                                         ("帧率", "Frame rate", self.fps), ("色彩范围", "Color range", self.color)):
            self.form_row(advanced_form, chinese, english, widget)
        compression.addWidget(self.advanced_video)
        self.zero_hint = self.label("宽高均为 0：保持原始；单边为 0：按比例自动。帧率 0：保持原始。", "Both dimensions 0: keep source. One dimension 0: preserve aspect ratio. FPS 0: keep source.", "muted")
        self.zero_hint.setWordWrap(True)
        compression.addWidget(self.zero_hint)
        audio_form = QFormLayout()
        self.audio_mode = self.combo([("copy", "直接复制（最快）", "Copy (fastest)"), ("encode", "转码音频", "Encode audio"), ("none", "移除音频", "Remove audio")])
        self.audio_bitrate = QSpinBox()
        self.audio_bitrate.setRange(8, 1536)
        self.audio_bitrate.setValue(128)
        self.audio_bitrate.setSuffix(" kbps")
        self.audio_track = QComboBox()
        self.audio_track.addItem(t("全部音轨", "All audio tracks"), -1)
        self.container = self.combo([("auto", "自动", "Auto"), ("mp4", "MP4", "MP4"), ("mkv", "MKV", "MKV"),
                                     ("webm", "WebM", "WebM"), ("mov", "MOV", "MOV"), ("ts", "TS", "TS")])
        for chinese, english, widget in (("音频处理", "Audio", self.audio_mode), ("音频码率", "Audio bitrate", self.audio_bitrate),
                                         ("音轨", "Audio tracks", self.audio_track), ("输出容器", "Container", self.container)):
            self.form_row(audio_form, chinese, english, widget)
        compression.addLayout(audio_form)
        self.subtitles = self.check("复制字幕（需容器兼容）", "Copy subtitles (container must support them)")
        compression.addWidget(self.subtitles)
        compression.addStretch()
        trim = self.tab("截取", "Trim")
        self.add_sync_option(trim, "clip")
        self.clip = self.check("启用截取片段", "Trim to A/B range")
        trim.addWidget(self.clip)
        trim_form = QFormLayout()
        self.clip_start = QLineEdit("00:00:00.000")
        self.clip_end = QLineEdit()
        self.bind(self.clip_end, "视频结尾", "End of video", "setPlaceholderText")
        self.form_row(trim_form, "起点 A", "Start A", self.clip_start)
        self.form_row(trim_form, "终点 B", "End B", self.clip_end)
        trim.addLayout(trim_form)
        self.precise_trim = self.check("精确截取", "Precise trim")
        trim.addWidget(self.precise_trim)
        self.allow_trim_reencode = self.check("无法安全拼接时允许整段重编码", "Allow full re-encoding if the splice is unsafe")
        trim.addWidget(self.allow_trim_reencode)
        trim.addWidget(self.button("重置为完整视频", "Reset to full video", self.reset_range))
        note = self.label("在预览中拖动时间轴，再用“设为 A/B”选择范围。可同时启用分割，按选中范围计算分段。", "Seek in the preview and set A/B. Splitting can be enabled together and uses the selected range.", "muted")
        note.setWordWrap(True)
        trim.addWidget(note)
        note = self.label("快速截取受关键帧限制。精确截取按需重编码边界，压缩时已按 A/B 截取。", "Fast trimming is limited by keyframes. Precise trim encodes boundaries as needed. Compression already trims to A/B.", "muted")
        note.setWordWrap(True)
        trim.addWidget(note)
        trim.addStretch()
        split = self.tab("分割", "Split")
        self.add_sync_option(split, "split")
        self.split = self.check("启用分割片段", "Split into parts")
        split.addWidget(self.split)
        self.split_options = QWidget()
        split_options_layout = QVBoxLayout(self.split_options)
        split_options_layout.setContentsMargins(0, 0, 0, 0)
        split_form = self.split_form = QFormLayout()
        self.split_mode = self.combo([("count", "按段数", "By part count"), ("duration", "按每段时长", "By duration"), ("size", "按每段大小", "By size")])
        self.split_count = QSpinBox()
        self.split_count.setRange(2, 1000)
        self.split_duration = QLineEdit("00:05:00")
        self.split_size = QDoubleSpinBox()
        self.split_size.setRange(1, 100000)
        self.split_size.setDecimals(2)
        self.split_size.setSuffix(" MiB")
        self.split_size.setValue(100)
        for chinese, english, widget in (("分割方式", "Split mode", self.split_mode), ("段数", "Part count", self.split_count),
                                         ("每段时长", "Part duration", self.split_duration), ("每段大小", "Part size", self.split_size)):
            self.form_row(split_form, chinese, english, widget)
        split_options_layout.addLayout(split_form)
        self.size_safe = self.check("保守处理并验证不超过目标大小", "Conservative sizing; verify the limit")
        self.size_safe.setChecked(True)
        split_options_layout.addWidget(self.size_safe)
        note = self.label("关闭视频压缩时直接复制视频流，优先速度与原始质量。时间和大小切点会受关键帧影响。", "With video encoding off, parts copy the video stream for speed and original quality. Keyframes affect time and size boundaries.", "muted")
        note.setWordWrap(True)
        split_options_layout.addWidget(note)
        split.addWidget(self.split_options)
        split.addStretch()
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setObjectName("muted")
        right_layout.addWidget(self.summary)
        output_row = QHBoxLayout()
        output_row.addWidget(self.label("输出位置", "Output"))
        self.output_dir = QLineEdit(self.store.data.get("output_dir", ""))
        self.bind(self.output_dir, "默认：原视频所在目录（可在设置中启用任务文件夹）", "Default: beside the source (task folders optional in Settings)", "setPlaceholderText")
        output_row.addWidget(self.output_dir, 1)
        output_row.addWidget(self.button("浏览…", "Browse…", self.browse_output))
        root.addLayout(output_row)
        footer = QHBoxLayout()
        progress_box = QVBoxLayout()
        self.progress_label = QLabel()
        self.progress_label.setWordWrap(True)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        progress_box.addWidget(self.progress_label)
        progress_box.addWidget(self.progress_bar)
        footer.addLayout(progress_box, 1)
        self.cancel_button = QPushButton()
        self.cancel_button.clicked.connect(self.task_footer_action)
        self.cancel_button.setEnabled(False)
        self.start_button = self.button("开始处理", "Start processing", self.start_processing, "primary")
        footer.addWidget(self.cancel_button)
        footer.addWidget(self.start_button)
        root.addLayout(footer)
        self.compress.toggled.connect(self.controls_changed)
        self.advanced.toggled.connect(self.controls_changed)
        self.clip.toggled.connect(self.controls_changed)
        self.precise_trim.toggled.connect(self.controls_changed)
        self.split.toggled.connect(self.controls_changed)
        self.split_mode.currentIndexChanged.connect(self.controls_changed)
        self.audio_mode.currentIndexChanged.connect(self.controls_changed)
        self.clip_start.textChanged.connect(self.range_changed)
        self.clip_end.textChanged.connect(self.range_changed)
        self.editors = {
            "compress": self.compress, "codec": self.codec, "backend": self.backend, "speed": self.speed,
            "quality": self.quality, "width": self.width, "height": self.height, "fps": self.fps,
            "color_range": self.color, "advanced": self.advanced, "audio_mode": self.audio_mode,
            "audio_bitrate": self.audio_bitrate, "audio_track": self.audio_track, "container": self.container,
            "subtitles": self.subtitles, "clip": self.clip, "clip_start": self.clip_start, "clip_end": self.clip_end,
            "precise_trim": self.precise_trim, "allow_trim_reencode": self.allow_trim_reencode,
            "split": self.split, "split_mode": self.split_mode, "split_count": self.split_count,
            "split_duration": self.split_duration, "split_size_mb": self.split_size, "size_safe": self.size_safe,
        }
        for widget in self.editors.values():
            if isinstance(widget, QCheckBox):
                widget.toggled.connect(self.editor_changed)
            elif isinstance(widget, QComboBox):
                widget.currentIndexChanged.connect(self.editor_changed)
            elif isinstance(widget, QLineEdit):
                widget.textChanged.connect(self.editor_changed)
            else:
                widget.valueChanged.connect(self.editor_changed)
        self.refresh_presets()

    def retranslate(self):
        translate_standard_widgets()
        self.setWindowTitle(t("帧渡视频工具", "ZhenDu Video Tools") + " " + __version__)
        for widget, method, chinese, english in self.bindings:
            getattr(widget, method)(t(chinese, english))
        column_minimum = max(223, *(bar.minimumSize().width() for bar in self.task_toolbars))
        for column in (0, 1):
            self.source_task_grid.setColumnMinimumWidth(column, column_minimum)
        self.splitter.widget(0).setMinimumWidth(2 * column_minimum + self.source_task_grid.horizontalSpacing())
        minimum_width = sum(self.splitter.widget(i).minimumWidth() for i in range(3))
        self.setMinimumWidth(max(1180, minimum_width + 2 * self.splitter.handleWidth() + 36))
        for widget, choices in self.combos:
            with QSignalBlocker(widget):
                for index, (_, chinese, english) in enumerate(choices):
                    widget.setItemText(index, t(chinese, english))
        for index, chinese, english in self.tab_titles:
            self.tabs.setTabText(index, t(chinese, english))
        self.task_tree.setHeaderLabels([t("视频", "Video"), t("状态", "Status"), t("进度", "Progress"), t("输出大小", "Output size")])
        self.clear_tasks_button.setToolTip(t("仅在任务停止后清空队列记录，不删除任何视频。", "Clear task records only when idle. Video files are kept."))
        self.audio_track.setItemText(0, t("全部音轨", "All audio tracks"))
        self.player.retranslate()
        self.refresh_presets()
        self.controls_changed()
        for job in self.jobs.values():
            self.update_job_item(job)
        if not self.jobs:
            self.progress_label.setText(t("准备就绪 · 勾选素材后开始处理", "Ready · check sources and start processing"))
        elif self.worker is None and self.task_queue.empty():
            self.update_batch_summary()
        if self.current_path:
            self.update_preview_title()
        self.refresh_result_actions()
        self.update_sync_ui()

    def refresh_presets(self):
        identifier = self.preset_combo.currentData()
        self.preset_combo.clear()
        for preset in self.store.presets:
            self.preset_combo.addItem(self.store.preset_name(preset), preset["id"])
        index = self.preset_combo.findData(identifier)
        if index >= 0:
            self.preset_combo.setCurrentIndex(index)

    def add_sync_option(self, layout, group):
        labels = {"compression": ("同步压缩配置", "Sync compression settings"),
                  "clip": ("同步截取配置", "Sync trim settings"),
                  "split": ("同步分割配置", "Sync split settings")}
        button = self.button(*labels[group], lambda: self.sync_checked(group))
        self.sync_buttons[group] = button
        layout.addWidget(button)

    def checked_sources(self):
        return [path for path, item in self.files.items() if item.checkState(0) == Qt.CheckState.Checked]

    def update_sync_ui(self):
        targets = any(path != self.active_source for path in self.checked_sources())
        for button in self.sync_buttons.values():
            button.setVisible(len(self.files) > 1)
            button.setEnabled(bool(self.active_source) and targets)
            button.setToolTip(t("将当前素材的本页配置复制给其他已勾选的素材。",
                                "Copy this tab's settings to the other checked sources."))
        self.config_target.setText(t("设置对象：{name}", "Editing: {name}", name=Path(self.active_source).name)
                                   if self.active_source else t("添加素材后可分别配置", "Add sources to configure them individually"))
        self.config_target.setToolTip(self.active_source)

    def sync_checked(self, group):
        if self._loading_settings or not self.active_source:
            return
        values = self.editor_values()
        paths = [path for path in self.checked_sources() if path != self.active_source]
        if group == "clip" and values["clip"]:
            try:
                trim = config_from_draft(dict(values, split=False))
            except UserError as error:
                error_message(self, error)
                return
            valid = []
            for path in paths:
                info = self.media_infos.get(path)
                try:
                    if info:
                        trim.bounds(info.duration)
                except UserError:
                    self.append_log(t("跳过 {name}：截取范围超出视频时长。",
                                      "Skipped {name}: trim range is outside the video.", name=Path(path).name))
                else:
                    valid.append(path)
            paths = valid
        self.source_settings.apply_group(group, values, paths)
        self.append_log(t("已同步配置到 {n} 个勾选的视频。", "Settings synced to {n} checked videos.", n=len(paths)))

    def editor_values(self):
        values = {}
        for key, widget in self.editors.items():
            if isinstance(widget, QCheckBox):
                values[key] = widget.isChecked()
            elif isinstance(widget, QComboBox):
                values[key] = widget.currentData()
            elif isinstance(widget, QLineEdit):
                values[key] = widget.text()
            else:
                values[key] = widget.value()
        return values

    def editor_changed(self, *_):
        if not self._loading_settings and hasattr(self, "source_settings"):
            self.source_settings.update(self.active_source, self.editor_values())

    def snapshot(self):
        return config_from_draft(self.editor_values())

    def apply_values(self, values):
        previous = self._loading_settings
        self._loading_settings = True
        try:
            self._desired_audio_track = values["audio_track"]
            for key, widget in self.editors.items():
                value = values[key]
                if isinstance(widget, QCheckBox):
                    widget.setChecked(value)
                elif isinstance(widget, QComboBox):
                    index = widget.findData(value)
                    if index < 0 and key == "audio_track":
                        widget.addItem(t("音轨 {n}", "Audio track {n}", n=value + 1), value)
                        index = widget.count() - 1
                    if index >= 0:
                        widget.setCurrentIndex(index)
                elif isinstance(widget, QLineEdit):
                    widget.setText(value)
                else:
                    widget.setValue(value)
        finally:
            self._loading_settings = previous
        self.controls_changed()

    def apply_config(self, config):
        self.apply_values(draft_from_config(config))
        self.editor_changed()

    def set_source_config(self, path, config):
        self.source_settings.update(path, draft_from_config(config))
        if path == self.active_source:
            self.apply_values(self.source_settings.get(path))

    def controls_changed(self, *_):
        self.video_settings.setEnabled(self.compress.isChecked())
        self.advanced.setEnabled(self.compress.isChecked())
        self.advanced_video.setVisible(self.advanced.isChecked())
        self.advanced_video.setEnabled(self.compress.isChecked())
        self.zero_hint.setVisible(self.advanced.isChecked())
        self.audio_bitrate.setEnabled(self.audio_mode.currentData() == "encode")
        self.clip_start.setEnabled(self.clip.isChecked())
        precise_available = self.clip.isChecked() and not self.compress.isChecked()
        self.precise_trim.setEnabled(precise_available)
        self.allow_trim_reencode.setEnabled(precise_available and self.precise_trim.isChecked())
        self.clip_end.setEnabled(self.clip.isChecked())
        self.split_mode.setEnabled(self.split.isChecked())
        mode = self.split_mode.currentData()
        self.split_options.setEnabled(self.split.isChecked())
        for value, widget in (("count", self.split_count), ("duration", self.split_duration), ("size", self.split_size)):
            self.split_form.setRowVisible(widget, mode == value)
        self.size_safe.setVisible(mode == "size")
        self.split_count.setEnabled(self.split.isChecked() and mode == "count")
        self.split_duration.setEnabled(self.split.isChecked() and mode == "duration")
        self.split_size.setEnabled(self.split.isChecked() and mode == "size")
        self.size_safe.setEnabled(self.split.isChecked() and mode == "size")
        if self.compress.isChecked():
            parts = [t("视频重编码", "Video encoding")]
        elif precise_available and self.precise_trim.isChecked():
            parts = [t("精确截取 · 按需重编码", "Precise trim · encode as needed")]
        else:
            parts = [t("视频流复制 · 无重新编码", "Video stream copy · no re-encoding")]
        if self.clip.isChecked():
            parts.append(t("先截取 A/B", "Trim A/B first"))
        if self.split.isChecked():
            parts.append(t("再分割", "Then split") if self.clip.isChecked() else t("分割", "Split"))
        self.summary.setText(" · ".join(parts))
        self.range_changed()

    def range_changed(self, *_):
        if self._loading_settings:
            return
        if self.previewing_result:
            self.player.update_range(0, self.player.duration)
            return
        try:
            start = parse_time(self.clip_start.text()) if self.clip.isChecked() else 0.0
            end = parse_time(self.clip_end.text()) if self.clip.isChecked() and self.clip_end.text().strip() else self.player.duration
            self.player.update_range(start, end)
        except ValueError:
            pass

    def set_a(self, seconds):
        if self.previewing_result:
            return
        self.clip.setChecked(True)
        self.clip_start.setText(time_text(seconds))
        self.tabs.setCurrentIndex(1)

    def set_b(self, seconds):
        if self.previewing_result:
            return
        self.clip.setChecked(True)
        self.clip_end.setText(time_text(seconds))
        self.tabs.setCurrentIndex(1)

    def reset_range(self):
        self.clip_start.setText("00:00:00.000")
        self.clip_end.clear()

    def player_loaded(self, duration):
        if self.previewing_result:
            self.range_changed()
            return
        self.range_changed()

    def add_dialog(self):
        files, _ = QFileDialog.getOpenFileNames(self, t("添加视频", "Add videos"), "", t("视频文件", "Video files") + " (*.mp4 *.mkv *.mov *.avi *.webm *.m4v *.ts *.mts *.m2ts *.flv *.wmv *.mpg *.mpeg);;" + t("全部文件", "All files") + " (*)")
        self.add_files(files)

    def add_files(self, paths):
        self.editor_changed()
        initial = self.editor_values() if not self.files else None
        first = None
        for path in paths:
            source = str(Path(path).resolve())
            if not Path(source).is_file() or source in self.files:
                continue
            item = QTreeWidgetItem([Path(source).name])
            item.setToolTip(0, source)
            item.setData(0, Qt.ItemDataRole.UserRole, source)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(0, Qt.CheckState.Checked)
            self.files[source] = item
            self.source_settings.add(source, initial if not first else None)
            self.file_tree.addTopLevelItem(item)
            self.set_media_row(item, source)
            first = first or item
        if first:
            self.file_tree.setCurrentItem(first)
        self.update_sync_ui()

    def remove_files(self):
        self.remove_source_paths([item.data(0, Qt.ItemDataRole.UserRole) for item in self.file_tree.selectedItems()])

    def remove_source_paths(self, paths):
        self.editor_changed()
        self._loading_settings = True
        for source in paths:
            item = self.files.get(source)
            if item is None:
                continue
            self.file_tree.takeTopLevelItem(self.file_tree.indexOfTopLevelItem(item))
            self.files.pop(source, None)
            self.source_settings.sources.pop(source, None)
            self.release_media(source)
        self._loading_settings = False
        if not self.files:
            if not self.previewing_result:
                self.player.clear()
                previous_path, self.current_path = self.current_path, ""
                self.release_media(previous_path)
                self.source_title.setText(t("预览", "Preview"))
                self.info_label.clear()
            self.active_source = ""
            self._source_preview_path = ""
            self.apply_values(self.source_settings.defaults)
        elif self.active_source not in self.files:
            item = self.file_tree.currentItem() or next(iter(self.files.values()))
            self.file_tree.setCurrentItem(item)
            self.select_preview(item, None)
        self.update_sync_ui()

    def finish_source(self, identifier):
        source = self.jobs[identifier]["task"].source
        related = [self.jobs[key] for key in self.batch_ids if self.jobs[key]["task"].source == source]
        if any(job["status"] in {"queued", "running"} for job in related):
            return
        failed = next((job for job in reversed(related) if job["status"] == "error"), None)
        cancelled = next((job for job in reversed(related) if job["status"] == "cancelled"), None)
        if not failed and not cancelled:
            self.remove_source_paths([source])
            return
        job = failed or cancelled
        if source not in self.files:
            item = QTreeWidgetItem([Path(source).name])
            item.setData(0, Qt.ItemDataRole.UserRole, source)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            self.files[source] = item
            self.source_settings.add(source, draft_from_config(job["task"].config))
            self.file_tree.addTopLevelItem(item)
            self.set_media_row(item, source)
        item = self.files[source]
        item.setCheckState(0, Qt.CheckState.Unchecked)
        item.setForeground(0, QBrush(QColor("#ff928a")) if failed else QBrush())
        item.setToolTip(0, source + "\n" + job.get("error", t("已取消", "Cancelled")))
        self.update_sync_ui()

    def select_preview(self, item, previous):
        if not item or self._loading_settings:
            return
        path = item.data(0, Qt.ItemDataRole.UserRole)
        self.load_preview(path)

    def update_preview_title(self):
        name = Path(self.current_path).name
        self.source_title.setText(t("处理结果 · {name}", "Result · {name}", name=name) if self.previewing_result else name)

    def load_preview(self, path, result=False):
        if path == self.current_path and result == self.previewing_result:
            return
        self.editor_changed()
        if not self.previewing_result:
            self._source_preview_path = self.current_path
            if result:
                self._desired_audio_track = self.audio_track.currentData()
        self.previewing_result = result
        if not result and path in self.files:
            self.active_source = path
            self.apply_values(self.source_settings.get(path))
        previous_path = self.current_path
        self.current_path = path
        self.release_media(previous_path)
        self.update_preview_title()
        self.info_label.setText(t("读取媒体信息…", "Reading media information…"))
        self.update_sync_ui()
        self.player.set_editing_enabled(not result)
        self.player.load(path)
        if info := self.media_infos.get(path):
            self.update_preview_info(info)
        self.queue_media_probe(path)

    def release_media(self, path):
        if path not in self.files and path not in self.task_media_rows and path not in self.output_media_rows and path != self.current_path:
            self.media_infos.pop(path, None)
            self.media_covers.pop(path, None)

    def set_media_row(self, item, path, *, task=False):
        item.setData(0, MEDIA_PATH, path)
        if task:
            self.task_media_rows.setdefault(path, []).append(item)
        if info := self.media_infos.get(path):
            self.set_media_details(item, info)
        else:
            try:
                item.setData(0, MEDIA_DETAILS, format_size(Path(path).stat().st_size))
            except OSError:
                pass
        if icon := self.media_covers.get(path):
            item.setIcon(0, icon)
        self.queue_media_probe(path)

    def set_media_details(self, item, info):
        duration = time_text(info.duration).split(".")[0].removeprefix("00:")
        details = f"{info.width}×{info.height}  ·  {duration}  ·  {format_size(info.size)}"
        item.setData(0, MEDIA_DETAILS, details)
        if item.treeWidget() != self.task_tree:
            previous = item.toolTip(0).partition("\n")[2]
            item.setToolTip(0, "\n".join(filter(None, (info.path, details, previous))))

    def media_rows(self, path):
        if path in self.files:
            yield self.files[path]
        yield from self.task_media_rows.get(path, ())
        if path in self.output_media_rows:
            yield self.output_media_rows[path]

    def queue_media_probe(self, path):
        if path in self.probes or path in self.media_infos:
            return
        task = ProbeTask(path, self.cache)
        task.signals.ready.connect(self.probe_ready)
        task.signals.failed.connect(self.probe_failed)
        task.signals.cover.connect(self.probe_cover)
        task.signals.finished.connect(self.probe_finished)
        self.probes[path] = task
        self.pool.start(task, 1 if path == self.current_path else 0)

    def probe_cover(self, path, data):
        pixmap = QPixmap()
        if pixmap.loadFromData(data):
            icon = QIcon(pixmap)
            self.media_covers[path] = icon
            for item in self.media_rows(path):
                item.setIcon(0, icon)

    def probe_finished(self, path):
        self.probes.pop(path, None)
        self.release_media(path)

    def probe_ready(self, path, info):
        self.media_infos[path] = info
        for item in self.media_rows(path):
            self.set_media_details(item, info)
            if item.treeWidget() == self.task_tree:
                self.update_job_item(self.jobs[item.data(0, Qt.ItemDataRole.UserRole)])
        if path == self.current_path:
            self.update_preview_info(info)

    def update_preview_info(self, info):
        self.info_label.setText(f"{info.width} × {info.height}  ·  {info.fps:.3f} fps  ·  {time_text(info.duration)}  ·  {info.size / 1024**2:.1f} MiB  ·  {info.video_codec.upper()}")
        if self.previewing_result:
            return
        previous = self._loading_settings
        self._loading_settings = True
        desired = self.audio_track.currentData()
        self._desired_audio_track = desired if desired is not None else self._desired_audio_track
        self.audio_track.clear()
        self.audio_track.addItem(t("全部音轨", "All audio tracks"), -1)
        for index, audio in enumerate(info.audio):
            tags = audio.get("tags", {})
            self.audio_track.addItem(f"{index + 1} · {audio.get('codec_name', '')} · {tags.get('language', '')} {tags.get('title', '')}".strip(), index)
        index = self.audio_track.findData(getattr(self, "_desired_audio_track", -1))
        if index < 0:
            desired = self._desired_audio_track
            self.audio_track.addItem(t("音轨 {n}（不可用）", "Audio track {n} (unavailable)", n=desired + 1), desired)
            index = self.audio_track.count() - 1
        self.audio_track.setCurrentIndex(index)
        self._loading_settings = previous
        self.range_changed()

    def probe_failed(self, path, message):
        self.append_log(f"{Path(path).name} · {message}")
        if path == self.current_path:
            self.info_label.setText(t("媒体信息读取失败，查看日志。", "Unable to read media information; see the log."))

    def apply_selected_preset(self):
        self.apply_preset(self.preset_combo.currentData())

    def apply_preset(self, identifier):
        preset = self.store.get_preset(identifier)
        if not preset:
            raise UserError("预设不存在或已删除。", "The preset no longer exists.")
        try:
            value = asdict(self.snapshot())
        except UserError:
            value = asdict(JobConfig())
        value.update(preset["settings"])
        self.apply_config(JobConfig.from_dict(value))
        self.preset_combo.setCurrentIndex(self.preset_combo.findData(identifier))

    def save_preset(self):
        try:
            dialog = SavePresetDialog(self.store, self.snapshot(), self.preset_combo.currentData(), self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.refresh_presets()
                self.shell.refresh_if_owned()
        except Exception as error:
            error_message(self, error)

    def manage_presets(self):
        dialog = PresetManager(self.store, self.shell, self)
        dialog.chosen.connect(self.apply_preset)
        dialog.exec()
        self.refresh_presets()

    def open_settings(self):
        dialog = SettingsDialog(self.store, self.shell, self)
        dialog.changed.connect(self.retranslate)
        dialog.exec()

    def browse_output(self):
        path = QFileDialog.getExistingDirectory(self, t("选择输出文件夹", "Choose output folder"), self.output_dir.text())
        if path:
            self.output_dir.setText(path)

    def start_processing(self):
        try:
            sources = self.checked_sources()
            if not sources:
                raise UserError("请添加并勾选要处理的视频。", "Add and check the videos to process.")
            self.editor_changed()
            configs = {}
            for source in sources:
                try:
                    configs[source] = config_from_draft(self.source_settings.get(source))
                except UserError as error:
                    raise UserError("{name}：{error}", "{name}: {error}", name=Path(source).name, error=error.localized()) from error
            self.store.data["output_dir"] = self.output_dir.text().strip()
            self.store.save()
            self.enqueue(sources, configs)
        except Exception as error:
            error_message(self, error)

    def enqueue(self, sources, config, output_root=None, task_subfolders=None, *, supersede_errors=True):
        self.player.media.pause()
        tasks = []
        for source in sources:
            settings = config[source] if isinstance(config, dict) else config
            task = Task(uuid.uuid4().hex, str(Path(source).resolve()), JobConfig.from_dict(asdict(settings)),
                        self.output_dir.text().strip() if output_root is None else output_root,
                        self.store.data.get("task_subfolders", False) if task_subfolders is None else task_subfolders,
                        str(self.store.root / "tasks"))
            tasks.append(task)
        if not tasks:
            return
        if supersede_errors:
            paths = {task.source for task in tasks}
            for old_job in self.jobs.values():
                if old_job["status"] == "error" and old_job["task"].source in paths:
                    old_job["retried"] = True
                    self.update_job_item(old_job)
        if not any(job["status"] in {"queued", "running"} for job in self.jobs.values()):
            self.batch_ids = []
            self.progress_bar.setValue(0)
        for task in tasks:
            item = QTreeWidgetItem([Path(task.source).name, "", "0%"])
            item.setData(0, Qt.ItemDataRole.UserRole, task.identifier)
            item.setToolTip(0, task.source)
            self.task_tree.addTopLevelItem(item)
            self.set_media_row(item, task.source, task=True)
            self.jobs[task.identifier] = {"task": task, "item": item, "status": "queued", "fraction": 0.0, "result": None,
                                          "output_size": 0, "part_sizes": {}}
            self.batch_ids.append(task.identifier)
            self.update_job_item(self.jobs[task.identifier])
            self.task_queue.put(task)
            if source_item := self.files.get(task.source):
                source_item.setForeground(0, QBrush())
                source_item.setToolTip(0, task.source)
                source_item.setCheckState(0, Qt.CheckState.Checked)
        self.update_batch_progress()
        self.progress_label.setText(t("已排队 {n} 个任务", "Queued {n} tasks", n=len(self.batch_ids)))
        self.ensure_worker()

    def update_batch_progress(self):
        jobs = [self.jobs[identifier] for identifier in self.batch_ids]
        self.progress_bar.setValue(round(sum(job["fraction"] for job in jobs) / max(len(jobs), 1) * 1000))

    def ensure_worker(self):
        if self.worker and self.worker.isRunning():
            return
        if self.task_queue.empty():
            return
        self.worker = TaskWorker(self.task_queue, self.cache, self)
        self.worker.started_task.connect(self.job_started)
        self.worker.progress.connect(self.job_progress)
        self.worker.completed.connect(self.job_complete)
        self.worker.failed.connect(self.job_failed)
        self.worker.log.connect(self.append_log)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()
        self.refresh_result_actions()

    def job_started(self, identifier, path):
        job = self.jobs.get(identifier)
        if not job:
            return
        job["status"] = "running"
        self.update_job_item(job)
        self.append_log(t("开始处理：{name}", "Processing: {name}", name=Path(path).name))

    def job_progress(self, identifier, data):
        job = self.jobs.get(identifier)
        if not job or job["status"] in {"complete", "error", "cancelled"}:
            return
        job["fraction"] = max(job["fraction"], min(1.0, max(0.0, data["fraction"])))
        if "output_size" in data:
            job["output_size"] = data["output_size"]
        if "part_sizes" in data:
            job["part_sizes"] = dict(data["part_sizes"])
        self.update_job_item(job)
        self.update_batch_progress()
        speed = data.get("speed", "")
        self.progress_label.setText(f"{Path(job['task'].source).name} · {data['stage']} · {data['fraction'] * 100:.1f}%  {speed}")

    def job_complete(self, identifier, result):
        job = self.jobs.get(identifier)
        if not job:
            return
        job.update(status="complete", fraction=1.0, result=result, output_size=result.output_size, part_sizes={})
        self.update_batch_progress()
        for path in result.outputs:
            try:
                job["part_sizes"][Path(path).name] = Path(path).stat().st_size
            except OSError:
                pass
        self.update_job_item(job)
        self.refresh_result_actions()
        self.finish_source(identifier)
        self.append_log(t("完成：{n} 个文件，{size:.2f} MiB，用时 {seconds:.1f} 秒。", "Complete: {n} files, {size:.2f} MiB, {seconds:.1f} seconds.", n=len(result.outputs), size=result.output_size / 1024**2, seconds=result.elapsed))

    def job_failed(self, identifier, message, cancelled=False):
        job = self.jobs.get(identifier)
        if not job:
            return
        job.update(status="cancelled" if cancelled else "error", fraction=1.0, error=message, part_sizes={})
        self.update_batch_progress()
        job["item"].setToolTip(1, message)
        self.update_job_item(job)
        self.refresh_result_actions()
        self.finish_source(identifier)
        self.append_log(message)

    def update_job_item(self, job):
        labels = {"queued": ("排队", "Queued"), "running": ("处理中", "Running"), "complete": ("完成", "Complete"), "error": ("失败", "Failed"), "cancelled": ("已取消", "Cancelled")}
        job["item"].setText(1, t(*labels[job["status"]]))
        if job["status"] == "error" and job.get("retried"):
            job["item"].setText(1, t("失败（已重新提交）", "Failed (resubmitted)"))
        job["item"].setText(2, "—" if job["status"] in {"error", "cancelled"} else f"{job['fraction'] * 100:.0f}%")
        size = job.get("output_size", 0)
        visible = job["status"] in {"running", "complete"}
        job["item"].setText(3, format_size(size) if visible else "—")
        if visible:
            tooltip = t("输出合计：{n:,} 字节", "Total output: {n:,} bytes", n=size)
            config = job["task"].config
            if config.split and config.split_mode == "size":
                largest = max(job.get("part_sizes", {}).values(), default=0)
                limit = config.split_size_mb * 1024**2
                tooltip += "\n" + t("每段目标：{target}；目前最大片段：{largest}（合计不是单段上限）", "Per-part target: {target}; largest part: {largest} (the total is not a per-part limit)", target=format_size(limit), largest=format_size(largest))
                if largest > limit:
                    job["item"].setText(3, format_size(size) + " ↑")
                    tooltip += "\n" + t("已有片段超过目标大小。", "A part has exceeded the target size.")
            if job["status"] == "running":
                tooltip += "\n" + t("约每半秒刷新；最终大小以处理完成为准。", "Updated about every half second; final size is confirmed on completion.")
            job["item"].setToolTip(3, tooltip)
        else:
            job["item"].setToolTip(3, t("未保留成功输出；处理中曾写入 {size}。", "No successful output retained; {size} was written during processing.", size=format_size(size)) if size else "")
        row = job["item"]
        fields = [row.text(column) for column in (1, 2) if row.text(column) != "—"]
        count = len(job["result"].outputs) if job["result"] else len(job["part_sizes"])
        parts = t("{n} 个", "{n} files", n=count) if count > 1 else ""
        size_text = t("输出 {size}", "Out {size}", size=row.text(3)) if visible else ""
        row.setData(0, TASK_DETAILS, " · ".join(fields))
        row.setData(0, TASK_OUTPUT, " · ".join(filter(None, (size_text, parts))))
        row.setToolTip(0, "\n".join(value for value in (
            job["task"].source, row.data(0, MEDIA_DETAILS), parts, row.toolTip(1), row.toolTip(3)) if value))
        if self.output_dialog and self.output_dialog.job is job:
            self.refresh_task_details()
        if row.isSelected():
            self.update_details_action()

    def clear_task_list(self):
        if self.tasks_active():
            return
        if self.output_dialog:
            self.output_dialog.close()
        self.jobs.clear()
        self.batch_ids.clear()
        paths = list(self.task_media_rows)
        self.task_media_rows.clear()
        self.task_tree.clear()
        for path in paths:
            self.release_media(path)
        self.progress_bar.setValue(0)
        self.progress_label.setText(t("准备就绪 · 勾选素材后开始处理", "Ready · check sources and start processing"))
        self.refresh_result_actions()

    def tasks_active(self):
        return self.worker is not None or not self.task_queue.empty() or any(job["status"] in {"queued", "running"} for job in self.jobs.values())

    def worker_finished(self):
        finished = self.sender()
        if finished is not self.worker:
            if finished:
                finished.deleteLater()
            return
        if self.worker:
            self.worker.deleteLater()
            self.worker = None
        if not self.task_queue.empty():
            self.ensure_worker()
            self.refresh_result_actions()
            return
        self.update_batch_summary()
        self.update_batch_progress()
        self.ensure_worker()
        self.refresh_result_actions()

    def update_batch_summary(self):
        jobs = [self.jobs[identifier] for identifier in self.batch_ids]
        successful = sum(job["status"] == "complete" for job in jobs)
        failed = sum(job["status"] == "error" for job in jobs)
        cancelled = sum(job["status"] == "cancelled" for job in jobs)
        self.progress_label.setText(t("任务结束 · 完成 {done} · 失败 {failed} · 取消 {cancelled}", "Tasks finished · complete {done} · failed {failed} · cancelled {cancelled}", done=successful, failed=failed, cancelled=cancelled))

    def result_paths(self, selected=True, current_batch=False):
        paths = []
        jobs = [self.jobs[key] for key in self.batch_ids] if current_batch else self.jobs.values()
        items = self.task_tree.selectedItems() if selected else [job["item"] for job in jobs]
        for item in items:
            job = self.jobs.get(item.data(0, Qt.ItemDataRole.UserRole))
            if not job or job["status"] != "complete" or not job["result"]:
                continue
            paths.extend(job["result"].outputs)
        return list(dict.fromkeys(paths))

    def refresh_result_actions(self):
        if not hasattr(self, "cancel_button"):
            return
        selected = self.result_paths()
        self.update_details_action()
        self.copy_result_button.setEnabled(bool(selected))
        self.open_video_button.setEnabled(bool(selected))
        self.preview_result_button.setEnabled(bool(selected))
        active = self.tasks_active()
        self.clear_tasks_button.setEnabled(bool(self.jobs) and not active)
        copying = bool(self.jobs) and not active
        self.cancel_button.setText(t("复制文件", "Copy files") if copying else t("取消任务", "Cancel tasks"))
        self.cancel_button.setEnabled(active or bool(self.result_paths(False, current_batch=True)))
        object_name = "primary" if copying else "danger"
        if self.cancel_button.objectName() != object_name:
            self.cancel_button.setObjectName(object_name)
            self.cancel_button.style().unpolish(self.cancel_button)
            self.cancel_button.style().polish(self.cancel_button)
        self.cancel_button.setToolTip(t("复制本轮成功的视频，可直接粘贴到资源管理器。历史结果可在队列中选中复制。", "Copy successful videos from this round. Select older results in the queue to copy them.") if copying else "")

    def task_footer_action(self):
        if self.worker is not None or not self.task_queue.empty():
            self.cancel_tasks()
        else:
            self.copy_result_files(self.result_paths(False, current_batch=True))

    def copy_selected_results(self):
        self.copy_result_files(self.result_paths())

    def copy_result_files(self, paths):
        if not paths:
            return
        missing = [path for path in paths if not Path(path).is_file()]
        if missing:
            error_message(self, UserError("文件已移动或删除，请重新选择：\n{path}", "Files were moved or deleted. Select again:\n{path}", path="\n".join(missing)))
            return
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(Path(path).resolve())) for path in paths])
        # Qt maps local URLs to Windows CF_HDROP. Explicitly request copy, never cut.
        mime.setData('application/x-qt-windows-mime;value="Preferred DropEffect"', (1).to_bytes(4, "little"))
        QApplication.clipboard().setMimeData(mime)
        self.progress_label.setText(t("已复制 {n} 个视频文件 · 可直接粘贴", "Copied {n} video files · ready to paste", n=len(paths)))

    def choose_result(self, preview=False):
        paths = self.result_paths()
        if not paths:
            return None
        if len(paths) > 1:
            choices = [f"{index + 1}. {Path(path).name}" for index, path in enumerate(paths)]
            choice, accepted = QInputDialog.getItem(self, t("预览", "Preview") if preview else t("打开视频", "Open video"),
                                                    t("选择视频文件", "Choose a video file"), choices, 0, False)
            if not accepted:
                return None
            path = paths[choices.index(choice)]
        else:
            path = paths[0]
        if not Path(path).is_file():
            error_message(self, UserError("文件已移动或删除：{path}", "File was moved or deleted: {path}", path=path))
            return None
        return path

    def open_result(self):
        if path := self.choose_result():
            self.open_path(path)

    def open_path(self, path):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).resolve()))):
            error_message(self, UserError("无法打开视频，请检查系统的默认视频播放器。", "Unable to open the video. Check the default video player in Windows."))

    def preview_result(self):
        if path := self.choose_result(preview=True):
            self.preview_path(path)

    def preview_path(self, path):
        if not Path(path).is_file():
            error_message(self, UserError("文件已移动或删除：{path}", "File was moved or deleted: {path}", path=path))
            return
        if self.output_dialog:
            self.output_dialog.close()
        self.load_preview(path, result=True)

    def selected_task(self):
        selected = self.task_tree.selectedItems()
        return self.jobs.get(selected[0].data(0, Qt.ItemDataRole.UserRole)) if len(selected) == 1 else None

    def update_details_action(self):
        job = self.selected_task()
        self.task_details_button.setEnabled(bool(job and (job["result"] or job["task"].config.split)))

    def show_task_details(self, job=None):
        job = job if isinstance(job, dict) else self.selected_task()
        if not job or not (job["result"] or job["task"].config.split):
            return
        if self.output_dialog:
            self.output_dialog.close()
        dialog = QDialog(self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.setWindowTitle(t("任务详情", "Task details"))
        dialog.resize(690, 485)
        dialog.job = job
        layout = QVBoxLayout(dialog)
        source_name = QLabel(Path(job["task"].source).name)
        source_name.setObjectName("section")
        source_name.setWordWrap(True)
        layout.addWidget(source_name)
        dialog.summary = QLabel()
        layout.addWidget(dialog.summary)
        dialog.tree = QTreeWidget()
        dialog.tree.setHeaderHidden(True)
        dialog.tree.setRootIsDecorated(False)
        dialog.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        dialog.tree.setItemDelegate(MediaRowDelegate(dialog.tree))
        layout.addWidget(dialog.tree, 1)
        dialog.path = QLineEdit()
        dialog.path.setReadOnly(True)
        dialog.path.setPlaceholderText(t("选中成品后可复制完整路径", "Select an output to copy its full path"))
        layout.addWidget(dialog.path)
        actions = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        dialog.copy = actions.addButton(t("复制文件", "Copy files"), QDialogButtonBox.ButtonRole.ActionRole)
        dialog.open_video = actions.addButton(t("打开视频", "Open video"), QDialogButtonBox.ButtonRole.ActionRole)
        dialog.preview = actions.addButton(t("预览", "Preview"), QDialogButtonBox.ButtonRole.ActionRole)
        layout.addWidget(actions)
        actions.rejected.connect(dialog.close)

        def selection():
            return [item.data(0, MEDIA_PATH) for item in dialog.tree.selectedItems() if item.data(0, MEDIA_PATH)]

        def enable_actions():
            paths = selection()
            dialog.copy.setEnabled(bool(paths))
            dialog.open_video.setEnabled(len(paths) == 1)
            dialog.preview.setEnabled(len(paths) == 1)
            dialog.path.setText(paths[0] if len(paths) == 1 else "")
            dialog.path.setCursorPosition(0)

        dialog.tree.itemSelectionChanged.connect(enable_actions)
        dialog.copy.clicked.connect(lambda: self.copy_result_files(selection()))
        dialog.open_video.clicked.connect(lambda: self.open_path(selection()[0]))
        dialog.preview.clicked.connect(lambda: self.preview_path(selection()[0]))
        dialog.tree.itemDoubleClicked.connect(lambda item, _: self.preview_path(item.data(0, MEDIA_PATH)) if item.data(0, MEDIA_PATH) else None)
        shortcut = QShortcut(QKeySequence.StandardKey.Copy, dialog.tree)
        shortcut.activated.connect(lambda: self.copy_result_files(selection()))
        dialog.finished.connect(self.close_task_details)
        self.output_dialog = dialog
        self.refresh_task_details()
        if dialog.tree.topLevelItemCount():
            dialog.tree.setCurrentItem(dialog.tree.topLevelItem(0))
        enable_actions()
        dialog.show()

    def close_task_details(self):
        self.output_dialog = None
        paths = list(self.output_media_rows)
        self.output_media_rows.clear()
        for path in paths:
            self.release_media(path)

    def refresh_task_details(self):
        dialog = self.output_dialog
        job = dialog.job
        dialog.summary.setText(" · ".join(filter(None, (job["item"].data(0, TASK_DETAILS), job["item"].data(0, TASK_OUTPUT)))))
        if job["result"]:
            if self.output_media_rows:
                return
            dialog.tree.clear()
            for path in job["result"].outputs:
                item = QTreeWidgetItem([Path(path).name])
                item.setToolTip(0, path)
                dialog.tree.addTopLevelItem(item)
                self.output_media_rows[path] = item
                self.set_media_row(item, path)
            if dialog.tree.topLevelItemCount():
                dialog.tree.setCurrentItem(dialog.tree.topLevelItem(0))
            return
        sizes = job["part_sizes"]
        if getattr(dialog, "live_sizes", None) == sizes:
            return
        dialog.live_sizes = dict(sizes)
        dialog.tree.clear()
        if job["status"] in {"queued", "running"}:
            for name, size in sizes.items():
                item = QTreeWidgetItem([name])
                item.setData(0, TASK_DETAILS, format_size(size))
                dialog.tree.addTopLevelItem(item)

    def activate_result(self, item, column=0):
        job = self.jobs.get(item.data(0, Qt.ItemDataRole.UserRole))
        if job and job["result"]:
            outputs = job["result"].outputs
            if len(outputs) > 1:
                self.show_task_details(job)
            elif outputs:
                self.preview_path(outputs[0])

    def result_menu(self, point):
        item = self.task_tree.itemAt(point)
        if not item:
            return
        if not item.isSelected():
            self.task_tree.setCurrentItem(item)
        menu = self.create_result_menu()
        menu.actions()[0].setEnabled(self.task_details_button.isEnabled())
        for action in menu.actions()[1:4]:
            action.setEnabled(bool(self.result_paths()))
        menu.exec(self.task_tree.viewport().mapToGlobal(point))
        menu.deleteLater()

    def create_result_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(STYLE)
        for chinese, english, callback in (("详情", "Details", self.show_task_details),
                                           ("复制文件", "Copy files", self.copy_selected_results),
                                           ("打开视频", "Open video", self.open_result),
                                           ("预览", "Preview", self.preview_result),
                                           ("打开输出", "Open output", self.open_output)):
            menu.addAction(t(chinese, english), callback)
        return menu

    def cancel_tasks(self):
        if self.worker:
            self.worker.cancel()
        while True:
            try:
                task = self.task_queue.get_nowait()
            except queue.Empty:
                break
            job = self.jobs[task.identifier]
            job.update(status="cancelled", fraction=1.0)
            self.update_job_item(job)
            self.task_queue.task_done()
            self.finish_source(task.identifier)
        self.update_batch_progress()

    def retry_failed(self):
        for job in list(self.jobs.values()):
            if job["status"] == "error" and not job.get("retried"):
                task = job["task"]
                self.enqueue([task.source], task.config, task.output_root, task.task_subfolders, supersede_errors=False)
                job["retried"] = True
                self.update_job_item(job)

    def open_output(self):
        item = self.task_tree.currentItem()
        job = self.jobs.get(item.data(0, Qt.ItemDataRole.UserRole)) if item else None
        if job and job["result"]:
            QDesktopServices.openUrl(QUrl.fromLocalFile(job["result"].directory))
        elif self.output_dir.text():
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.output_dir.text()))

    def append_log(self, message):
        stamp = datetime.now().strftime("[%H:%M:%S]")
        self.log_view.appendPlainText("\n".join(f"{stamp} {line}" for line in str(message).splitlines() or [""]))

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.add_files([url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()])
        event.acceptProposedAction()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            if QMessageBox.question(self, t("退出", "Exit"), t("有任务正在处理，是否取消并退出？", "A task is running. Cancel it and exit?")) != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.cancel_tasks()
            if not self.worker.wait(8000):
                event.ignore()
                return
        for task in list(self.probes.values()):
            task.runner.cancel()
        self.pool.waitForDone(5000)
        self.player.close_player()
        try:
            config = asdict(self.snapshot())
            config.update(clip=False, clip_start=0.0, clip_end=None)
            self.store.data.update(last_config=config, output_dir=self.output_dir.text().strip())
            self.store.save()
        except (OSError, UserError):
            pass
        event.accept()
