def test_tip_and_music_timing_values_are_configured():
    from launcher_lib.core.config import KBN_TIPS_INTERVAL_MS, MUSIC_FADE_INTERVAL_MS

    assert KBN_TIPS_INTERVAL_MS == 180000
    assert MUSIC_FADE_INTERVAL_MS == 50
