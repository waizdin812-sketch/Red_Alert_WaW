from zizouqi.sequence import ACTION_DELAYS, action_frame


def test_engine_action_delays_and_stationary_ready():
    assert len(ACTION_DELAYS) == 42
    assert action_frame('ready', 100, 60) == 0
    assert action_frame('walk', 2/60, 60) == 0
    assert action_frame('walk', 3/60, 60) == 1
    assert action_frame('secondaryfire', 2/60, 60) == 2
    assert action_frame('die1', 2/60, 60) == 2
