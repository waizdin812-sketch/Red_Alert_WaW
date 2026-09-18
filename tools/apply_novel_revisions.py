#!/usr/bin/env python3
"""Apply reviewed paragraph replacements to a DOCX without changing styles."""

import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from xml.etree import ElementTree as ET

W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS = {'w': W_NS}


def main(source, revisions, output):
    source, revisions, output = map(Path, (source, revisions, output))
    replacement_text = revisions.read_text(encoding='utf-8')
    replacements = {
        int(index): text.strip()
        for index, text in re.findall(r'<P(\d+)>(.*?)</P\1>', replacement_text, re.S)
    }
    with ZipFile(source) as archive:
        root = ET.fromstring(archive.read('word/document.xml'))
        paragraphs = []
        for paragraph in root.findall('.//w:body/w:p', NS):
            text = ''.join(node.text or '' for node in paragraph.findall('.//w:t', NS))
            if text.strip():
                paragraphs.append(paragraph)
        if max(replacements, default=-1) >= len(paragraphs):
            raise ValueError('revision paragraph index exceeds document length')
        for index, text in replacements.items():
            nodes = paragraphs[index].findall('.//w:t', NS)
            if not nodes:
                raise ValueError(f'paragraph {index} contains no text run')
            nodes[0].text = text
            for node in nodes[1:]:
                node.text = ''
        ET.register_namespace('w', W_NS)
        document_xml = ET.tostring(root, encoding='utf-8', xml_declaration=True)
        with ZipFile(output, 'w', ZIP_DEFLATED) as target:
            for item in archive.infolist():
                target.writestr(
                    item, document_xml if item.filename == 'word/document.xml'
                    else archive.read(item.filename))
    print(f'applied={len(replacements)} output={output}')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('usage: apply_novel_revisions.py SOURCE REVISIONS OUTPUT')
    main(*sys.argv[1:])
