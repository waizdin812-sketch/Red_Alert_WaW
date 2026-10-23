import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout, 
                             QPushButton, QScrollArea, QSizePolicy)
from PyQt5.QtGui import QPixmap, QFont, QFont, QIcon
from PyQt5.QtCore import Qt, QTimer

class CustomWidget(QWidget):
    def __init__(self, title, labels):
        super().__init__()

        layout = QVBoxLayout()
        # 标题
        title_label = QLabel(title)
        title_label.setFont(QFont("微软雅黑", 18))
        title_label.setAlignment(Qt.AlignLeft)
        layout.addWidget(title_label)

        label_style = """
QLabel#image_label {{
    border-image: url({image_path}) 0 0 0 0 stretch stretch;;
}}

QLabel#image_label::hover {{
    border-image: url({image_path}) 0 0 0 0 stretch stretch;
    border-width: 5px;
}}

QLabel#image_label::pressed {{
    border-image: url({image_path}) 0 0 0 0 stretch stretch;
    border-width: 10px;
}}
"""


        # 图片和标签的网格布局，3列
        grid_layout = QGridLayout()

        for i, (image_path, label_text) in enumerate(labels):
            # 创建图片的Label
            image_label = QLabel()
            image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            image_label.setAlignment(Qt.AlignCenter)

            # 使用样式表将图片设为border-image，随Label大小改变
            image_label.setObjectName("image_label")  # 给每个图片Label设置objectName
            image_label.setStyleSheet(label_style.format(image_path=image_path))
            # image_label.setStyleSheet(f"border-image: url({image_path}) 0 0 0 0 stretch stretch;")
            
            imagename = image_path.split('/')[1]
            imagename, suffix = imagename.split('.')
            if 'show' == imagename:
                ui_state = 0
            else:
                index = int(imagename.replace('logo_style', ''))
                if index <= 4:
                    ui_state = index - 1
                elif index > 5:
                    ui_state = index
                elif index == 5 and suffix == 'png':
                    ui_state = 4
                else:
                    ui_state = 5
            
            image_label.setProperty('ui_state', ui_state)
            image_label.setProperty('image_path', image_path)
            image_label.setMinimumSize(400, 300)
            # 创建文字的Label
            text_label = QLabel(label_text)
            text_label.setAlignment(Qt.AlignHCenter | Qt.AlignBottom)
            text_label.setFont(QFont("微软雅黑", 14))

            # 创建容器将图片和文字组合
            image_container = QVBoxLayout()
            image_container.addWidget(image_label)
            image_container.addWidget(text_label)

            # 将容器添加到网格布局中，3列布局
            grid_layout.addLayout(image_container, i // 3, i % 3)

        layout.addLayout(grid_layout)
        self.setLayout(layout)
        self.grid_layout = grid_layout
        self._selector = None

    def add_card(self, image_path, label_text):
        image_label = QLabel()
        image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setObjectName("image_label")
        image_label.setStyleSheet(
            'QLabel#image_label { border-image: url(%s) 0 0 0 0 stretch stretch; }' % image_path)
        filename = image_path.rsplit('/', 1)[-1]
        stem, suffix = filename.rsplit('.', 1)
        if stem == 'show':
            ui_state = 0
        else:
            index = int(stem.replace('logo_style', ''))
            ui_state = index - 1 if index <= 4 else index
            if index == 5:
                ui_state = 4 if suffix == 'png' else 5
        image_label.setProperty('ui_state', ui_state)
        image_label.setProperty('image_path', image_path)
        image_label.setMinimumSize(400, 300)
        text_label = QLabel(label_text)
        text_label.setAlignment(Qt.AlignHCenter | Qt.AlignBottom)
        text_label.setFont(QFont("微软雅黑", 14))
        item_index = self.grid_layout.count()
        card = QVBoxLayout()
        card.addWidget(image_label)
        card.addWidget(text_label)
        self.grid_layout.addLayout(card, item_index // 3, item_index % 3)
        selector = self._selector
        selector.image_labels.append(image_label)
        setattr(selector, str(ui_state), image_label)
        image_label.mousePressEvent = lambda event, lbl=image_label: selector.label_style_change(event, lbl)
        image_label.mouseDoubleClickEvent = lambda event, lbl=image_label: selector._on_label_double_click(event, lbl)
        image_label.setFixedSize(max(1, (selector.width() - 300) // 3),
                                 max(1, int((selector.width() - 300) // 3 * .75)))

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()

        # 设置窗口标题和大小
        self.setWindowTitle('风格选择')
        self.setGeometry(100, 100, 1500, 800)  # 初始窗口大小
        icon = QIcon()
        icon.addPixmap(QPixmap("./logo_trans.png"), QIcon.Normal, QIcon.Off)
        self.setWindowIcon(icon)

        screen = QApplication.primaryScreen()
        screen_rect = screen.availableGeometry()
        screen_width = screen_rect.width()
        screen_height = screen_rect.height()

        # Set the window size to half of the screen size
        window_width = screen_width // 2
        window_height = screen_height // 2

        # Center the window on the screen
        self.move((screen_width - window_width) // 2, (screen_height - window_height) // 2)

        # 主布局
        main_layout = QVBoxLayout()

        # 创建可滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # 禁用横向滚动条

        # 滚动区域的容器widget
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout()

        self.label_style = """
QLabel#image_label {{
    border-image: url({image_path}) 0 0 0 0 stretch stretch;;
}}

QLabel#image_label::hover {{
    border-image: url({image_path}) 0 0 0 0 stretch stretch;
    border-width: 5px;
}}

QLabel#image_label::pressed {{
    border-image: url({image_path}) 0 0 0 0 stretch stretch;
    border-width: 10px;
}}
"""

        # Install empty series immediately; populate cards over multiple event
        # loop turns so opening the page never creates all image widgets at once.
        world_war_unit_labels = [
            ("image/show.png", "默认"), ("image/logo_style2.jpg", "增幅磁暴坦克"), ("image/logo_style3.jpg", "炎龙坦克"),
            ("image/logo_style5.bmp", "超时空军团长"), ("image/logo_style6.bmp", "辐射工兵"), ("image/logo_style7.jpg", "自行火箭炮"),
            ("image/logo_style8.jpg", "白色死神"), ("image/logo_style9.jpg", "威龙战机"), ("image/logo_style10.png", "喀秋莎火箭炮"),
            ("image/logo_style11.jpg", "玛丽娜"), ("image/logo_style12.jpg", "格瓦拉"), ("image/logo_style15.jpg", "安娜"),
            ("image/logo_style30.png", "天气之子"), ("image/logo_style17.png", "法国（国家系列）"),
        ]

        # world_war_country_series = CustomWidget("世界战火国家系列", [
        #     ("image/show.png", "图片7"), ("image/logo_style2.jpg", "图片8"), ("image/logo_style3.jpg", "图片9"),
        #     ("image/logo_style4.png", "图片10"), ("image/logo_style5.png", "图片11"), ("image/logo_style6.bmp", "图片12")
        # ])

        other_style_labels = [
            ("image/logo_style4.png", "风格1"),  ("image/logo_style5.png", "风格2"), ("image/logo_style13.jpg", "风格3"),
            ("image/logo_style14.jpg", "风格4"), ("image/logo_style16.png", "风格5"), ("image/logo_style18.jpg", "风格6"),
            ("image/logo_style19.png", "风格7"), ("image/logo_style20.png", "风格8"), ("image/logo_style21.jpg", "风格9"),
            ("image/logo_style23.png", "风格10"),("image/logo_style24.png", "风格11"), ("image/logo_style25.png", "风格12"),
            ("image/logo_style26.png", "风格13"), ("image/logo_style27.png", "风格14"), ("image/logo_style28.png", "风格15"),
            ("image/logo_style29.png", "风格16"),
        ]

        # 添加系列到滚动布局
        world_war_unit_series = CustomWidget("世界战火系列", [])
        other_style_series = CustomWidget("其他风格系列", [])
        scroll_layout.addWidget(world_war_unit_series)
        # scroll_layout.addWidget(world_war_country_series)
        scroll_layout.addWidget(other_style_series)
        self._lazy_series = [
            (world_war_unit_series, world_war_unit_labels),
            (other_style_series, other_style_labels),
        ]
        world_war_unit_series._selector = self
        other_style_series._selector = self
        self._lazy_items = iter(
            (series, item) for series, items in self._lazy_series for item in items)
        self._lazy_timer = QTimer(self)
        self._lazy_timer.timeout.connect(self._add_next_style_card)

        # 设置滚动区域的widget
        scroll_widget.setLayout(scroll_layout)
        scroll_area.setWidget(scroll_widget)

        # 将滚动区域添加到主布局
        main_layout.addWidget(scroll_area)

        # 底部按钮（确定和取消）
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.confirm_button = QPushButton("确定")
        self.cancel_button = QPushButton("取消")
        self.confirm_button.setFont(QFont("微软雅黑", 14))
        self.cancel_button.setFont(QFont("微软雅黑", 14))
        button_layout.addWidget(self.confirm_button)
        button_layout.addWidget(self.cancel_button)

        # 将按钮布局添加到主布局
        main_layout.addLayout(button_layout)

        # 设置主窗口的布局
        self.setLayout(main_layout)

        # self.setStyleSheet("background-color: red;")
        
        self.image_labels = []
        for widget in self.findChildren(QLabel):
            if widget.objectName() == "image_label":
                ui_state = widget.property('ui_state')
                setattr(self, str(ui_state), widget)
                self.image_labels.append(widget)
                widget.mousePressEvent = lambda event, lbl=widget: self.label_style_change(event, lbl)
                widget.mouseDoubleClickEvent = lambda event, lbl=widget: self._on_label_double_click(event, lbl)
        
        self.last_select = None
        # 双击回调，由外部（style_mixin）设置
        self._double_click_callback = None
        self._lazy_timer.start(0)

    def _add_next_style_card(self):
        # A handful per tick keeps the launcher responsive while filling cards.
        for _ in range(3):
            try:
                series, item = next(self._lazy_items)
            except StopIteration:
                self._lazy_timer.stop()
                return
            series.add_card(*item)

    def _on_label_double_click(self, event, label):
        """双击图片标签时触发：选中 + 调用外部回调（直接应用风格并关闭窗口）"""
        # 先执行选中逻辑
        self.label_style_change(event, label)
        # 如果有外部回调，则直接应用
        if self._double_click_callback is not None:
            self._double_click_callback()

    def label_style_change(self, event, label):
        """单击图片标签时触发：高亮选中，取消上一个选中"""
        label_style = """
QLabel#image_label {{
    border: 10px solid rgb(85, 0, 0);
    padding: 10px;
    background-color: rgb(85, 0, 0);
    border-image: url({image_path}) 0 0 0 0 stretch stretch;
}}
"""
        image_path = label.property('image_path')
        if image_path is None:
            return
        label.setStyleSheet(label_style.format(image_path=image_path))
        if self.last_select is not None and self.last_select is not label:
            ip = self.last_select.property('image_path')
            if ip is not None:
                self.last_select.setStyleSheet(self.label_style.format(image_path=ip))
        self.last_select = label


    def resizeEvent(self, event):
        # 确保图片在窗口调整时保持适当的大小

        new_width = (self.width() - 300) // 3  # 确保3列图片
        new_height = int(new_width * 0.75)  # 维持图片的宽高比 4:3

        # 遍历所有自定义控件并调整图像的大小
        size = (max(1, new_width), max(1, new_height))
        if size != getattr(self, '_last_image_size', None):
            self._last_image_size = size
            for widget in self.image_labels:
                if widget.size().width() != size[0] or widget.size().height() != size[1]:
                    widget.setFixedSize(*size)

        super().resizeEvent(event)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
