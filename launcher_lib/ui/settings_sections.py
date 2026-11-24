from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout


def build_option_group(title_text, desc_text):
    """Build a settings section with a shared heading and description style."""
    group = QFrame()
    group.setStyleSheet(
        "QFrame { background: rgba(20,5,5,0.50);"
        " border: 1px solid rgba(255,100,100,0.15); border-radius: 12px; }")
    layout = QVBoxLayout(group)
    layout.setContentsMargins(16, 12, 16, 12)
    layout.setSpacing(8)

    title_lbl = QLabel(title_text)
    title_lbl.setFont(QFont("SimSun", 14, QFont.Bold))
    title_lbl.setStyleSheet("color: #FFA500; background: transparent;")
    layout.addWidget(title_lbl)

    desc_lbl = QLabel(desc_text)
    desc_lbl.setFont(QFont("SimSun", 11))
    desc_lbl.setStyleSheet("color: #888; background: transparent;")
    desc_lbl.setWordWrap(True)
    layout.addWidget(desc_lbl)
    return group
