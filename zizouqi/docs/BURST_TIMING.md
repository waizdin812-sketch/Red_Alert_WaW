# Burst firing reconstruction

Reproduce branch checks with:
`conda run -n waw2 python -m zizouqi.tools.burst_probe`.
Executable identity is guarded by the same SHA-256 as the damage probe.
Evidence: `evidence/engine/burst-probe.json`.

## Observed instructions

- `0x747B03..0x747B47` reads four `BurstDelay%d` INI keys, starting at
  index zero, into UnitType offsets `0xE48..0xE54`. BurstDelay4 is not part
  of this vanilla read loop, even if a unit defines it in INI.
- `0x6FF274` increments CurrentBurstIndex before calling RearmDelay.
  `0x6FF2BE..0x6FF2CB` then takes the index modulo weapon Burst.
- `0x6FD04E..0x6FD09E` selects the next delay: full ROF when index >= Burst;
  otherwise UnitType's configured delay for indices 1..4, or random 3..5
  when absent/-1, beyond those indices, or for a non-vehicle.
- `0x6FD1F1..0x6FD1FF` returns full ROF in EAX and the selected delay in EDX.
  FireAt saves these separately at unit offsets `0x2F4` and `0x2F8`.
- The current executable patches the ordinary rearm check at `0x6FC972`.
  `0xC2D501` checks a Type flag; when unset, `0xC2D11E` allows an unfinished
  burst to use the second timer. Once CurrentBurstIndex is zero, it waits
  for the full ROF timer.
- `0xC2D4E1..0xC2D4FF` reads the `UseROFAsBurstDelays` boolean into Type
  offset `0x58E`, the same byte tested at `0xC2D50B`. The game now honors
  this switch by waiting for full ROF between every shot of that unit's burst.

84 synthetic branch executions verify normal delay selection, including
configured zero, missing delays, index >4 and the final-shot sentinel.
The engine RNG call is intercepted with explicit 3/4/5 results. This verifies
the accepted range and branch behavior, not the engine's random sequence.

## Game implementation and limits

The game now emits individual shots and impacts, increments burst indices,
uses vehicle BurstDelay0..3 and waits for full ROF after the final shot.
Zero delay still fires at most once per simulation frame. UI/network ticks
are subdivided at 60 simulation frames per second so short delays are not
lost. All events from those substeps remain in the outgoing snapshot.
MinimumRange now prevents starting or completing an attack within that range.
Ruleset version 6 rejects catalogs from earlier combat behavior.

Remaining work includes special continuous
weapons, exact infantry burst/sequence interaction, RNG equivalence, house and
veterancy multipliers, weapon switching and target transitions, rearm under
movement/cloak, and original-game timing comparisons. The current implementation
resets burst index when switching weapon IDs; this transition is not yet verified
against the executable. It does not automatically retreat from minimum range.
These checks do not establish full weapon-system equivalence.
