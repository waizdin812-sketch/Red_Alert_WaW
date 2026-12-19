#define assert(condition) do { if (!(condition)) return __LINE__; } while (0)
#define INT_MAX 2147483647
#include "../launcher_lib/core/patch/infantry_shield_core.h"

int main(void)
{
    WawInfantryShieldState state;
    WawInfantryShieldConfig config = {1, 40, 100};
    int i;
    assert(waw_shield_parse_bool("yes",0)==1);
    assert(waw_shield_parse_bool("1",0)==1);
    assert(waw_shield_parse_bool("TrUe",0)==1);
    assert(waw_shield_parse_bool(" on ; comment",0)==1);
    assert(waw_shield_parse_bool("no",1)==0);
    assert(waw_shield_parse_bool("0",1)==0);
    assert(waw_shield_parse_bool("FALSE",1)==0);
    assert(waw_shield_parse_bool("off",1)==0);
    assert(waw_shield_parse_bool("ture",0)==0);
    assert(waw_shield_parse_bool("yes garbage",0)==0);
    waw_shield_init(&state);
    assert(!waw_shield_try_activate(&state, &config, 41, 100));
    assert(waw_shield_try_activate(&state, &config, 40, 100));
    assert(waw_shield_absorb(&state, 30, 0) == 0);
    assert(state.remaining == 70);
    for (i = 0; i < 10000; ++i)
        assert(!waw_shield_try_activate(&state, &config, 40, 100));
    assert(state.remaining == 70);
    assert(waw_shield_absorb(&state, -25, 0) == -25);
    assert(waw_shield_absorb(&state, 25, 1) == 25);
    assert(state.remaining == 70);
    assert(waw_shield_absorb(&state, 90, 0) == 20);
    assert(state.remaining == 0);
    assert(!waw_shield_try_activate(&state, &config, 20, 100));
    assert(!waw_shield_try_activate(&state, &config, 100, 100));
    assert(waw_shield_absorb(&state, 10, 0) == 10);
    waw_shield_init(&state);
    assert(!waw_shield_try_activate(&state, &config, 0, 100));
    assert(!waw_shield_try_activate(&state, &config, -10, 100));
    assert(!waw_shield_try_activate(&state, &config, 1, 0));
    config.trigger_percent = 30;
    assert(!waw_shield_try_activate(&state, &config, 31, 100));
    assert(waw_shield_try_activate(&state, &config, 30, 100));
    waw_shield_init(&state);
    config.trigger_percent = 40;
    assert(waw_shield_try_activate(&state, &config, INT_MAX / 10, INT_MAX));
    assert(waw_shield_absorb(&state, INT_MAX, 0) == INT_MAX - 100);
    waw_shield_init(&state);
    config.enabled = 0;
    assert(!waw_shield_try_activate(&state, &config, 20, 100));
    return 0;
}
