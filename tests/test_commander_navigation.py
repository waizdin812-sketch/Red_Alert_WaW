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


def test_home_button_exits_commander_and_restores_home_navigation():
    from launcher_lib.core.game_mixin import GameMixin

    tabs = FakeTabWidget()
    stack = FakeStack(4)
    exited = []

    def exit_commander():
        exited.append(True)
        stack.setCurrentIndex(0)
        tabs.setCurrentIndex(0)

    launcher = SimpleNamespace(
        ui=SimpleNamespace(tabWidget=tabs),
        _main_stack=stack,
        _commander_mode=True,
        _exit_commander_center=exit_commander,
    )

    GameMixin.button50(launcher)

    assert exited == [True]
    assert stack.target == 0
    assert tabs.index == 0
