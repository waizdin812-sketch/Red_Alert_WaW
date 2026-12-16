# Factory observation report

Self-test: False; capture provenance must be checked separately.

Retained records: 57
Frame range: [53, 2177]
Unknown constructor history: 0

| Operation | Count | Null product |
|---|---:|---:|
| constructor-exit | 13 | 13 |
| abandon-entry | 22 | 22 |
| complete-entry | 11 | 0 |
| destructor-entry | 11 | 11 |

## First observed mismatch

No committed mismatch metadata in this capture; this does not prove synchronization.

## Observed address reuse

| Local address | Constructor lifetimes |
|---|---:|
| 0x1ba90d70 | 11 |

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
- No complete event execution history, registry snapshot or original divergence instruction.
- Missing destructor entry is not proof of a leak.
