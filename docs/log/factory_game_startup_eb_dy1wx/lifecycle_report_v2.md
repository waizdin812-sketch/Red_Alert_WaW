# Factory observation report

Self-test: True; this is not evidence of a naturally occurring RE.

Retained records: 155
Frame range: [55, 3625]
Unknown constructor history: 0

| Operation | Count | Null product |
|---|---:|---:|
| constructor-exit | 35 | 35 |
| abandon-entry | 54 | 54 |
| complete-entry | 33 | 0 |
| destructor-entry | 33 | 33 |

## Observed address reuse

| Local address | Constructor lifetimes |
|---|---:|
| 0x384ec80 | 2 |
| 0x18f80d20 | 20 |
| 0x18f80870 | 2 |
| 0x18f850a0 | 4 |

## Restart observations

Matched: 0; unmatched: 0.
Raw exit EAX alone does not establish that a production request executed.

## Evidence limits

- Lifetime IDs are capture-local constructor associations; missing/overwritten constructors remain unknown.
- Destructor entry does not prove destruction completed; nested destructor calls retain the observed lifetime.
- Entry snapshots alone do not establish return values or original RE cause.
- A full ring may have overwritten history; exact overwrite count is not recorded.
- Structural checks do not authenticate content or detect every data corruption.
- Null products are observations, not fault diagnoses.
- No event, registry or first-CRC-divergence evidence in this format.
- Missing destructor entry is not proof of a leak.
