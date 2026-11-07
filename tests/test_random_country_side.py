from launcher_lib.ui.singleplayer_settings import country_side_for_id


def test_siam_and_osman_are_in_the_soviet_random_pool():
    assert country_side_for_id(29) == 'soviet'
    assert country_side_for_id(30) == 'soviet'
    assert country_side_for_id(31) == 'other'
