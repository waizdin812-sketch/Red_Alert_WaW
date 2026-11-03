# Invalidation target clearing — 2026-10-31

The objective remains general multiplayer RE causal diagnosis, not only airport destruction. This increment connects reference invalidation to observable target changes.

## Static chain

Actual Unit vtable +0x28 resolves to 0x7446E0, which calls 0x4D9960; Building resolves to 0x44E8F0, which calls 0x7077C0. Shared method 0x7077C0 compares receiver+0x2B4 with expired pointer EBP, applies additional flags/owner/timer conditions, then calls receiver virtual +0x3C8 with null at 0x707A33. Its return site is 0x707A39. The surrounding path can consume RNG and change subsequent mission state. Calls are not recursively fully resolved; presence of RNG in this static path does not prove its execution or an RE cause.

Also found a concrete receiver+0x11C writer at 0x7078D5. It clears the transporter-layout candidate when matching the expired pointer and satisfying alive/health/global conditions. This writer is statically audited but not yet dynamically instrumented or proven to explain airport behavior. Evidence: re-invalidation-slots-20261031.json, re-invalidation-methods-20261031.json, re-invalidation-shared-20261031.json.

## Probe and validation

Added nonoverlapping byte-checked call/return hooks, with receiver identity, expired pointer, old target, null argument, actual virtual method and returned target. These observe a function transition, not its exact intermediate store. General loader retains and checks records through re_invalidation_evidence.py.

First run e15ed46f3f9a (re-network-invalidation-target-20261031.json) FAILED whole-experiment validation: client1 dropped 60393 rows during high-volume startup. CRCs agreed but that does not repair missing history. Preserve this failure; six locally paired invalidation calls do not make the full trace valid.

Isolated network-fixture queue bound increased from 65536 to 262144 rows, matching the roughly 218k startup-row burst. Production default remains 65536. This is an experiment capacity adjustment, not a production throughput solution or guarantee for arbitrary scenarios.

Rerun c1caf28cc806 (re-network-invalidation-target-buffered-20261031.json): 796 shared frames 0–795 all CRC-equal; whole experiment passes, no native exceptions, owned processes stopped, inputs restored. re-invalidation-validation-20261031.json: both clients have six valid target setter call pairs at frame736, receiver IDs1098429–1098434, expired airport ID1098436, old target airport, argument null, final target null. Both clients subsequently complete airport deleting wrapper at frame737, linked to its frame0 ID assignment.

Thus reference clearing precedes deleting-wrapper completion in this experiment. This is not a demonstrated RE; full notification ancestry, exact store linkage, all invalidation branches, receiver lifetime and allocator coverage remain incomplete. No docking association was established.

160 targeted tests passed. Next: capture invalidation parent context and predicate inputs, relate any RNG calls to that context, and observe the +0x11C writer. Integrate the validated chain into first-divergence reporting without treating temporal adjacency as proof of causation.

## Explicit parent notification evidence

Added byte-checked 0x7258D0 notification entry/return observation, restricted to previously observed network target pointer plus matching candidate ID. Per-thread stacks attach explicit invalidation_seq to records within the call. Target setter and RNG links use this stack rather than frame proximity. This filter is incomplete by design: no full object generation or all-notification coverage is claimed.

Native capture b022900da62c, re-network-invalidation-parent-20261031.json: 951 common CRC-equal frames, complete experiment validation, no native exceptions, inputs restored and owned processes stopped. re-invalidation-parent-validation-20261031.json records five notification calls for airport1098436 on each endpoint: four at frame736, one at737. First call from RVA1F5316 contains all six target-clear transitions. Remaining calls contain none. Other callers are RVA1F661B and RVA3BD6C. No captured RNG calls occur inside these notification contexts. This does not exclude other RNG sites or upstream calls.

General loader validates notification nesting; first-CRC-cutoff JSON and Chinese HTML expose invalidation_contexts. 163 targeted tests passed. A post-run micro-optimization skips thread lookup when the notification map is empty; syntax/tests cover it, but the archived native probe predates that optimization. No historical RE or docking scenario was reproduced.

Next: resolve notification caller functions and their branch inputs, attach damage context to the first effective notification, and capture the confirmed +0x11C writer when a legitimate transport scenario reaches it. Broad capture/host collection and production overhead work remain incomplete.

## Archived damage ancestry verification

Reused b022900da62c without launching another game. New damage_origins reconstructs same-thread retained damage/area entry-return stacks and uses existing context helpers. It never selects a nearby frame as parent, never imports returns after the CRC cutoff, and marks ancestry unreliable when loader/capture errors exist. General JSON and HTML expose invalidation_damage_origins.

re-invalidation-damage-origins-20261031.json: both endpoints' first four notifications at736 are inside one Building.ReceiveDamage invocation, whose entry snapshot is health20, input damage90, return value4. Fifth notification at737 has no active recorded damage call. The first of the four encloses six target clears (prior explicit notification validation). Input damage is not net damage; return enum meaning and complete upstream propagation are not asserted. No RE cause is established by these matching normal observations.

Tests distinguish same-frame after-return calls, other-thread calls, incomplete CRC-cutoff returns, and capture loss. Next resolve caller0x5F5316 to its actual containing function and predicates, and design changed-behavior controls beyond this normal baseline. Production recorder, legal docked-aircraft scenario, all-object lifetime coverage and real RE root cause remain incomplete.
