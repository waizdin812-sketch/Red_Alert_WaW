#!/usr/bin/env python3
"""Open a Westwood MIX archive and edit its named INI entries."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def decode_ini_bytes(data: bytes) -> str:
    """Decode common game INI encodings, falling back without data loss."""
    for encoding in ("utf-8-sig", "gbk", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("latin1")


def list_ini_entries(reader, names: dict[int, str]):
    """Return named INI entries in archive order."""
    return [
        (name, entry)
        for entry in reader.entries
        if (name := names.get(entry.hash)) and name.lower().endswith(".ini")
    ]


def display_entry_name(entry, names: dict[int, str]) -> str:
    """Return the resolved filename or a stable hash label."""
    return names.get(entry.hash, f"<unknown {entry.hash:08X}>")


def main() -> int:
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import (
        QApplication, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
        QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton,
        QPlainTextEdit, QSplitter, QVBoxLayout, QWidget,
    )

    from launcher_lib.utils.basereader import MixReader
    from launcher_lib.core.config import GLOBAL_MIX_DATABASE_URL
    from launcher_lib.utils.mix.names import (
        ensure_global_mix_database, parse_global_mix_database, resolve_mix_names,
    )

    class MixIniEditor(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("MIX / INI 浏览与编辑")
            self.resize(1100, 720)
            self.reader = None
            self.names = {}
            self.current_entry = None
            self.current_name = None
            self.current_text = None

            self.file_list = QListWidget()
            self.file_list.itemDoubleClicked.connect(self.open_item)
            self.editor = QPlainTextEdit()
            self.editor.setLineWrapMode(QPlainTextEdit.NoWrap)
            self.editor.setPlaceholderText("双击左侧的 .ini 文件以查看和编辑")
            self.search = QLineEdit()
            self.search.setPlaceholderText("搜索当前 INI")
            self.search.returnPressed.connect(self.find_next)
            self.status = QLabel("请选择一个 MIX 文件")

            open_button = QPushButton("打开 MIX…")
            open_button.clicked.connect(self.choose_mix)
            save_button = QPushButton("另存 INI…")
            save_button.clicked.connect(self.save_ini)
            find_button = QPushButton("查找下一个")
            find_button.clicked.connect(self.find_next)
            top = QHBoxLayout()
            top.addWidget(open_button)
            top.addWidget(QLabel("搜索："))
            top.addWidget(self.search, 1)
            top.addWidget(find_button)
            top.addWidget(save_button)

            splitter = QSplitter(Qt.Horizontal)
            splitter.addWidget(self.file_list)
            splitter.addWidget(self.editor)
            splitter.setStretchFactor(1, 1)
            layout = QVBoxLayout()
            layout.addLayout(top)
            layout.addWidget(splitter, 1)
            layout.addWidget(self.status)
            central = QWidget()
            central.setLayout(layout)
            self.setCentralWidget(central)

        def choose_mix(self):
            path, _ = QFileDialog.getOpenFileName(
                self, "选择 MIX 文件", str(ROOT), "MIX 文件 (*.mix);;所有文件 (*)")
            if path:
                self.load_mix(Path(path))

        def load_mix(self, path: Path):
            try:
                reader = MixReader(path.read_bytes())
                database = ROOT / ".temp" / "global mix database.dat"
                if not database.is_file():
                    try:
                        ensure_global_mix_database(str(database), GLOBAL_MIX_DATABASE_URL)
                    except Exception:
                        pass
                try:
                    names = resolve_mix_names(reader, database if database.is_file() else None)
                except (OSError, ValueError, UnicodeError) as exc:
                    # Some archives contain malformed optional local name tables;
                    # still show all hash entries and use the global map if available.
                    names = {}
                    if database.is_file():
                        try:
                            names = parse_global_mix_database(database.read_bytes())
                        except (OSError, ValueError, UnicodeError):
                            pass
                    self.status.setText(f"MIX 内名称表不可用（{exc}），已使用全局名称库回退")
            except Exception as exc:
                QMessageBox.critical(self, "无法打开 MIX", str(exc))
                return
            self.reader, self.names = reader, names
            self.current_entry = self.current_name = self.current_text = None
            self.editor.clear()
            self.file_list.clear()
            for entry in reader.entries:
                name = display_entry_name(entry, names)
                item = QListWidgetItem(name)
                item.setData(Qt.UserRole, entry)
                item.setToolTip(f"{name}  |  {entry.size:,} bytes")
                if not name.lower().endswith(".ini"):
                    item.setForeground(Qt.gray)
                self.file_list.addItem(item)
            self.status.setText(f"{path} — {len(reader.entries)} 个条目")

        def open_item(self, item):
            entry = item.data(Qt.UserRole)
            name = display_entry_name(entry, self.names)
            if not name.lower().endswith(".ini"):
                return
            try:
                content = decode_ini_bytes(bytes(self.reader.read(entry)))
            except Exception as exc:
                QMessageBox.critical(self, "读取失败", str(exc))
                return
            self.current_entry, self.current_name = entry, name
            self.current_text = content
            self.editor.setPlainText(content)
            self.status.setText(f"正在编辑：{name}（保存会导出为普通文件，不会改写 MIX）")

        def find_next(self):
            needle = self.search.text()
            if not needle:
                return
            if not self.editor.find(needle):
                cursor = self.editor.textCursor()
                cursor.movePosition(cursor.Start)
                self.editor.setTextCursor(cursor)
                if not self.editor.find(needle):
                    self.status.setText(f"未找到：{needle}")

        def save_ini(self):
            if self.current_entry is None:
                QMessageBox.information(self, "尚未打开 INI", "请先双击左侧的 INI 文件。")
                return
            path, _ = QFileDialog.getSaveFileName(
                self, "导出 INI", str(Path.cwd() / self.current_name), "INI 文件 (*.ini);;所有文件 (*)")
            if not path:
                return
            try:
                Path(path).write_text(self.editor.toPlainText(), encoding="utf-8", newline="")
            except OSError as exc:
                QMessageBox.critical(self, "保存失败", str(exc))
                return
            self.current_text = self.editor.toPlainText()
            self.status.setText(f"已导出：{path}")

    app = QApplication(sys.argv)
    window = MixIniEditor()
    window.show()
    if len(sys.argv) > 1:
        window.load_mix(Path(sys.argv[1]))
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())

