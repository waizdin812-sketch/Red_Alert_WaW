import inspect

from PyQt5 import QtWidgets

from WAWlauncher import Window
from launcher_lib.ui.battle_timeline import BattleTimelinePage
from launcher_lib.ui.game_help_page import GameHelpPage
from launcher_lib.ui.multiplayer_landing_page import MultiplayerLandingPageController
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from launcher_lib.ui.playerinfo_system import PlayinfoSystem, _AchievementBackgroundPage
from launcher_lib.ui.settings_page import SettingsPageController
from launcher_lib.ui.singleplayer_window import SinglePlayerWindow
from launcher_lib.ui.sponsor_page import SponsorPageController
from launcher_lib.ui.today_page import TodayPageController
from launcher_lib.ui.update_game import EmbeddedUpdateGameUI
from launcher_lib.ui.waw_database import WAWDatabaseWindow
from launcher_lib.ui.waw_global_data_window import WawGlobalDataWindow


PAGE_TYPES = (
    GameHelpPage,
    MultiPlayerWindow,
    SinglePlayerWindow,
    PlayinfoSystem,
    _AchievementBackgroundPage,
    BattleTimelinePage,
    WAWDatabaseWindow,
    WawGlobalDataWindow,
)

CONTROLLER_TYPES = (
    MultiplayerLandingPageController,
    SettingsPageController,
    SponsorPageController,
    TodayPageController,
    EmbeddedUpdateGameUI,
)


def test_every_task_a_page_has_the_responsive_contract():
    for page_type in PAGE_TYPES + CONTROLLER_TYPES:
        assert callable(getattr(page_type, 'apply_visual_metrics', None)), page_type.__name__
        assert callable(getattr(page_type, 'relayout_for_size', None)), page_type.__name__


def test_embedded_window_content_types_are_plain_widgets():
    for page_type in (MultiPlayerWindow, SinglePlayerWindow, PlayinfoSystem,
                      WAWDatabaseWindow, WawGlobalDataWindow):
        assert issubclass(page_type, QtWidgets.QWidget)
        assert not issubclass(page_type, (QtWidgets.QDialog, QtWidgets.QMainWindow))


def test_legacy_recursive_page_scaler_cannot_return():
    legacy_names = (
        '_screen_height_page_roots',
        '_screen_height_page_widget_state',
        '_apply_screen_height_page_widget',
        '_apply_screen_height_page_tab_widget',
        '_apply_additional_page_visual_scaling',
    )
    assert not any(inspect.getattr_static(Window, name, None)
                   for name in legacy_names)
