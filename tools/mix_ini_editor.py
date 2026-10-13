#!/usr/bin/env python3
"""Open a Westwood MIX archive and edit its named INI entries."""

from __future__ import annotations

import sys
import os
import stat
import struct
import tempfile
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


def encode_ini_text(text: str, original_data: bytes) -> bytes:
    """Encode edited text while preserving the source encoding and newlines."""
    if original_data.startswith(b"\xef\xbb\xbf"):
        encoding = "utf-8-sig"
    else:
        encoding = "utf-8"
        try:
            original_data.decode("utf-8")
        except UnicodeDecodeError:
            try:
                original_data.decode("gbk")
                encoding = "gbk"
            except UnicodeDecodeError:
                encoding = "cp1252"
    newline = "\r\n" if b"\r\n" in original_data else "\n"
    normalized_text = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalized_text.replace("\n", newline).encode(encoding)


def build_mix_bytes(reader, target_entry, replacement: bytes) -> bytes:
    """Rebuild an unencrypted MIX while replacing one existing entry."""
    source = bytes(reader.data)
    is_new_format = source[:2] == b"\x00\x00"
    if is_new_format:
        flags = struct.unpack_from("<H", source, 2)[0]
        if flags & 0x02:
            raise ValueError("加密 MIX 暂不支持直接写回")
        if flags & 0x01:
            raise ValueError("带校验和的 MIX 暂不支持直接写回")
        header_size = 10
    else:
        header_size = 6

    payloads = []
    found = False
    for entry in reader.entries:
        data = replacement if entry is target_entry else bytes(reader.read(entry))
        found = found or entry is target_entry
        payloads.append((entry.hash, data))
    if not found:
        raise ValueError("目标 MIX 条目不存在")

    body = bytearray()
    index = bytearray()
    for file_hash, data in payloads:
        offset = len(body)
        body.extend(data)
        index.extend(struct.pack("<III", file_hash, offset, len(data)))
    count = len(payloads)
    if is_new_format:
        header = source[:4] + struct.pack("<HI", count, len(body))
    else:
        header = struct.pack("<HI", count, len(body))
    if len(header) != header_size:
        raise AssertionError("MIX header size mismatch")
    return header + index + body


def write_mix_entry(path: Path, reader, target_entry, replacement: bytes) -> bytes:
    """Atomically replace one entry and return the resulting archive bytes."""
    updated = build_mix_bytes(reader, target_entry, replacement)
    original_mode = stat.S_IMODE(path.stat().st_mode)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
        ) as temporary:
            temporary.write(updated)
            temporary.flush()
            os.fsync(temporary.fileno())
            os.chmod(temporary.name, original_mode)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
    except Exception:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except OSError:
                pass
        raise
    return updated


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
            self.mix_path = None
            self.current_source_data = None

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
            save_button = QPushButton("保存到 MIX")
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
            self.mix_path = path
            self.current_entry = self.current_name = self.current_text = None
            self.current_source_data = None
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
            self.current_source_data = bytes(self.reader.read(entry))
            self.editor.setPlainText(content)
            self.status.setText(f"正在编辑：{name}（保存会直接更新 MIX）")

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
            if self.current_entry is None or self.mix_path is None:
                QMessageBox.information(self, "尚未打开 INI", "请先双击左侧的 INI 文件。")
                return
            try:
                replacement = encode_ini_text(
                    self.editor.toPlainText(), self.current_source_data or b""
                )
                updated = write_mix_entry(
                    self.mix_path, self.reader, self.current_entry, replacement
                )
                self.reader = MixReader(updated)
                entries_by_hash = {entry.hash: entry for entry in self.reader.entries}
                self.current_entry = entries_by_hash[self.current_entry.hash]
                for index in range(self.file_list.count()):
                    item = self.file_list.item(index)
                    old_entry = item.data(Qt.UserRole)
                    item.setData(Qt.UserRole, entries_by_hash[old_entry.hash])
                self.current_source_data = replacement
                self.current_text = self.editor.toPlainText()
            except (OSError, ValueError, StopIteration) as exc:
                QMessageBox.critical(self, "保存失败", str(exc))
                return
            self.status.setText(f"已保存到 MIX：{self.mix_path}")

    app = QApplication(sys.argv)
    window = MixIniEditor()
    window.show()
    if len(sys.argv) > 1:
        window.load_mix(Path(sys.argv[1]))
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())

