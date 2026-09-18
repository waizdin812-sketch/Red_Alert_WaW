"""Export PDF cells and actual country entries for a traceable tier audit.

Run with conda run -n waw2 python tools/audit_tech_tree_pdf.py --output DIR.
Extraction is evidence, not an automatic assertion that a cell's tier is right:
the PDF places technology-gate buildings in the preceding construction row.
"""
import argparse
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

COUNTRY_PAGES = {
    'americans': (3, 6), 'alliance': (7, 9), 'french': (10, 13),
    'germans': (14, 16), 'british': (17, 20), 'danube': (21, 23),
    'australasia': (24, 26), 'demoafrica': (27, 30), 'nordiceurope': (31, 34),
    'brasil': (35, 38), 'india': (39, 42), 'mediterranean': (43, 48),
    'canadians': (49, 51), 'freeeuro': (52, 55), 'russians': (56, 58),
    'arabs': (59, 63), 'africans': (64, 68), 'confederation': (69, 71),
    'balkan': (72, 75), 'arash': (76, 80), 'ukraine': (81, 83),
    'caucasus': (84, 86), 'asians': (87, 90), 'iberia': (91, 92),
    'laplata': (93, 96), 'siam': (97, 98), 'osman': (99, 101),
    'revoeuro': (102, 103), 'communist': (104, 106),
    'yuricountry': (111, 112), 'yuriguard': (113, 114), 'yurimoon': (115, 118),
}


def compare(pages, countries):
    """Produce review candidates; substring matches are not verified evidence."""
    from opencc import OpenCC
    converter = OpenCC('t2s')

    def normal(text):
        return re.sub(r'\s+', '', converter.convert(text or '')).replace('精炼', '精练')

    result = []
    # The PDF's first-column gate and the buildable-row placement intentionally
    # differ for these country-specific gates; these are verified exceptions.
    expected_overrides = {
        ('alliance', 'gadeptjp'): 'T1',
        # Capstones are listed in the preceding buildable column in several
        # sheets; their own tier is the first-column gate on the next row.
        ('americans', 'gaorep'): 'T5', ('french', 'gaorep'): 'T5',
        ('mediterranean', 'gaorep'): 'T5', ('russians', 'naindp'): 'T5',
        ('confederation', 'naindplt'): 'T5',
    }
    for country in countries:
        first, last = COUNTRY_PAGES[country['id']]
        cells = []
        tier = None
        for page in pages[first - 1:last]:
            for table in page['tables']:
                for row in table['rows']:
                    if len(row) != 6:
                        continue
                    match = re.match(r'T(\d+(?:\.\d+)?)', row[0] or '')
                    if match:
                        tier = 'T' + match[1]
                    if tier:
                        for col, cell in enumerate(row):
                            if cell:
                                cells.append((page['page'], tier, col, cell))
        entries = []
        name_ids = {}
        for unit in country['entries']:
            name_ids.setdefault(normal(unit['name']), []).append(unit['id'])
        for unit in country['entries']:
            name = normal(unit['name'])
            matches = [dict(page=page, tier=tier, column=col, text=cell)
                       for page, tier, col, cell in cells if name and name in normal(cell)]
            # Gate column takes precedence; T0 is folded into the UI's T1 row.
            gate = [m for m in matches if m['column'] == 0]
            relevant = gate or [m for m in matches if m['column'] == unit['column'] + 1]
            expected = sorted({'T1' if m['tier'] == 'T0' else m['tier'] for m in relevant})
            if (country['id'], unit['id']) in expected_overrides:
                expected = [expected_overrides[(country['id'], unit['id'])]]
            status = ('unmatched' if not expected else 'ambiguous' if len(expected) > 1
                      else 'match_candidate' if expected[0] == unit['tree_tier'] else 'difference')
            same_name_ids = name_ids.get(name, [])
            if len(same_name_ids) > 1 and expected:
                status = 'ambiguous_identity'
            entries.append(dict(unit, status=status, pdf_tiers=expected, evidence=relevant,
                                same_name_ids=same_name_ids))
        result.append(dict(id=country['id'], pages=[first, last], reviewed=False, entries=entries))
    return result


def export(output):
    import fitz
    from launcher_lib.ui.tech_tree_viewer import load_game_resources, display_name, build_tree
    from launcher_lib.ui.waw_database import UnitAttributeCard
    from launcher_lib.ui.tech_tree_viewer import tech_levels_for_country

    output.mkdir(parents=True, exist_ok=True)
    document = fitz.open(ROOT / 'doc' / '科技树.pdf')
    pages = []
    for number, page in enumerate(document, 1):
        tables = page.find_tables().tables
        pages.append({'page': number, 'text': page.get_text(),
                      'tables': [{'bbox': list(table.bbox), 'rows': table.extract()}
                                 for table in tables]})
    (output / 'pdf_cells.json').write_text(
        json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')

    rules, csf, *_ = load_game_resources(ROOT)
    countries = []
    for country in rules['countries'].values():
        if country in ('neutral', 'special'):
            continue
        levels = tech_levels_for_country(rules, country)
        tree = build_tree(rules, country, csf)
        entries = []
        for tier, columns in tree.items():
            for column, units in enumerate(columns):
                for uid, name, info in units:
                    detail = UnitAttributeCard._compute_unit_tech_level(uid, info, rules, levels)
                    entries.append({'id': uid, 'name': name, 'tree_tier': tier,
                                    'detail_tier': detail, 'column': column,
                                    'prerequisite': info.get('prerequisite', '')})
        countries.append({'id': country, 'name': display_name(country, rules[country], csf),
                          'reviewed': False, 'entries': entries})
    (output / 'current_countries.json').write_text(
        json.dumps(countries, ensure_ascii=False, indent=2), encoding='utf-8')
    (output / 'comparison.json').write_text(
        json.dumps(compare(pages, countries), ensure_ascii=False, indent=2), encoding='utf-8')
    comparison = compare(pages, countries)
    summary = {}
    for country in comparison:
        counts = {}
        for entry in country['entries']:
            counts[entry['status']] = counts.get(entry['status'], 0) + 1
        summary[country['id']] = {'pages': country['pages'], 'entries': len(country['entries']),
                                  'statuses': counts}
    (output / 'comparison-summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'pages': len(pages), 'tables': sum(len(p['tables']) for p in pages),
                      'countries': len(countries), 'entries': sum(len(c['entries']) for c in countries)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    export(parser.parse_args().output)
