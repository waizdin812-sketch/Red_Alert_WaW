"""统计 rulesmd.ini 中的辐射武器单位及各类免疫单位。

用法（在项目根目录执行）：
    conda run -n waw2 python tools/stat_radiation_mindcontrol.py

输出：tools/radiation_mindcontrol_report.md
"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launcher_lib.utils.basereader import MixReader  # noqa: E402


def boolean(value):
    return str(value or "").strip().lower() in {"yes", "true", "1", "on"}


def integer(value, default=0):
    try:
        return int(str(value or default).split(";", 1)[0].strip())
    except (TypeError, ValueError):
        return default


def names_from_csf(csf, unit_id, unit):
    key = str(unit.get("uiname", "")).split(":")[-1].strip().lower()
    for candidate in (f"name:{key}", f"name:{unit_id.lower()}"):
        item = csf.get(candidate)
        if isinstance(item, dict) and item.get("text"):
            return " ".join(str(item["text"]).split())
        if isinstance(item, (tuple, list)) and item:
            return " ".join(str(item[0]).split())
    return unit_id


def split_list(value):
    return [x.strip() for x in str(value or "").replace(";", ",").split(",") if x.strip()]


def dedupe_by_csf_name(rows):
    """Keep one representative ID for each localized CSF name."""
    representatives = {}
    for unit_id, display_name, *metadata in rows:
        key = " ".join(str(display_name).split()).casefold()
        current = representatives.get(key)
        candidate = (unit_id, display_name, *metadata)
        if current is None or (len(unit_id), unit_id.casefold()) < (len(current[0]), current[0].casefold()):
            representatives[key] = candidate
    return list(representatives.values())


def main():
    rules_mix_path = ROOT / "expandmd99.mix"
    lang_mix_path = ROOT / "langmd.mix"
    if not rules_mix_path.exists():
        raise FileNotFoundError(rules_mix_path)

    rules_mix = MixReader(rules_mix_path.read_bytes())
    rules = rules_mix.findini("rulesmd.ini")
    art = rules_mix.findini("artmd.ini")
    csf = {}
    if lang_mix_path.exists():
        csf = MixReader(lang_mix_path.read_bytes()).findcsf("ra2md.csf") or {}

    # Cache explicit radiation warheads and animation damage definitions.
    radiation_warheads = {
        section.lower()
        for section, data in rules.items()
        if isinstance(data, dict) and boolean(data.get("radiation"))
    }
    anim_radiation = set()
    for anim, data in art.items():
        if not isinstance(data, dict) or integer(data.get("damage")) <= 0:
            continue
        warhead = str(data.get("warhead", "")).strip().lower()
        if warhead in radiation_warheads:
            anim_radiation.add(anim.lower())

    weapon_slots = {"primary", "secondary", "eliteprimary", "elitesec", "elitesecondary", "elite_secondary"}
    unit_ids = []
    unit_categories = {}
    for category in ("infantrytypes", "vehicletypes", "aircrafttypes", "buildingtypes"):
        for unit_id in rules.get(category, {}).values():
            if str(unit_id).strip():
                unit_id = str(unit_id).strip()
                unit_ids.append(unit_id)
                unit_categories[unit_id.lower()] = category

    radiation_units, rad_immune, mc_immune = [], [], []
    seen = set()
    for unit_id in unit_ids:
        uid = unit_id.lower()
        if uid in seen:
            continue
        seen.add(uid)
        unit = rules.get(uid, {})
        if not isinstance(unit, dict):
            continue
        if boolean(unit.get("immunetoradiation")):
            rad_immune.append((unit_id, names_from_csf(csf, unit_id, unit), unit_categories.get(uid)))
        is_buildable_mobile_unit = (
            unit_categories.get(uid) != "buildingtypes"
            and integer(unit.get("techlevel"), default=-1) >= 0
            and not boolean(unit.get("unbuildable"))
        )
        if is_buildable_mobile_unit and (
            boolean(unit.get("immunetopsionics"))
            or boolean(unit.get("immunetopsionicweapons"))
        ):
            mc_immune.append((unit_id, names_from_csf(csf, unit_id, unit), unit_categories.get(uid)))
        weapon_names = [v for k, v in unit.items() if k.lower() in weapon_slots]
        has_rad = False
        for weapon_name in weapon_names:
            weapon = rules.get(str(weapon_name).lower(), {})
            if not isinstance(weapon, dict):
                continue
            if integer(weapon.get("radlevel")) > 0:
                has_rad = True
                break
            wh = str(weapon.get("warhead", "")).strip().lower()
            if wh in radiation_warheads:
                has_rad = True
                break
            if any(a.lower() in anim_radiation for a in split_list(weapon.get("animlist"))):
                has_rad = True
                break
        if has_rad:
            radiation_units.append((unit_id, names_from_csf(csf, unit_id, unit), unit_categories.get(uid)))

    radiation_units = dedupe_by_csf_name(radiation_units)
    rad_immune = dedupe_by_csf_name(rad_immune)
    mc_immune = dedupe_by_csf_name(mc_immune)

    def section(title, rows):
        groups = {"采矿单位": [], "步兵": [], "载具": [], "飞机": [], "其他": []}
        for uid, name, category in rows:
            low = uid.lower()
            if category == "infantrytypes":
                group = "步兵"
            elif category == "aircrafttypes":
                group = "飞机"
            elif category == "vehicletypes" and any(token in low for token in ("min", "harv", "ore", "gmin")):
                group = "采矿单位"
            elif category == "vehicletypes":
                group = "载具"
            else:
                group = "其他"
            groups[group].append((uid, name))
        lines = [f"## {title}", ""]
        for group, entries in groups.items():
            if not entries:
                continue
            lines += [f"### {group}", "", "|  |  |  |", "|---|---|---|"]
            entries = sorted(entries, key=lambda x: x[0].lower())
            for i in range(0, len(entries), 3):
                cells = []
                for uid, name in entries[i:i + 3]:
                    escaped_name = name.replace("|", "\\|")
                    cells.append(f"`{uid}`  {escaped_name}")
                lines.append("| " + " | ".join(cells + [""] * (3 - len(cells))) + " |")
            lines.append("")
        lines.append("")
        return lines

    output = ["# 辐射与心控单位统计", "", "数据来源：`expandmd99.mix` / `rulesmd.ini`、`artmd.ini`、`langmd.mix` / `ra2md.csf`。", ""]
    output += section("拥有辐射武器的单位", radiation_units)
    output += section("免疫辐射的单位", rad_immune)
    output += section("免疫心控的单位", mc_immune)
    out_path = ROOT / "tools" / "radiation_mindcontrol_report.md"
    out_path.write_text("\n".join(output), encoding="utf-8")
    print(f"radiation weapons: {len(radiation_units)}")
    print(f"radiation immune: {len(rad_immune)}")
    print(f"mind-control immune: {len(mc_immune)}")
    print(out_path)


if __name__ == "__main__":
    main()
