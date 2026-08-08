import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QComboBox, QGridLayout, QPushButton, QFrame, QSizePolicy, QScrollArea, QSpacerItem)
from PyQt5.QtGui import QPixmap, QPalette, QColor, QFont, QIcon
from PyQt5.QtCore import Qt

class SquareLabel(QLabel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setWordWrap(True)  # Enable word wrapping
        self.setAlignment(Qt.AlignCenter)  # Center the text within the label
        self.setStyleSheet("padding: 5px;")  # Add padding for better readability

    def resizeEvent(self, event):
        # Maintain square aspect ratio
        size = event.size().width()
        self.setFixedHeight(size)
        super().resizeEvent(event)

class PlayerStatsSystem(QScrollArea):
    def __init__(self, font_scale=1.5):  # Added font_scale parameter
        super().__init__()

        self.font_scale = font_scale  # Store font scale

        self.setWindowTitle("玩家战绩系统")
        icon = QIcon()
        icon.addPixmap(QPixmap("./logo_trans.png"), QIcon.Normal, QIcon.Off)
        self.setWindowIcon(icon)
        # Get screen resolution
        screen = QApplication.primaryScreen()
        screen_rect = screen.availableGeometry()
        screen_width = screen_rect.width()
        screen_height = screen_rect.height()

        # Set the window size to half of the screen size
        window_width = screen_width // 2
        window_height = screen_height // 2
        self.setGeometry(100, 100, window_width, window_height)

        # Center the window on the screen
        self.move((screen_width - window_width) // 2, (screen_height - window_height) // 2)

        # Set background color
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(14, 14, 24))  # Red background
        self.setPalette(palette)

        # Set minimum and maximum width to prevent excessive resizing
        self.setMinimumWidth(400)  # Set a minimum width
        self.setMaximumWidth(screen_width)  # Set a maximum width

        self.grid_label_style = """
SquareLabel#red_label {
    font: 13pt "微软雅黑";
    color: #2f3640;
    background-color: #f5f6fa;
    border-color: #2f3640;
    border-style: solid;
    border-radius: 5px;
    border-width: 2px;
    padding: 5px;
}

SquareLabel#red_label::hover {
    color: #202020;
    background-color: #dddddd;
}

SquareLabel#red_label::pressed, SquareLabel#red_label::checked {
    color: #FFFFFF;
    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);
}

SquareLabel#red_label::disabled {
    color: #FFFFFF;
    background-color: #dddddd;
    border-color: #dddddd;
}
"""

        self.grid_label_style2 = """
SquareLabel#red_label {
    font: 13pt "微软雅黑";
    color: #ffffff;
    background-color: rgb(135,0,0);
    border-color: #2f3640;
    border-style: solid;
    border-radius: 5px;
    border-width: 2px;
    padding: 5px;
}"""

        combox_style = """
QComboBox#comboBox{
	border: 2px solid #f3f3f3;
	padding: 1px 2px 1px 2px;
	background-color: rgb(237, 242, 255);
	text-align:bottom;
	font: 14pt "微软雅黑";
	color: grey;
	border-radius: 12px;
	min-width: 5em;
	border-style:solid;
	border-width:2px;
	border-color:rgb(0, 0, 0);
	padding-left: 10px;
}

QComboBox#comboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;/*放于右方顶部*/
    width: 50px;/*设置按钮范围宽度*/
 	border-radius: 15px;
    border-left-width: 1px;
    border-left-color: darkgray;
    border-left-style: solid;

    border-top-right-radius: 3px;/*设置边框圆角*/
    border-bottom-right-radius: 3px;
	padding-right: -10px;
}

QComboBox#comboBox::down-arrow {
	border: none;
	background: transparent;
	image: url(\"./image/down.png\");
	width: 30px;
	height: 25px;
}

QComboBox#comboBox QAbstractItemView {
    border: 2px solid #f3f3f3;
	background-color: rgba(237, 242, 255, 1);
    border-radius: 13px;
    padding: 1px 2px 1px 2px; 
    min-width: 9em; 
}

/* 下拉后，整个下拉窗体每项的样式 */
QComboBox#comboBox QAbstractItemView::item {
	border-radius: 15px;/*圆角*/
    height: 30px;   /* 项的高度（设置pComboBox->setView(new QListView());后，该项才起作用） */
	background-color: rgb(237, 242, 255);

}

/*以下部分不知为何不生效，有待调试*/
/* 下拉后，整个下拉窗体越过每项的样式 */
QComboBox#comboBox QAbstractItemView::item:hover {
    color: #FFFFF0;
       /* 整个下拉窗体越过每项的背景色 */
	background-color: rgb(98, 0, 255);
}

/* 下拉后，整个下拉窗体被选择的每项的样式 */
QComboBox#comboBox QAbstractItemView::item:selected {
    color: #FFFFF0;
	background-color: rgb(0, 85, 200);
}

QComboBox#comboBox[enabled="false"] {
    background-color: lightgray;
    color: darkgray;
    border: 1px solid gray;
}
"""
        # Main layout
        main_layout = QVBoxLayout()
        main_widget = QWidget()

        # Display section
        display_frame = QFrame()
        display_layout = QHBoxLayout()
        display_frame.setStyleSheet("border: none;")

        # Set margins for the selection layout (left, top, right, bottom)
        display_layout.setContentsMargins(20, 20, 20, 0)  # Adds 20px margin on the left and right sides

        # Replace logo with an image (cc.png)
        logo_pixmap = QPixmap("image/show.png")  # Ensure cc.png is in the same directory
        logo_label = QLabel()
        logo_label.setPixmap(logo_pixmap)
        logo_label.setScaledContents(True)
        logo_label.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)  # Fixed width to match QLabel

        # Set the fixed width of the logo label to the desired size
        logo_label.setFixedWidth(300)  # Adjust this value as necessary
        logo_label.setMinimumHeight(300)
        self.logo_label = logo_label

        stats_layout = QVBoxLayout()

        # Create labels with scaled font size
        self.number_label = QLabel("场次: 0")
        self.win_rate_label = QLabel("胜率: 40%")
        self.loss_ratio_label = QLabel("战损比: 3")
        # self.proficiency_label = QLabel("熟练度: 75%")
        self.score_label = QLabel("分数: 1200")
        self.play_time_label = QLabel("游戏时长: 0")

        # Increase font size by the scale factor
        for label in [self.number_label, self.win_rate_label, self.loss_ratio_label, #  self.proficiency_label,
                      self.score_label, self.play_time_label]:
            font = label.font()
            font.setPointSize(font.pointSize() * self.font_scale)  # Scale the font size
            label.setFont(font)
            label.setStyleSheet("color: #fff;")
            stats_layout.addWidget(label)

        display_layout.addWidget(logo_label, 0, Qt.AlignLeft | Qt.AlignTop)  # Logo occupies a fixed width
        display_layout.addLayout(stats_layout, 1)  # Stats layout occupies the rest of the width

        display_frame.setLayout(display_layout)

        # Selection section
        selection_frame = QFrame()
        selection_layout = QHBoxLayout()  # Keep horizontal layout
        selection_frame.setStyleSheet("background-color: rgba(14, 14, 24, 0.8);")

        # Set margins for the selection layout (left, top, right, bottom)
        selection_layout.setContentsMargins(20, 20, 20, 0)  # Adds 20px margin on the left and right sides


        # Grid layout for country buttons (6x6)
        grid_layout = QGridLayout()
        # Title for country selection at the top of the grid
        country_title = QLabel("阵营与国家选择")
        country_title.setStyleSheet(f"color: white; font-size: {int(20 * self.font_scale)}px; font-family: \'微软雅黑\'")  # Scaled font size
        grid_layout.addWidget(country_title, 0, 0, 1, 6)  # Span the title across the entire width

        # Create square buttons with rounded corners
        for i in range(6):
            for j in range(6):
                button = SquareLabel(f"con{i * 6 + j + 1}")
                button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)  # 自适应大小
                button.setStyleSheet(self.grid_label_style)
                button.setObjectName("red_label") 
                setattr(self, f"con{i * 6 + j + 1}", button)
                grid_layout.addWidget(button, i + 1, j)  # Start adding buttons below the title

        selection_layout.addLayout(grid_layout, 2)  # Maintain 3:1 ratio for grid

        # Add spacing between the grid and dropdowns
        selection_layout.addSpacing(20)  # Adds 20 pixels of space between grid and dropdowns

        # Layout for dropdowns
        dropdown_layout = QVBoxLayout()
        dropdown_layout.setSpacing(20)

        # Title and dropdown for map selection
        map_title1 = QLabel("地图选择")
        map_title1.setStyleSheet(f"color: white; font-size: {int(16 * self.font_scale)}px; font-family: \'微软雅黑\'")  # Scaled font size
        # map_title1.setFixedHeight(20)  # Set the exact height to 20px
        self.map_dropdown1 = QComboBox()
        self.map_dropdown1.addItems(["全部"])
        # self.map_dropdown1.setStyleSheet(f"font-size: {int(14 * self.font_scale)}px; color: black;")  # Dropdown font size
        self.map_dropdown1.setStyleSheet(combox_style)
        self.map_dropdown1.setObjectName("comboBox")            
        dropdown_layout.addWidget(map_title1)
        dropdown_layout.addWidget(self.map_dropdown1)

        # Title and dropdown for map selection
        map_title2 = QLabel("模式选择")
        map_title2.setStyleSheet(f"color: white; font-size: {int(16 * self.font_scale)}px; font-family: \'微软雅黑\'")  # Scaled font size
        # map_title2.setFixedHeight(20)  # Set the exact height to 20px
        self.map_dropdown2 = QComboBox()
        self.map_dropdown2.addItems(["作战困难模式"])
        # self.map_dropdown2.setStyleSheet(f"font-size: {int(14 * self.font_scale)}px; color: black;")
        self.map_dropdown2.setStyleSheet(combox_style)
        self.map_dropdown2.setObjectName("comboBox")  
        self.map_dropdown2.setEnabled(False)
        dropdown_layout.addWidget(map_title2)
        dropdown_layout.addWidget(self.map_dropdown2)

        # Title and dropdown for map selection
        map_title3 = QLabel("难度选择")
        map_title3.setStyleSheet(f"color: white; font-size: {int(16 * self.font_scale)}px; font-family: \'微软雅黑\'")  # Scaled font size
        # map_title3.setFixedHeight(20)  # Set the exact height to 20px
        self.map_dropdown3 = QComboBox()
        self.map_dropdown3.addItems(["困难上将"])
        # self.map_dropdown3.setStyleSheet(f"font-size: {int(14 * self.font_scale)}px; color: black;")
        self.map_dropdown3.setStyleSheet(combox_style)
        self.map_dropdown3.setObjectName("comboBox")  
        self.map_dropdown3.setEnabled(False)
        dropdown_layout.addWidget(map_title3)
        dropdown_layout.addWidget(self.map_dropdown3)

        # Title and dropdown for map selection
        # map_title3 = QLabel("地图选择 3")
        # map_title3.setStyleSheet(f"color: white; font-size: {int(14 * self.font_scale)}px;")  # Scaled font size
        # map_title3.setFixedHeight(20)  # Set the exact height to 20px
        # self.map_dropdown4 = QComboBox()
        # self.map_dropdown4.addItems(["全部", "地图1", "地图2", "地图3"])
        # # self.map_dropdown3.setStyleSheet(f"font-size: {int(14 * self.font_scale)}px; color: black;")
        # self.map_dropdown4.setStyleSheet(combox_style)
        # self.map_dropdown4.setObjectName("comboBox")  
        # dropdown_layout.addWidget(map_title3)
        # dropdown_layout.addWidget(self.map_dropdown4)

        # # Title and dropdown for map selection
        # map_title3 = QLabel("地图选择 3")
        # map_title3.setStyleSheet(f"color: white; font-size: {int(14 * self.font_scale)}px;")  # Scaled font size
        # map_title3.setFixedHeight(20)  # Set the exact height to 20px
        # self.map_dropdown5 = QComboBox()
        # self.map_dropdown5.addItems(["全部", "地图1", "地图2", "地图3"])
        # # self.map_dropdon3.setStyleSheet(f"font-size: {int(14 * self.font_scale)}px; color: black;")
        # self.map_dropdown5.setStyleSheet(combox_style)
        # self.map_dropdown5.setObjectName("comboBox")  
        # dropdown_layout.addWidget(map_title3)
        # dropdown_layout.addWidget(self.map_dropdown5)

        # # Title and dropdown for map selection
        # map_title3 = QLabel("地图选择 3")
        # map_title3.setStyleSheet(f"color: white; font-size: {int(14 * self.font_scale)}px;")  # Scaled font size
        # map_title3.setFixedHeight(20)  # Set the exact height to 20px
        # self.map_dropdown6 = QComboBox()
        # self.map_dropdown6.addItems(["全部", "地图1", "地图2", "地图3"])
        # # self.map_dropdo3.setStyleSheet(f"font-size: {int(14 * self.font_scale)}px; color: black;")
        # self.map_dropdown6.setStyleSheet(combox_style)
        # self.map_dropdown6.setObjectName("comboBox")  
        # dropdown_layout.addWidget(map_title3)
        # dropdown_layout.addWidget(self.map_dropdown6)

        # # Title and dropdown for map selection
        # map_title3 = QLabel("地图选择 3")
        # map_title3.setStyleSheet(f"color: white; font-size: {int(14 * self.font_scale)}px;")  # Scaled font size
        # map_title3.setFixedHeight(20)  # Set the exact height to 20px
        # self.map_dropdown7 = QComboBox()
        # self.map_dropdown7.addItems(["全部", "地图1", "地图2", "地图3"])
        # # self.map_dropdon3.setStyleSheet(f"font-size: {int(14 * self.font_scale)}px; color: black;")
        # self.map_dropdown7.setStyleSheet(combox_style)
        # self.map_dropdown7.setObjectName("comboBox")  
        # dropdown_layout.addWidget(map_title3)
        # dropdown_layout.addWidget(self.map_dropdown7)

        spacer = QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)

        dropdown_layout.addItem(spacer)

        # Add dropdown layout to selection layout
        selection_layout.addLayout(dropdown_layout, 2)  # Maintain 3:1 ratio

        selection_frame.setLayout(selection_layout)

        # Set stretch factors to maintain proportions
        selection_layout.setStretch(0, 3)  # Grid layout
        selection_layout.setStretch(1, 1)  # Dropdown layout

        # Add display and selection frames to the main layout
        main_layout.addWidget(display_frame)
        main_layout.addWidget(selection_frame)

        # Set layout for the main widget and add it to the scroll area
        main_widget.setLayout(main_layout)
        self.setWidget(main_widget)  # Set the central widget for the scroll area
        self.setWidgetResizable(True)  # Make it resizable

        # Prevent horizontal scrolling
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        # self.setFocusPolicy(Qt.NoFocus)
        # self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)

    def resizeEvent(self, event):
        # Maintain square aspect ratio
        parent_size = self.size()
        new_width = parent_size.width() * 0.5  # Label takes half of the window width
        new_height = parent_size.height() * 0.5  # Label takes half of the window height
        self.logo_label.setFixedSize(new_width, new_height)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PlayerStatsSystem(font_scale=1.5)  # You can adjust font_scale here
    window.show()
    sys.exit(app.exec_())
