# Object ID origin evidence — 2026-10-31

The general diagnostic gap is object identity across assignment, removal, destruction and address reuse. This increment observes actual ID assignment; it does not claim a complete object lifetime.

## Static audit

Abstract constructor 0x410170 initializes base+0x10 to FFFFFFFF; it does not allocate the usable ID. IRTTITypeInfo is a secondary interface at base+4. Its Create_ID slot is +0x14, resolving to 0x410230. The first attempted +8 slot instead resolves to 0x410600 / constant-return thunk; preserved evidence re-lifetime-slots-20261031.json is not an ID-writer identification. Correct slot is in re-transport-writers-20261031.json.

0x410230 receives the interface pointer on the stack, writes interface+0xC (base+0x10), obtains the value from 0x68BCB0 when Scenario exists, otherwise writes zero. Exact walks: re-id-allocation-20261031.json and re-id-counter-20261031.json. Probe records function entry and return, pointer, old and assigned ID, local context and caller, with binary/runtime byte checks. Only isolated network fixture enables it.

0x7258D0 is an expired-pointer notification candidate, not proof of memory destruction; direct walk has an unresolved indirect jump at 0x725AB1. 0x4105A0 is a base deleting-destructor candidate but does not establish coverage of derived destruction. Neither is installed as a universal lifetime end hook.

Target+0x11C matches local YRpp Transporter layout candidate. Entry/removal paths 0x4DE630/0x4DE670 and callees 0x710670/0x4734B0 do not directly write that offset in the audited direct walks. Calls were not recursively exhausted; do not assert these are the pointer writer or that transport behavior explains airport RE.

## Runtime

re-network-id-assignment-20261031.json, capture 565057a56463: two local clients, 760 common frames 0–759, all CRC-equal; no injector exceptions, cleanup and input restoration passed. ID validation in re-id-assignment-validation-20261031.json finds 92924 / 92928 observed assignments, no pairing issues. Both clients' six commanded tank receiver IDs 1098429–1098434 link to actual frame-0 assignment returns, instead of being trusted solely from a later snapshot.

There are 50774 / 50762 repeated assignment events at previously observed addresses. These counts are not destruction counts or proof of use-after-free; initialization, repeated assignment and address reuse must be distinguished. Counts over differently ended recordings are not synchronization comparisons. Full raw observations are expensive: this run reached fewer frames in the same requested wall time than the previous run. That is a warning signal, not a controlled performance benchmark. Do not enable the current all-object JS recorder for production multiplayer.

tools/re_object_identity.py records observed assignment epochs and validates pairs. tools/validate_re_object_ids.py links command receivers to their last local assignment. General loader preserves/checks rows. Destruction, load/reset writers, generation continuity, corresponding cross-client births, capture overhead and production C++ implementation remain pending. No historical RE cause or repair is proven.

Next: identify class/caller distribution in existing capture before repeating runs; restrict high-volume observation to verified simulation-object paths without hiding missing coverage. Audit the actual transporter field writers and destruction/notification semantics.

## Follow-up: volume source and general command origins

Offline profile re-id-volume-profile-20261031.json shows client0 92650/92924 assignment events at frame zero. The largest source has 75558 events (about 81.3%), return site RVA 0x7BD95 and vtable RVA 0x3E4EEC. Native virtual +0x2C resolves to 0x487E60, returning 11 (local enum Cell). The constructor walk from actual 0x47BBF0 includes the direct ID allocation call at 0x47BD90. See re-cell-constructor-audit-20261031.json and re-id-volume-type-confirmed-20261031.json.

Correction: initial exploratory walk 0x47BD60 starts inside an instruction and its first decoded branch is invalid; likewise the initial linear bytes at 0x47BD40 are not an established boundary. Do not use those prefixes as control-flow proof. The actual constructor-root walk supersedes them.

No cell records were dropped. Map-cell identity can matter to simulation and command destinations; high volume alone is not justification for silently removing evidence. Frame-zero concentration means whole-run frame throughput is not a steady-state performance measurement. Optimize startup encoding/batching and separate startup/runtime cost before drawing conclusions.

General analysis now emits object_identity_origins and Chinese HTML links from each command receiver to its last preceding confirmed assignment. Missing history, unobserved ID change and malformed assignment evidence are separate statuses. Future assignments are never used to explain earlier calls. Existing capture gives 24/24 linked calls on each client, loader issues empty. Assignment epochs still do not prove destruction or absence of pointer reuse.

This increment used saved evidence only, without another game launch. Next priorities remain audited destruction/notification coverage, transporter writer origins and low-overhead capture that preserves required identity history.

## Subsequent native building destruction evidence

Concrete deleting destructor slots: Unit vtable 0x7F5C70+0x20 -> 0x746E80; Building 0x7E3EBC+0x20 -> 0x459F20; Cell 0x7E4EEC+0x20 -> 0x487E80. Exact walks in re-derived-destructor-audit-20261031.json show each wrapper invokes its concrete destructor, then conditionally calls 0x7C8B3D when flag bit0 is set. Only Building wrapper is instrumented this increment. A flag request is not proof of allocator internals, and direct concrete-destructor calls may bypass this wrapper.

Entry records pointer/ID/vtable/delete flags and caller. Return records only saved identity and current context; it never dereferences potentially freed memory. tools/re_object_destruction.py validates entry/return pairing and links to prior observed ID assignment. General loader preserves records. Command origin analysis now marks references after observed destruction without new assignment, instead of silently presenting the old ID as a valid live identity. This is a suspicious evidence boundary, not proof of use-after-free: missing lifetime paths and alternate ID writers remain possible.

Native run re-network-building-destruction-20261031.json, capture d596818b36f3: both endpoints observe airport ID1098436 assigned at frame0, then Building deleting wrapper entered and returned at frame737, delete flag bit0 set, caller RVA0x325D7D. Both local assignment links match; validation issues empty. Evidence re-building-destruction-validation-20261031.json. Common frames0–818 (819 frames) all CRC-equal; no injector exception, owned process cleanup and input restore passed. No RE reproduced.

Next: connect invalidation/target reference writes around the observed destruction; expand actual lifecycle coverage beyond Building wrapper and distinguish in-place recreation/load. Avoid calling this a complete lifecycle or root-cause solution.
