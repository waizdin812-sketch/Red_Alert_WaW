# Infantry animation timing evidence

Executable SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.

Reproduce with `conda run -n waw2 python -m zizouqi.tools.sequence_probe`.
The probe checks all 42 records against the executable and exports the bytes,
instruction addresses and records to `evidence/engine/sequence-probe.json`.

At `0x51DA27`, Infantry PlayAnim reads the fourth byte of the action's
four-byte record at `0x7EAF7C`. Instructions through `0x51DA44` initialize
the StageClass timer and Rate with this value. Ready/Guard have rate zero,
Walk has rate three, FireUp/SecondaryFire/Die1 have rate one.

The simulation now expresses the firing delay and animation duration in these
engine-frame units. The renderer uses the same action table. This replaces
the previous uniform ten-image-per-second approximation. Network ruleset is
incremented to version 5 because firing timing changes match outcomes.

Limits: the configured 60 simulation frames per second remains an application
speed choice. Original game speed and wall-clock conversion have not been
validated. This static evidence does not validate sequence transitions,
fixed facing, movement scaling, action cancellation, burst timing, or the
complete firing state machine. Tank rendering still lacks independent turret
rotation. Full engine reconstruction remains unfinished.
