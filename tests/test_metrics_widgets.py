import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtGui, QtWidgets

from launcher_lib.ui.metrics_widgets import append_metric_stylesheet, apply_control_metrics
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


@pytest.fixture(scope='module')
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_fixed_control_can_grow_then_shrink_without_stale_maximum(app):
    button = QtWidgets.QPushButton('Start')
    button.setFixedSize(150, 45)
    for factor in (0.5, 1.5, 0.5):
        metrics = ThemeMetrics(VisualScale(1600 / 1.5 * factor))
        apply_control_metrics(button, metrics, base_height=45, min_width=150)
        assert button.maximumWidth() == 16777215
        assert button.minimumHeight() == round(45 * factor)
        assert button.maximumHeight() == round(45 * factor)


def test_explicit_style_factory_controls_rendered_font(app):
    button = QtWidgets.QPushButton('Start')
    button.setStyleSheet('QPushButton { font-size: 20pt; }')
    metrics = ThemeMetrics(VisualScale(1600 / 1.5 * 0.5))
    apply_control_metrics(
        button, metrics, base_font=10,
        style_factory=lambda m: 'QPushButton { font-size: %spt; }' % m.scaled_font(10))
    button.ensurePolished()
    assert button.font().pointSizeF() == pytest.approx(5)


def test_control_height_accounts_for_font_and_padding_after_refresh(app):
    button = QtWidgets.QPushButton('Start game')
    for base_font in (10, 28, 10):
        metrics = ThemeMetrics(VisualScale(800))
        apply_control_metrics(
            button, metrics, base_height=20, base_font=base_font,
            style_factory=lambda m: (
                'QPushButton { font-size: %spt; padding: 8px 16px; }'
                % m.scaled_font(base_font)))
        button.ensurePolished()
        assert button.height() >= button.minimumSizeHint().height()
        assert button.height() >= metrics.scaled_size(20)


@pytest.mark.parametrize('qualified', [False, True])
def test_metric_style_preserves_theme_replacement_and_rendered_font(app, qualified):
    label = QtWidgets.QLabel('Sample')
    label.setObjectName('sample')
    for color in ('#ff0000', '#5e5e5e'):
        base = 'font: bold 12pt "Arial"; color: %s;' % color
        label.setStyleSheet('QLabel { %s }' % base if qualified else base)
        for size in (6, 18, 12, 12):
            append_metric_stylesheet(label, 'test-metrics',
                                     '#sample { font-size: %spt; }' % size)
            label.ensurePolished()
            assert label.font().pointSizeF() == pytest.approx(size)
            assert label.font().bold()
            assert label.font().family() == 'Arial'
            assert label.palette().color(QtGui.QPalette.WindowText).name() == color
            assert label.styleSheet().count('/* test-metrics */') == 1


def test_metric_style_skips_unchanged_qss(app):
    class CountingLabel(QtWidgets.QLabel):
        def __init__(self):
            super().__init__('Sample')
            self.style_updates = 0

        def setStyleSheet(self, style):
            self.style_updates += 1
            super().setStyleSheet(style)

    label = CountingLabel()
    append_metric_stylesheet(label, 'test-metrics', 'QLabel { font-size: 12px; }')
    append_metric_stylesheet(label, 'test-metrics', 'QLabel { font-size: 12px; }')
    assert label.style_updates == 1

    append_metric_stylesheet(label, 'test-metrics', 'QLabel { font-size: 13px; }')
    assert label.style_updates == 2


def test_all_twenty_page_labels_keep_original_styles_when_scaled(app):
    from launcher_lib.ui.demo128 import Ui_MainWindow
    from launcher_lib.ui.sponsor_page import SponsorPageController
    from launcher_lib.ui.today_page import TodayPageController
    from launcher_lib.ui.update_game import create_embeddable_widget

    window = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)
    container, update = create_embeddable_widget()
    today = TodayPageController(ui)
    sponsor = SponsorPageController(ui)
    groups = [
        (update, [(label, size) for size, labels in update._metric_labels.items()
                  for label in labels]),
        (today, [(getattr(ui, name), size)
                 for size, names in today.LABEL_SPECS.items() for name in names]),
        (sponsor, [(ui.label_17, 24)]),
    ]
    originals = {}
    for _, labels in groups:
        for label, _ in labels:
            label.ensurePolished()
            originals[label] = (QtGui.QFont(label.font()),
                                label.palette().color(QtGui.QPalette.WindowText),
                                label.text())
    assert len(originals) == 20
    warnings = []
    previous = QtCore.qInstallMessageHandler(lambda kind, context, message: warnings.append(message))
    try:
        for factor in (1, 0.5, 1.5, 1, 1):
            metrics = ThemeMetrics(VisualScale(1600 / 1.5 * factor))
            for controller, labels in groups:
                controller.apply_visual_metrics(metrics)
                for label, size in labels:
                    label.ensurePolished()
                    font, color, text = originals[label]
                    assert label.font().pointSizeF() == pytest.approx(size * factor)
                    assert label.font().family() == font.family()
                    assert label.font().weight() == font.weight()
                    assert label.palette().color(QtGui.QPalette.WindowText) == color
                    assert label.text() == text
        assert not [message for message in warnings if 'Could not parse stylesheet' in message]
    finally:
        QtCore.qInstallMessageHandler(previous)
        window.close()
        container.close()


@pytest.mark.parametrize('factor', [0.5, 1.0, 1.5])
def test_today_flags_use_configured_base_dimensions(app, factor):
    from launcher_lib.core.config import BASE_TODAY_FLAG_H, BASE_TODAY_FLAG_W
    from launcher_lib.ui.demo128 import Ui_MainWindow
    from launcher_lib.ui.today_page import TodayPageController

    window = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)
    metrics = ThemeMetrics(VisualScale(1600 / 1.5 * factor))
    TodayPageController(ui).apply_visual_metrics(metrics)

    for flag in (ui.graphicsView, ui.graphicsView_2):
        assert flag.minimumHeight() == metrics.scaled_size(BASE_TODAY_FLAG_H)
        assert flag.maximumHeight() == metrics.scaled_size(BASE_TODAY_FLAG_H)
        assert flag.maximumWidth() == metrics.scaled_size(BASE_TODAY_FLAG_W)
    window.close()


def test_today_country_names_do_not_overlap_flags_at_default_1080p_window(app):
    """The half-screen launcher geometry on 1920x1080 is about 964x610."""
    from launcher_lib.ui.demo128 import Ui_MainWindow
    from launcher_lib.ui.today_page import TodayPageController

    window = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)
    controller = TodayPageController(ui)
    metrics = ThemeMetrics(VisualScale(1080))
    controller.apply_visual_metrics(metrics)
    controller.relayout_for_size(QtCore.QSize(722, 572))

    ui.tabWidget.setCurrentWidget(ui.tab_4)
    window.resize(964, 610)
    window.show()
    app.processEvents()

    for flag, country_name in (
            (ui.graphicsView, ui.label_19),
            (ui.graphicsView_2, ui.label_21)):
        assert country_name.geometry().top() > flag.geometry().bottom()
        assert country_name.height() >= country_name.sizeHint().height()
    window.close()
