"""Height-for-width action layout following Qt's Flow Layout pattern."""

from PyQt5 import QtCore, QtWidgets


class WrappingLayout(QtWidgets.QLayout):
    def __init__(self, parent=None, spacing=6):
        super().__init__(parent)
        self._items = []
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(spacing)

    def addItem(self, item):
        self._items.append(item)
        self.invalidate()

    def insertItem(self, index, item):
        index = max(0, min(index, self.count()))
        self._items.insert(index, item)
        self.invalidate()

    def insertWidget(self, index, widget):
        """Insert a widget at an arbitrary position in the wrapping layout."""
        if widget is not None:
            self.insertItem(index, QtWidgets.QWidgetItem(widget))

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < self.count() else None

    def takeAt(self, index):
        if 0 <= index < self.count():
            item = self._items.pop(index)
            self.invalidate()
            return item
        return None

    def expandingDirections(self):
        return QtCore.Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._arrange(QtCore.QRect(0, 0, width, 0), False)

    def minimumSize(self):
        size = QtCore.QSize()
        for item in self._items:
            if not item.isEmpty():
                size = size.expandedTo(item.minimumSize())
        left, top, right, bottom = self.getContentsMargins()
        return size + QtCore.QSize(left + right, top + bottom)

    def sizeHint(self):
        return self.minimumSize()

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._arrange(rect, True)

    def _arrange(self, rect, apply):
        left, top, right, bottom = self.getContentsMargins()
        width = max(0, rect.width() - left - right)
        x, y, row_height = 0, 0, 0
        gap = max(0, self.spacing())
        # When every item fits on one row, let horizontally expanding widgets
        # consume the spare width instead of leaving an unused gap at the end.
        available_items = [item for item in self._items if not item.isEmpty()]
        natural_width = sum(item.sizeHint().width() for item in available_items)
        expandable = [item for item in available_items
                      if item.widget() is not None and
                      (isinstance(item.widget(), QtWidgets.QComboBox) or
                       bool(item.widget().sizePolicy().expandingDirections() &
                            QtCore.Qt.Horizontal))]
        extra_per_item = 0
        if (expandable and natural_width + gap * max(0, len(available_items) - 1)
                <= width):
            extra_per_item = (width - natural_width -
                              gap * max(0, len(available_items) - 1)) // len(expandable)
        for item in self._items:
            if item.isEmpty():
                continue
            hint = item.sizeHint()
            item_width = max(item.minimumSize().width(), min(hint.width(), width))
            if extra_per_item and item in expandable:
                item_width += extra_per_item
            item_height = (item.heightForWidth(item_width)
                           if item.hasHeightForWidth() else hint.height())
            if item_height < 0:
                item_height = hint.height()
            item_height = max(item.minimumSize().height(), item_height)
            if x and x + item_width > width:
                x, y, row_height = 0, y + row_height + gap, 0
            if apply:
                item.setGeometry(QtCore.QRect(rect.x() + left + x,
                                             rect.y() + top + y,
                                             item_width, item_height))
            x += item_width + gap
            row_height = max(row_height, item_height)
        return top + y + row_height + bottom
