/* Deterministic shield arithmetic, independent of the engine ABI.
 * The engine adapter must pass damage AFTER armor/warhead calculation.
 * This file is not an installed game hook.
 */
#ifndef WAW_INFANTRY_SHIELD_CORE_H
#define WAW_INFANTRY_SHIELD_CORE_H

typedef struct WawInfantryShieldState {
    int activated; /* One activation per unit lifetime; healing does not reset it. */
    int remaining;
} WawInfantryShieldState;

typedef struct WawInfantryShieldConfig {
    int enabled;
    int trigger_percent; /* Inclusive health threshold, 1..100. */
    int capacity; /* Actual damage points absorbed, >0. */
} WawInfantryShieldConfig;

static void waw_shield_init(WawInfantryShieldState *state)
{
    state->activated = 0;
    state->remaining = 0;
}

static int waw_shield_valid(const WawInfantryShieldConfig *config)
{
    return config->enabled && config->trigger_percent >= 1
        && config->trigger_percent <= 100 && config->capacity > 0;
}

/* Call after health is committed, and on unit updates. No frame timer:
 * an intact shield lasts until consumed. A lethal hit cannot resurrect a unit.
 */
static int waw_shield_try_activate(WawInfantryShieldState *state,
    const WawInfantryShieldConfig *config, int health, int maximum_health)
{
    int threshold;
    if (!waw_shield_valid(config) || state->activated || health <= 0
        || maximum_health <= 0)
        return 0;
    /* floor(maximum_health * percent / 100), without signed overflow. */
    threshold = (maximum_health / 100) * config->trigger_percent
        + ((maximum_health % 100) * config->trigger_percent) / 100;
    if (health > threshold)
        return 0;
    state->remaining = config->capacity;
    state->activated = 1;
    return 1;
}

/* Return damage left for the native health/death logic. Healing and explicit
 * defense-bypassing damage pass through and do not consume shield durability.
 */
static int waw_shield_absorb(WawInfantryShieldState *state,
    int resolved_damage, int ignore_defenses)
{
    int absorbed;
    if (ignore_defenses || resolved_damage <= 0 || !state->activated
        || state->remaining <= 0)
        return resolved_damage;
    absorbed = resolved_damage < state->remaining
        ? resolved_damage : state->remaining;
    state->remaining -= absorbed;
    return resolved_damage - absorbed;
}

#endif
