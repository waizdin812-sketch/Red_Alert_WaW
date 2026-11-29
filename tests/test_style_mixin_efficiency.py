from launcher_lib.ui.style_mixin import StyleMixin
from launcher_lib.styles.style import apply_transparent_bg_to_common_widgets


class _Widget:
    def __init__(self):
        self.stylesheet = ''
        self.applications = 0

    def styleSheet(self):
        return self.stylesheet

    def setStyleSheet(self, stylesheet):
        self.stylesheet = stylesheet
        self.applications += 1


def test_identical_stylesheet_is_not_reapplied():
    widget = _Widget()

    StyleMixin._set_stylesheet_if_changed(widget, 'QWidget { color: red; }')
    StyleMixin._set_stylesheet_if_changed(widget, 'QWidget { color: red; }')

    assert widget.applications == 1


def test_changed_stylesheet_is_applied():
    widget = _Widget()

    StyleMixin._set_stylesheet_if_changed(widget, 'QWidget { color: red; }')
    StyleMixin._set_stylesheet_if_changed(widget, 'QWidget { color: blue; }')

    assert widget.applications == 2
    assert widget.styleSheet() == 'QWidget { color: blue; }'


def test_shared_transparent_theme_skips_only_unchanged_styles():
    names = (
        'tab_2', 'tab_4', 'tab_3', 'tab_21', 'textBrowser_11', 'tab_23',
        'textBrowser_13', 'tab_5', 'scrollArea_2', 'scrollAreaWidgetContents_2',
        'tab_6', 'tab_7', 'scrollArea_3', 'scrollAreaWidgetContents_3',
        'groupBox_2', 'frame_4',
    )
    ui = type('Ui', (), {})()
    widgets = {name: _Widget() for name in names}
    for name, widget in widgets.items():
        setattr(ui, name, widget)

    apply_transparent_bg_to_common_widgets(ui)
    apply_transparent_bg_to_common_widgets(ui)

    assert all(widget.applications == 1 for widget in widgets.values())
    assert all(widget.styleSheet() == 'background-color: rgba(0,0,0,0);'
               for widget in widgets.values())


def test_map_editor_commander_button_inherits_update_button_theme():
    from types import SimpleNamespace

    class Button(_Widget):
        def __init__(self, name, stylesheet=''):
            super().__init__()
            self.name = name
            self.stylesheet = stylesheet

        def objectName(self):
            return self.name

    main_buttons = {
        'pushButton_4': Button('pushButton_4'),
        'pushButton_3': Button('pushButton_3'),
        'pushButton': Button('pushButton'),
        'pushButton_5': Button('pushButton_5'),
        'pushButton_6': Button('pushButton_6'),
        'pushButton_12': Button(
            'pushButton_12', 'QPushButton#pushButton_12 { color: red; }'),
        'pushButton_singleplayer': Button('pushButton_singleplayer'),
    }
    commander_ids = (
        'personal', 'achievement', 'hologlobe', 'database', 'wiki',
        'intro', 'map_editor', 'global', 'bulletin',
    )
    commander_buttons = {
        button_id: Button(f'pushButton_commander_{button_id}')
        for button_id in commander_ids
    }
    owner = SimpleNamespace(
        ui=SimpleNamespace(**main_buttons),
        _commander_btn=Button('pushButton_commander'),
        _commander_sub_btns=commander_buttons,
        _commander_return_btn=Button('commander_return'),
        _set_stylesheet_if_changed=StyleMixin._set_stylesheet_if_changed,
        _apply_sidebar_button_dpi_compensation=lambda: None,
    )

    StyleMixin._sync_commander_button_styles(owner)

    assert commander_buttons['map_editor'].styleSheet() == (
        'QPushButton#pushButton_commander_map_editor { color: red; }')
