import io
import zipfile

from tools.re_sync_corpus import inventory, summarize_incident
from tools.triage_re_sync_case import parse_report_bytes


def report(name='SYNC0.TXT', frame='15970', version='#299', extra=''):
    return parse_report_bytes((f'Version: {version}\nFrames: {frame}\nFrameSendRate: 5\nCRC[0]=abc\n'+extra).encode(),name,name)


def test_frame_not_overwritten_by_framesendrate():
    r = report()
    assert r['metadata']['frames'] == '15970'
    assert r['metadata']['framesendrate'] == '5'


def test_invalid_or_mixed_reports_not_eligible():
    for other in (report('SYNC1.TXT',frame='bad'), report('SYNC1.TXT',frame='2'),
                  report('SYNC1.TXT',version='#359'),report()):
        assert not summarize_incident('case',[report(),other],'old')['eligible']


def test_nested_inventory_separates_cohorts_and_missing_headers(tmp_path):
    inner = io.BytesIO()
    with zipfile.ZipFile(inner,'w') as z:
        z.writestr('SYNC0.TXT',"Version: #299\nFrames: 10\n*** Bullet Type's ***\nx\n")
        z.writestr('SYNC1.TXT','Version: #299\nFrames: 10\n')
        z.writestr('SYNC355.0.jpg',b'image')
    archive = tmp_path/'old.zip'
    with zipfile.ZipFile(archive,'w') as z:
        z.writestr('case.zip',inner.getvalue())
    current = tmp_path/'new'
    current.mkdir()
    for i in range(2):
        (current/f'SYNC{i}.TXT').write_text(f'Version: #359\nFrames: 20\nCRC[20]={i+1}\n')
    result = inventory(archive,current)
    assert len(result['incidents']) == 2
    old, new = result['incidents']
    assert old['missing_sections'] == ["Bullet Type's"]
    assert old['differing_sections'] == []
    assert new['partition_shapes'] == [(1,1)]
    assert result['cohorts']['legacy-version-unverified']['reports'] == 2
    assert result['excluded_members'][0]['reason'] == 'not-sync-text'
    assert not result['root_cause_confirmed']
