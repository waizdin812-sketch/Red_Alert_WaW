"""统计指定玩家在云端各国家的简略战绩。

用法：python tools/report_cc_countries.py [玩家昵称]
默认昵称为 CC。需要使用项目现有的 Supabase 配置。
"""
from __future__ import annotations

import sys
from pathlib import Path
from collections import defaultdict

# Allow direct execution via ``python tools/report_cc_countries.py``.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launcher_lib.core import supabase_client as cloud
from launcher_lib.core.config import PathConfig


def _find_user_codes(display_name: str) -> list[str]:
    rows = cloud._make_request(
        "GET", "/rest/v1/user_profiles",
        params=f"display_name=eq.{display_name}&select=user_code,display_name",
    ) or []
    return [str(row.get("user_code")) for row in rows if row.get("user_code")]


def _country_names() -> dict[str, str]:
    mapping = getattr(PathConfig(), "country_mapping", {})
    return {str(item.get("eng")): str(name) for name, item in mapping.items()}


def main() -> int:
    nickname = sys.argv[1] if len(sys.argv) > 1 else "CC"
    codes = _find_user_codes(nickname)
    if not codes:
        print(f"未找到昵称为 {nickname!r} 的用户")
        return 1

    records = []
    for code in codes:
        records.extend(cloud.download_battle_records_slim(code, limit=5000))
    stats = defaultdict(lambda: [0, 0])
    names = _country_names()
    for record in records:
        country = str(record.get("c") or "未知国家")
        country = names.get(country, country)
        stats[country][0] += 1
        stats[country][1] += int(bool(record.get("v", False)))

    print(f"玩家: {nickname}    用户码: {', '.join(codes)}    总场次: {len(records)}")
    print("国家\t场次\t胜场\t胜率")
    print("-" * 42)
    for country, (games, wins) in sorted(stats.items(), key=lambda item: (-item[1][0], item[0])):
        print(f"{country}\t{games}\t{wins}\t{wins / games * 100:.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
