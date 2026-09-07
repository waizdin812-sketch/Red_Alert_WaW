"""Lobby action appearance generated from immutable design metrics."""


def lobby_button_style(metrics):
    gap = metrics.scaled_spacing
    return f'''
QPushButton {{
    font: {metrics.scaled_font(10):.6f}pt "Microsoft YaHei";
    color: #2f3640;
    background-color: #f5f6fa;
    border: {max(1, gap(2))}px solid #2f3640;
    border-radius: {gap(15)}px;
    padding: {gap(5)}px;
}}
QPushButton:hover {{ color: #ffffff; background-color: #cc0000; }}
QPushButton:pressed, QPushButton:checked {{
    color: #ffffff;
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 0, y2: 1, stop: 0 #273c75, stop: 1 #487eb0);
}}
QPushButton:disabled {{
    color: #ffffff; background-color: #dcdde1; border-color: #dcdde1;
}}
'''
