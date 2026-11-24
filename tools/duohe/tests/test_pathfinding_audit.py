import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = json.loads((ROOT / "pathfinding_audit.json").read_text())
FUNCTIONS = AUDIT["functions"]


def test_audit_is_pinned_to_expected_executable():
    assert AUDIT["exe_sha256"] == "6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5"


def test_geometry_predicate_has_no_observed_side_effects():
    predicate = FUNCTIONS["cell_legal"]
    assert predicate["calls"] == []
    assert predicate["indirect_calls"] == []
    assert predicate["absolute_writes"] == []


def test_near_cell_scan_cannot_be_called_concurrently_as_is():
    scan = FUNCTIONS["near_cell_search"]
    assert any(x["address"] == "0x87f924" for x in scan["absolute_reads"])
    assert any(x["address"] == "0xba7168" for x in scan["absolute_writes"])
    assert any(x["target"] == "0x4834a0" for x in scan["calls"])


def test_path_update_is_not_a_small_pure_leaf():
    update = FUNCTIONS["foot_update_pathfinding"]
    assert len(update["indirect_calls"]) > 0
    assert len(update["calls"]) > 10
    assert update["reachable_max"] > "0x4d399f"
