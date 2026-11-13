"""Map-name suggestions shared by the skirmish and room map lists."""

from functools import lru_cache
import unicodedata

from opencc import OpenCC
from PyQt5.QtCore import Qt, QModelIndex, QTimer, QEvent
from PyQt5.QtGui import QStandardItem, QStandardItemModel
from PyQt5.QtWidgets import QCompleter, QLineEdit

_simplifier = OpenCC('t2s')


@lru_cache(maxsize=4096)
def normalize_map_name(text):
    return _simplifier.convert(unicodedata.normalize('NFKC', text)).casefold().strip()


class MapSearchEdit(QLineEdit):
    """Suggest matching map names; only an explicit confirmation changes maps."""

    def __init__(self, map_list, parent=None):
        super().__init__(parent)
        self._map_list = map_list
        map_list.installEventFilter(self)
        self.setEnabled(map_list.isEnabled())
        self.setPlaceholderText('搜索地图...')
        self.setClearButtonEnabled(True)
        self.setMinimumWidth(0)
        self._matches = QStandardItemModel(self)
        self._completer = QCompleter(self._matches, self)
        self._completer.setCompletionMode(QCompleter.UnfilteredPopupCompletion)
        self._completer.setMaxVisibleItems(8)
        self.setCompleter(self._completer)
        self._completer.popup().setStyleSheet(
            'QAbstractItemView { color: #FFD400; background: #2b0b0b; '
            'border: 1px solid #440000; selection-background-color: #5a0f0f; '
            'selection-color: white; }')
        self._completer.activated[QModelIndex].connect(self._select_match)
        self.textChanged.connect(self._update_matches)
        self.returnPressed.connect(self._confirm_search)
        # Filters rebuild lists in batches, sometimes with signals blocked.
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.timeout.connect(self._update_matches)
        model = map_list.model()
        for signal in (model.rowsInserted, model.rowsRemoved, model.modelReset, model.dataChanged):
            signal.connect(lambda *args: self._refresh_timer.start(0))

    def eventFilter(self, watched, event):
        if watched is self._map_list and event.type() == QEvent.EnabledChange:
            self.setEnabled(self._map_list.isEnabled())
        return super().eventFilter(watched, event)

    def _update_matches(self, *_):
        self._matches.clear()
        query = normalize_map_name(self.text())
        if query:
            matches = []
            for row in range(self._map_list.count()):
                item = self._map_list.item(row)
                name = normalize_map_name(item.text())
                if query in name:
                    matches.append((name != query, row, item.text()))
            for _, row, name in sorted(matches):
                match = QStandardItem(name)
                match.setData(row, Qt.UserRole)
                self._matches.appendRow(match)
        count = self._matches.rowCount()
        self.setToolTip(f'找到 {count} 张地图，回车选中' if count else
                        ('当前模式和人数筛选下没有匹配地图' if query else '搜索当前列表中的地图'))
        if count and self.hasFocus() and self._map_list.isEnabled():
            self._completer.popup().setFont(self.font())
            self._completer.complete()
        else:
            self._completer.popup().hide()

    def _select_match(self, index):
        if not index.isValid() or not self._map_list.isEnabled():
            return
        row = index.data(Qt.UserRole)
        if isinstance(row, int) and 0 <= row < self._map_list.count():
            self._map_list.setCurrentRow(row)
            self._map_list.scrollToItem(self._map_list.item(row))
            self._completer.popup().hide()

    def _confirm_search(self):
        if self._refresh_timer.isActive():
            self._refresh_timer.stop()
            self._update_matches()
        index = self._completer.popup().currentIndex()
        if not self._completer.popup().isVisible() or not index.isValid():
            index = self._matches.index(0, 0)
        self._select_match(index)
