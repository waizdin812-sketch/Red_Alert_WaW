from tools.audit_tech_tree_pdf import compare


def test_same_name_variants_require_identity_review():
    pages = [{'page': i, 'tables': []} for i in range(1, 7)]
    pages[2]['tables'] = [{'rows': [['T1', '', 'Turret', '', '', '']]}]
    entries = [dict(id=uid, name='Turret', tree_tier=tier, column=1)
               for uid, tier in [('base', 'T1'), ('upgrade', 'T5')]]
    result = compare(pages, [dict(id='americans', entries=entries)])
    for entry in result[0]['entries']:
        assert entry['status'] == 'ambiguous_identity'
        assert entry['same_name_ids'] == ['base', 'upgrade']
        assert entry['pdf_tiers'] == ['T1']
        assert entry['evidence'][0]['page'] == 3
