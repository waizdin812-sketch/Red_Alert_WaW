"""Read FPS scenario and infantry definitions from the installed WaW game."""

from dataclasses import dataclass
from pathlib import Path

from fps.terrain import read_terrain
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.formats.ini import parse_ini


@dataclass(frozen=True)
class PlacedUnit:
    category: str
    owner: str
    unit_type: str
    health_fraction: float
    x: int
    y: int
    facing: int
    mission: str = ""
    on_bridge: bool = False
    subcell: int = 0
    initial_veterancy: int = 0


class Scenario:
    def __init__(self, root: Path, map_path: Path):
        mix = MixReader((root / 'expandmd99.mix').read_bytes())
        self.rules = mix.findini('rulesmd.ini')
        map_bytes = map_path.read_bytes()
        self.map = parse_ini(map_bytes)
        self.terrain = read_terrain(map_bytes)
        base_infantry = tuple(self.rules["infantrytypes"].values())
        for section, values in self.map.items():
            self.rules.setdefault(section, {}).update(values)
        self.infantry = tuple(dict.fromkeys((*base_infantry, *self.map.get('infantrytypes', {}).values())))
        self.units = []
        for category in ('infantry', 'units', 'aircraft', 'structures'):
            for placement in self.map.get(category, {}).values():
                fields = placement.split(',')
                facing_index = 7 if category == 'infantry' else 5
                bridge_index = {"infantry": 11, "units": 10}.get(category)
                on_bridge = (bridge_index is not None and len(fields) > bridge_index
                             and fields[bridge_index].strip() in ("1", "yes", "true"))
                rank_index = {"infantry": 9, "units": 8, "aircraft": 8}.get(category)
                initial_veterancy = (int(fields[rank_index] or 0)
                                     if rank_index is not None and len(fields) > rank_index else 0)
                self.units.append(PlacedUnit(
                    category, fields[0], fields[1], int(fields[2]) / 256,
                    int(fields[3]), int(fields[4]), int(fields[facing_index] or 0),
                    fields[6].strip() if category != "structures" else "", on_bridge,
                    int(fields[5] or 0) if category == "infantry" else 0, initial_veterancy,
                ))
        self.waypoints = {}
        for key, cell in self.map.get('waypoints', {}).items():
            y, x = divmod(int(cell), 1000)
            self.waypoints[key] = (x, y)

    def weapon(self, infantry: str, slot='primary'):
        weapon_id = self.rules[infantry.lower()].get(slot.lower(), '')
        return weapon_id, self.rules.get(weapon_id, {})
