from types import SimpleNamespace


class FakeTabWidget:
    def __init__(self):
        self.index = None

    def setCurrentIndex(self, index):
        self.index = index


class FakeStack:
    def __init__(self, index):
        self.index = index
        self.target = None

    def currentIndex(self):
        return self.index

    def setCurrentIndex(self, index):
        self.target = index


def test_home_button_exits_embedded_page_before_selecting_home_tab():
    from launcher_lib.core.game_mixin import GameMixin

    tabs = FakeTabWidget()
    stack = FakeStack(4)
    launcher = SimpleNamespace(
        ui=SimpleNamespace(tabWidget=tabs),
        _main_stack=stack,
        _commander_mode=False,
    )

    GameMixin.button50(launcher)

    assert stack.target == 0
    assert tabs.index == 0


def test_home_button_keeps_commander_embedded_page_navigation_owned_by_back_button():
    from launcher_lib.core.game_mixin import GameMixin

    tabs = FakeTabWidget()
    stack = FakeStack(4)
    launcher = SimpleNamespace(
        ui=SimpleNamespace(tabWidget=tabs),
        _main_stack=stack,
        _commander_mode=True,
    )

    GameMixin.button50(launcher)

    assert stack.target is None
    assert tabs.index is None
