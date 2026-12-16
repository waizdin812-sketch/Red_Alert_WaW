# Factory observation report

Self-test: True; capture provenance must be checked separately.

Retained records: 3
Frame range: [53, 378]
Unknown constructor history: 0

| Operation | Count | Null product |
|---|---:|---:|
| constructor-exit | 1 | 1 |
| abandon-entry | 1 | 1 |
| complete-entry | 1 | 0 |

## First observed mismatch

No committed mismatch metadata in this capture; this does not prove synchronization.

## Observed address reuse

| Local address | Constructor lifetimes |
|---|---:|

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
