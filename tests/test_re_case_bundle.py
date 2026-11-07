import json
import zipfile

import pytest

from tools.re_case_bundle import analyze_bundles, build_bundle, import_bundle


def client(root, name, match="m", participants=2):
    path = root / name
    path.mkdir()
    (path / "manifest.json").write_text(json.dumps({
        "match_id": match, "client_id": name, "participants": participants,
        "status": "stopped",
    }), encoding="utf-8")
    (path / "events.jsonl").write_text('{"seq":1}\n', encoding="utf-8")
    return path


def test_bundle_records_complete_clients_and_hashes(tmp_path):
    output = tmp_path / "case.zip"
    result = build_bundle([client(tmp_path, "p0"), client(tmp_path, "p1")], output)
    assert result["coverage"] == "complete"
    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
        assert "bundle-manifest.json" in names
        assert "clients/p0/events.jsonl" in names


def test_bundle_preserves_missing_client_as_incomplete(tmp_path):
    result = build_bundle([client(tmp_path, "p0", participants=4)], tmp_path / "case.zip")
    assert result["coverage"] == "incomplete"
    assert result["missing_clients"] == 3


def test_bundle_rejects_mixed_match_or_duplicate_client(tmp_path):
    with pytest.raises(ValueError, match="同一个 match_id"):
        build_bundle([client(tmp_path, "p0"), client(tmp_path, "p1", match="other")], tmp_path / "x.zip")
    other = tmp_path / "other"
    other.mkdir()
    (other / "manifest.json").write_text(json.dumps({"match_id": "m", "client_id": "p0", "participants": 2}), encoding="utf-8")
    (other / "events.jsonl").write_text("{}\n", encoding="utf-8")
    original = tmp_path / "p0"
    with pytest.raises(ValueError, match="client_id 重复"):
        build_bundle([original, other], tmp_path / "y.zip")


def test_bundle_does_not_call_unknown_participant_count_complete(tmp_path):
    path = client(tmp_path, "p0")
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    manifest["participants"] = None
    (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    result = build_bundle([path], tmp_path / "unknown.zip")
    assert result["coverage"] == "incomplete"


def test_separate_player_bundles_import_and_analyze_as_one_case(tmp_path):
    from tests.test_re_diagnose import make_case
    first=make_case(tmp_path,'player-a',123)
    second=make_case(tmp_path,'player-b',456)
    first_zip=tmp_path/'a.zip';second_zip=tmp_path/'b.zip'
    build_bundle([first],first_zip);build_bundle([second],second_zip)
    report=tmp_path/'host-report'
    result=analyze_bundles([first_zip,second_zip],report)
    assert result['verdict']=='insufficient-evidence'
    bundle_info=json.loads((report/'bundles.json').read_text(encoding='utf-8'))
    assert bundle_info['coverage']=='complete'
    assert bundle_info['received_clients']==2
    assert (report/'report.html').is_file()
    document=(report/'report.html').read_text(encoding='utf-8')
    assert '最早共同记录到 CRC 不同的帧：1' in document
    assert '没有得到可对齐的 CRC 分叉帧' not in document
    sources=json.loads((report/'sources.json').read_text(encoding='utf-8'))
    assert all('.zip :: player-' in item['path'] for item in sources)


def test_import_rejects_modified_events_even_when_manifest_is_unchanged(tmp_path):
    from tests.test_re_diagnose import make_case
    path=make_case(tmp_path,'player-a')
    bundle=tmp_path/'case.zip';build_bundle([path],bundle)
    tampered=tmp_path/'tampered.zip'
    with zipfile.ZipFile(bundle) as source,zipfile.ZipFile(tampered,'w') as target:
        for item in source.infolist():
            data=source.read(item.filename)
            if item.filename.endswith('/events.jsonl'):data+=b'{"seq":2}\n'
            target.writestr(item,data)
    with pytest.raises(ValueError,match='哈希不匹配'):
        import_bundle(tampered,tmp_path/'imported')
    assert not (tmp_path/'imported').exists()
