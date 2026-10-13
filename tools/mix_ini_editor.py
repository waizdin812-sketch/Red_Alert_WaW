#!/usr/bin/env python3
"""Open a Westwood MIX archive and edit its named INI entries."""

from __future__ import annotations

import hashlib
import os
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def decode_ini_bytes(data: bytes) -> str:
    """Decode common game INI encodings, falling back without data loss."""
    return decode_ini_with_encoding(data)[0]


def decode_ini_with_encoding(data: bytes) -> tuple[str, str]:
    """Remember the detected encoding, including the presence of a UTF-8 BOM."""
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig"), "utf-8-sig"
    for encoding in ("utf-8", "gbk", "cp1252", "latin1"):
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue


def encode_ini_text(text: str, original: bytes) -> bytes:
    """Preserve encoding and the original line ending convention on save."""
    content, encoding = decode_ini_with_encoding(original)
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    if text == normalized:
        return original
    newline = "\r\n" if "\r\n" in content else ("\r" if "\r" in content else "\n")
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", newline).encode(encoding)


def replace_mix_entry(reader, entry, replacement: bytes) -> bytes:
    """Rebuild a MIX, preserving entry order, hashes, flags and encryption."""
    from launcher_lib.utils.mix.crypto import BlowfishWW, get_blowfish_key

    if not any(candidate is entry for candidate in reader.entries):
        raise ValueError("当前条目不属于此 MIX")
    data = reader.data
    modern = data[:2] == b"\0\0"
    flags = struct.unpack_from("<H", data, 2)[0] if modern else 0
    if flags & ~3:
        raise ValueError("不支持此 MIX 的标志位，无法安全写回")
    count = len(reader.entries)
    header_size = 6 + count * 12
    cipher = None
    if flags & 2:
        cipher = BlowfishWW(get_blowfish_key(data[4:84]))
        body_start = 84 + ((header_size + 7) & ~7)
        original_header = cipher.decipher(data[84:body_start])
    else:
        start = 4 if modern else 0
        body_start = start + header_size
        original_header = data[start:body_start]
    body_size = struct.unpack_from("<I", original_header, 2)[0]
    body_end = body_start + body_size
    checksum_size = 20 if flags & 1 else 0
    if len(data) != body_end + checksum_size:
        raise ValueError("MIX 数据长度异常，无法安全写回")
    body = bytearray()
    index = bytearray()
    for candidate in reader.entries:
        if not body_start <= candidate.offset <= candidate.offset + candidate.size <= body_end:
            raise ValueError("MIX 条目超出数据区，无法安全写回")
        payload = replacement if candidate is entry else bytes(reader.read(candidate))
        index.extend(struct.pack("<III", candidate.hash, len(body), len(payload)))
        body.extend(payload)
    header = struct.pack("<HI", count, len(body)) + index
    if cipher is not None:
        header += original_header[len(header):]
        prefix = data[:84] + cipher.encipher(header)
    else:
        prefix = (data[:4] if modern else b"") + header
    checksum = hashlib.sha1(body).digest() if flags & 1 else b""
    return prefix + body + checksum


def save_mix_entry(path: Path, reader, entry, replacement: bytes):
    """Validate the rebuilt archive before atomically replacing the source."""
    rebuilt = replace_mix_entry(reader, entry, replacement)
    updated = type(reader)(rebuilt)
    if len(updated.entries) != len(reader.entries):
        raise ValueError("写回验证失败：条目数不一致")
    for old, new in zip(reader.entries, updated.entries):
        expected = replacement if old is entry else reader.read(old)
        if old.hash != new.hash or updated.read(new) != expected:
            raise ValueError("写回验证失败：条目内容不一致")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(rebuilt)
            stream.flush()
            os.fsync(stream.fileno())
        if path.read_bytes() != reader.data:
            raise ValueError("MIX 已被其他程序修改，请重新打开后再编辑")
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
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
            self.mix_path = None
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
            save_button.setShortcut("Ctrl+S")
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
            self.mix_path = path.resolve()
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
            self.status.setText(f"正在编辑：{name}（保存将替换 MIX 中的原 INI）")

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
                entry_index = self.reader.entries.index(self.current_entry)
                original = bytes(self.reader.read(self.current_entry))
                replacement = encode_ini_text(self.editor.toPlainText(), original)
                updated = save_mix_entry(self.mix_path, self.reader, self.current_entry, replacement)
            except Exception as exc:
                QMessageBox.critical(self, "保存失败", str(exc))
                return
            self.reader = updated
            self.current_entry = updated.entries[entry_index]
            for row, entry in enumerate(updated.entries):
                item = self.file_list.item(row)
                item.setData(Qt.UserRole, entry)
                item.setToolTip(f"{display_entry_name(entry, self.names)}  |  {entry.size:,} bytes")
            self.current_text = self.editor.toPlainText()
            self.editor.document().setModified(False)
            self.status.setText(f"已保存到 {self.mix_path}：{self.current_name}")

    app = QApplication(sys.argv)
    window = MixIniEditor()
    window.show()
    if len(sys.argv) > 1:
        window.load_mix(Path(sys.argv[1]))
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())

