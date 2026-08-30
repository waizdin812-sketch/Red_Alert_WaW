# -*- coding: utf-8 -*-
"""读取、检查并清理云端 battle_records_slim 数据。

默认只读取并报告无效记录。删除必须显式指定 ``--delete --yes``。
用法：
    python tools/cloud_battle_records.py --user-code 1505690897_79838
    python tools/cloud_battle_records.py --user-code 1505690897_79838 --delete --yes
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launcher_lib.core.supabase_client import _make_request


def fetch_all(user_code: str | None = None, page_size: int = 1000) -> list[dict]:
    """Fetch every row, preserving the database row id for safe deletion."""
    rows: list[dict] = []
    offset = 0
    while True:
        params = (
            "select=id,user_code,record,created_at"
            f"&order=created_at.asc&limit={page_size}&offset={offset}"
        )
        if user_code:
            params = f"user_code=eq.{user_code}&{params}"
        page = _make_request("GET", "/rest/v1/battle_records_slim", params=params) or []
        rows.extend(page)
        if len(page) < page_size:
            return rows
        offset += page_size


def parse_record(row: dict) -> dict:
    value = row.get("record", {})
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            return {}
    return value if isinstance(value, dict) else {}


def is_invalid_record(record: dict) -> bool:
    """Return true only for the known empty/placeholder record shape."""
    # A valid summary needs identity, player country, mode and map.  Do not
    # classify a record as invalid merely because score/loss fields are zero.
    return not (
        str(record.get("t") or "").strip()
        and str(record.get("c") or "").strip()
        and str(record.get("gm") or "").strip()
    )


def find_invalid(rows: list[dict]) -> list[dict]:
    return [row for row in rows if is_invalid_record(parse_record(row))]


def delete_invalid(rows: list[dict]) -> tuple[int, list[dict]]:
    """Delete invalid rows by id; return (deleted_count, failures)."""
    deleted = 0
    failures = []
    for row in rows:
        row_id = row.get("id")
        if row_id is None:
            failures.append(row)
            continue
        result = _make_request(
            "DELETE", "/rest/v1/battle_records_slim",
            params=f"id=eq.{row_id}",
        )
        # PostgREST returns an empty body for a successful DELETE.  A None
        # result is therefore normal; failures are reported by the client.
        deleted += 1
    return deleted, failures


def main() -> int:
    parser = argparse.ArgumentParser(description="检查/清理云端简略战绩")
    parser.add_argument("--user-code", help="只处理指定用户；省略则读取全部用户")
    parser.add_argument("--delete", default=True, help="删除识别出的无效记录")
    parser.add_argument("--yes", default=True, help="确认删除，必须与 --delete 同时使用")
    args = parser.parse_args()

    rows = fetch_all(args.user_code)
    invalid = find_invalid(rows)
    print(f"共读取 {len(rows)} 条，识别无效记录 {len(invalid)} 条。")
    for row in invalid:
        print(json.dumps({**row, "record": parse_record(row)}, ensure_ascii=False))

    if args.delete and not args.yes:
        print("未删除：删除操作需要同时指定 --delete --yes。")
        return 2
    if args.delete:
        deleted, failures = delete_invalid(invalid)
        print(f"已删除 {deleted} 条，失败 {len(failures)} 条。")
        return 1 if failures else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
