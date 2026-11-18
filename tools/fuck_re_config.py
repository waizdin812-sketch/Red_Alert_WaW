"""Configuration reader for the standalone RE object recorder.

The recorder deliberately reads a small external allow-list instead of
hard-coding unit names.  Invalid names are ignored so a typo can never make
the game process fail during startup.
"""
from __future__ import annotations

from pathlib import Path
import re


_SECTION = re.compile(r"^\s*\[([^]]+)\]")


def rule_type_names(rules_path: str | Path) -> set[str]:
    """Return section names from a rules INI, case-insensitively."""
    names: set[str] = set()
    try:
        for line in Path(rules_path).read_text(encoding="utf-8", errors="replace").splitlines():
            match = _SECTION.match(line)
            if match:
                name = match.group(1).strip()
                if name:
                    names.add(name.upper())
    except OSError:
        return set()
    return names


def read_object_filter(path: str | Path, rules_path: str | Path) -> list[str]:
    """Read valid unit IDs from ``RE_Object.txt``.

    Blank lines and ``#``/``;`` comments are ignored.  Values must correspond
    to a rules section; invalid values are silently skipped as required by the
    diagnostic DLL contract.  The returned order is stable and duplicates are
    removed.
    """
    known = rule_type_names(rules_path)
    result: list[str] = []
    seen: set[str] = set()
    try:
        lines = Path(path).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return result
    for raw in lines:
        value = raw.split("#", 1)[0].split(";", 1)[0].strip()
        if not value:
            continue
        key = value.upper()
        if key in known and key not in seen:
            seen.add(key)
            result.append(key)
    return result


def load_default_object_filter(root: str | Path) -> list[str]:
    root = Path(root)
    config = root / ".temp" / "RE_Object.txt"
    mix_path = root / "expandmd99.mix"
    try:
        from launcher_lib.utils.basereader import MixReader
        mix = MixReader(mix_path.read_bytes())
        entry = mix.hash_map.get(mix.filename_to_key("RULESMD.INI"))
        if entry is None:
            return []
        rules = root / ".temp" / ".fuck_re_rules_from_mix.tmp"
        rules.parent.mkdir(parents=True, exist_ok=True)
        rules.write_bytes(mix.read(entry))
        try:
            return read_object_filter(config, rules)
        finally:
            rules.unlink(missing_ok=True)
    except (OSError, KeyError, ValueError):
        return []

