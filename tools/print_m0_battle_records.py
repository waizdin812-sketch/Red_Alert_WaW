# -*- coding: utf-8 -*-
"""打印云端 battle_records_slim 中地图索引 m=0 的记录。"""

import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launcher_lib.core.supabase_client import _make_request


def fetch_all(page_size=1000):
    """分页获取 battle_records_slim，直到服务端返回不足一页。"""
    rows = []
    offset = 0
    while True:
        page = _make_request(
            "GET",
            "/rest/v1/battle_records_slim",
            params=(
                "select=user_code,record,created_at"
                f"&order=created_at.asc&limit={page_size}&offset={offset}"
            ),
        )
        if not page:
            break
        rows.extend(page)
        if len(page) < page_size:
            break
        offset += page_size
    return rows


def main():
    rows = fetch_all()
    matched = 0
    for row in rows:
        try:
            record = row.get("record", {})
            if isinstance(record, str):
                record = json.loads(record)
            if record['c'] != 'americans':
                continue
            if str(record.get("m", "")).strip() != "0":
                continue
        except (TypeError, ValueError, AttributeError):
            continue

        matched += 1
        print(json.dumps({**row, "record": record}, ensure_ascii=False, indent=2))

    print(f"共获取 {len(rows)} 条，m=0 匹配 {matched} 条。")


if __name__ == "__main__":
    main()
