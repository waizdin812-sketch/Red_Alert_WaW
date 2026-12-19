from tools.report_factory_ring import summarize,markdown
from tools.decode_factory_ring import decode
from tests.test_re_mismatch_metadata import capture


def test_report_surfaces_mismatch_without_claiming_root_cause():
    report=summarize(decode(capture()))
    assert report['first_mismatch']['source_frame']==95
    text=markdown(report)
    assert '00000001' in text and '00000002' in text
    assert 'history-slots' in text
    assert 'not the original simulation divergence' in text
    assert 'No event, registry or first-CRC-divergence evidence in this format.' not in text
