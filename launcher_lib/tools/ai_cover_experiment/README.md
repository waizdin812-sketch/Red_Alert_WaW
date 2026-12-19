# Ukraine cover experiment

Run all Python tools in conda environment `waw2`. This experiment is installed
first in the isolated game copy recorded in `.temp/animation_damage_record/runtime.json`.
Install with `python tools/ai_cover_experiment/install.py TARGET_DIRECTORY`.
Restore with `python tools/ai_cover_experiment/restore.py TARGET_DIRECTORY`.

The experimental AI trigger requires Ukraine to own NATECH. It requests one
50-APOC team through normal production, with priority 50 and trigger weight 500.
All difficulty levels are enabled. `Full=yes` waits for the complete team;
members cannot be recruited by other teams. There is no money or unit grant.
Existing attack triggers are retained, so production competition remains possible.

The native patch runs only in skirmish, for computer-owned Ukraine APOCs.
Below 40% HP, after recent damage, a tank may withdraw behind healthy friendly
APOCs. At least two tanks above 65% HP must be nearby. Simultaneous withdrawal
is limited to one quarter of nearby tanks. Destinations must pass the engine's
cell check and lie away from the current enemy. The withdrawal lasts 150
simulation frames. During withdrawal the unit temporarily leaves its team so
the team's attack script cannot override movement. It then tries to rejoin
the original live team; if native recruitment rejects it, it resumes Hunt
independently. The cooldown is 450 frames. No HP is restored.

This is a prototype: controller state is not serialized; loading saves and
multiplayer are not validated. Do not distribute it as a release patch. The
automated combat fixture creates tanks explicitly to test controller behavior;
that does not prove natural AI production reaches 50 tanks.

The initial load crash was caused by invalid newly registered team data.
Both list ordering and key capitalization were corrected. Runtime inspection
now confirms WAWUK50T references WAWUK50F and WAWUK50S, and that WAWUK50F
contains 50 APOCs. Repeated runs entered the game without a new crash report.

To restore the isolated copy, with its game closed, replace `gamemd.exe` and
`expandmd99.mix` with the two files in its `.ai-cover-backup` directory. Use
temporary files followed by atomic replacement if either file is hardlinked.
The backup predates this experiment and preserves its previous state.

## Regroup experiment v1

The WAWUK50T team now checks its 10th-to-90th percentile longitudinal spread.
At a 3072-lepton spread, members more than 1024 leptons ahead of the median
may wait. Their attack target must be at least 3072 Manhattan leptons away,
and they must not have received damage during the last 90 simulation frames.
The local clearing heuristic searches a 5x5 candidate grid around each front
unit, requiring at least 20 of 25 surrounding cell probes to be passable
(including temporarily moving-blocked cells). This is a local width heuristic,
not a guarantee of global path connectivity or safety from every nearby enemy.
At most approximately one quarter of the original team may wait simultaneously.
Waiters release when 70% of remaining team members are within 2048 Manhattan
leptons, after a minimum 90 frames, or after a 450-frame timeout. New damage
cancels waiting. The original native team is rejoined where possible, otherwise
Hunt resumes. Existing wound withdrawal still takes priority for held units
only after their hold terminates.

Isolated runtime fixtures passed both wound withdrawal regression and an
artificially elongated 50-member native team: 18 holds and 13 releases during
the recorded fixture. This does not validate every bridge, cliff or real map.
Evidence: `.temp/ai-path-audit/regroup-runtime.json`.
`upgrade.py` installs only after EXE and MIX hashes match the previous manifest
and the project game is closed; it saves the previous experimental EXE and
manifest before replacing. The original full rollback remains available.
