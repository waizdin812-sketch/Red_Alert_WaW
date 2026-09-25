import os
import struct

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets

from launcher_lib.utils import score_breakdown_overlayc as overlay_module


def test_reads_every_playable_house(monkeypatch):
    base = 0x400000
    table = 0x1000000
    human = 0x2000000
    ai = 0x3000000
    spectator = 0x4000000
    types = {human: 0x5000000, ai: 0x6000000, spectator: 0x7000000}
    memory = {
        (base + overlay_module.PLAYER_OBJECTS_RVA, 4): struct.pack('<I', table),
    }
    addresses = [human, ai, spectator, 0, 0, 0, 0, 0]
    for index, address in enumerate(addresses):
        memory[(table + index * 4, 4)] = struct.pack('<I', address)
    for address, is_human, is_spectator, country, name in (
            (human, True, False, 'Americans', 'Alice'),
            (ai, False, False, 'Russians', ''),
            (spectator, True, True, 'French', 'Observer')):
        memory[(address + 0x1EC, 1)] = bytes([is_human])
        memory[(address + 0x1F1, 1)] = bytes([is_spectator])
        memory[(address + 0x34, 4)] = struct.pack('<I', types[address])
        memory[(types[address] + 0x64, 64)] = country.encode() + bytes(64 - len(country))
        if is_human:
            encoded_name = name.encode('utf-16-le') + b'\0\0'
            memory[(address + 0x1602A, 64)] = encoded_name + bytes(64 - len(encoded_name))

    monkeypatch.setattr(overlay_module, 'read_mem',
                        lambda _handle, address, size: memory[(address, size)])
    monkeypatch.setattr(overlay_module, '_country_display_name',
                        lambda country: f'CN-{country}')

    houses = overlay_module.read_all_score_houses(1, base)

    assert [house.address for house in houses] == [human, ai]
    assert [house.label for house in houses] == [
        '玩家 Alice CN-Americans', 'AI CN-Russians']


def test_overlay_rows_follow_house_count():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    widget = overlay_module.ScoreOverlay()
    houses = [
        overlay_module.ScoreHouse(0x10, True, 'Alice', '美国'),
        overlay_module.ScoreHouse(0x20, False, '', '苏维埃俄罗斯'),
        overlay_module.ScoreHouse(0x30, False, '', '法兰西共和国'),
    ]
    widget._set_scores(houses, {
        0x10: (1, 2, 3, 6),
        0x20: (4, 5, 6, 15),
        0x30: (7, 8, 9, 24),
    })

    assert len(widget.labels) == 3
    assert widget.labels[0x10].text().startswith('玩家 Alice 美国')
    assert widget.labels[0x20].text().startswith('AI 苏维埃俄罗斯')
    assert widget.labels[0x30].text().startswith('AI 法兰西共和国')

    widget._set_scores(houses[:1], {0x10: (2, 3, 4, 9)})
    assert list(widget.labels) == [0x10]

    widget.deleteLater()
    app.processEvents()
