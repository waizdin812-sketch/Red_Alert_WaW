#!/usr/bin/env python3
"""Build and validate a portable multi-client RE evidence bundle.

The launcher/room host can call this after each client has uploaded its
per-client recorder directory.  It deliberately preserves incomplete cases:
missing clients are evidence coverage, not a reason to discard the incident.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from pathlib import PurePosixPath
import shutil
import tempfile
import re


def valid_client_id(value):
    return isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',value) is not None


def import_bundle(source, destination, max_bytes=8*1024**3):
    """Verify and stage a portable bundle before publishing its directory."""
    source,destination=Path(source).resolve(),Path(destination).resolve()
    if destination.exists():raise FileExistsError(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(source) as archive:
        infos=archive.infolist();names=[i.filename for i in infos]
        if len(infos)>20000 or sum(i.file_size for i in infos)>max_bytes:
            raise ValueError('诊断包超过导入容量限制')
        if len({n.casefold() for n in names})!=len(names):raise ValueError('诊断包含重复路径')
        for info in infos:
            name=info.filename;p=PurePosixPath(name)
            if (p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name or
                any(part.endswith((' ','.')) for part in p.parts) or
                (info.external_attr>>16)&0o170000==0o120000):
                raise ValueError('诊断包含不安全路径')
        if 'bundle-manifest.json' not in names:raise ValueError('缺少诊断包清单')
        manifest_info=archive.getinfo('bundle-manifest.json')
        if manifest_info.file_size>1024*1024:raise ValueError('诊断包清单过大')
        manifest=json.loads(archive.read(manifest_info).decode('utf-8'))
        clients=manifest.get('clients',[])
        if manifest.get('schema')!=1 or not isinstance(clients,list) or not clients:raise ValueError('不支持的诊断包格式')
        ids=[c.get('client_id') for c in clients]
        if any(not valid_client_id(c) for c in ids) or len(set(c.casefold() for c in ids))!=len(ids):
            raise ValueError('无效或重复的玩家标识')
        allowed={'bundle-manifest.json'}
        declared_files={}
        for name in names:
            if name in allowed:continue
            if not any(name.startswith('clients/'+c+'/') for c in ids):raise ValueError('诊断包存在未声明的玩家文件')
        for declared in clients:
            if not isinstance(declared,dict):raise ValueError('玩家记录清单格式无效')
            prefix=f"clients/{declared['client_id']}/"
            for filename,hash_key in (('manifest.json','manifest_sha256'),('events.jsonl','events_sha256')):
                name=prefix+filename
                if name not in names:raise ValueError('诊断包缺少 '+name)
                declared_files[name]=declared.get(hash_key)
        with tempfile.TemporaryDirectory(prefix='.re-import-',dir=destination.parent) as temporary:
            stage=Path(temporary)/'case';stage.mkdir()
            for info in infos:
                target=stage.joinpath(*PurePosixPath(info.filename).parts)
                if info.is_dir():target.mkdir(parents=True,exist_ok=True);continue
                target.parent.mkdir(parents=True,exist_ok=True)
                with archive.open(info) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst,1024*1024)
            for name,expected_hash in declared_files.items():
                if not isinstance(expected_hash,str) or sha256(stage.joinpath(*PurePosixPath(name).parts))!=expected_hash:
                    raise ValueError('诊断包文件哈希不匹配：'+name)
            for declared in clients:
                actual=load_client(stage/'clients'/declared['client_id'])
                for key in ('client_id','match_id','manifest_sha256','events_sha256','participants'):
                    if actual[key]!=declared.get(key):raise ValueError('玩家记录与诊断包清单不符：'+key)
                if actual['match_id']!=manifest.get('match_id'):raise ValueError('诊断包混入其他对局')
            stage.rename(destination)
    return dict(directory=str(destination),clients=[str(destination/'clients'/c) for c in ids],
        match_id=manifest['match_id'],bundle_sha256=sha256(source))


def analyze_bundles(sources,output):
    """Launcher-callable host workflow for one or more player ZIP files."""
    from launcher_lib.tools.re_diagnose import analyze_to_report, render_report
    output=Path(output).resolve()
    sources=[Path(source).resolve() for source in sources]
    if not sources:raise ValueError('至少选择一份玩家诊断包')
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.re-report-',dir=output.parent) as temporary:
        stage=Path(temporary);paths=[];imports=[]
        for index,source in enumerate(sources):
            item=import_bundle(source,stage/f'input-{index}')
            imports.append(item);paths.extend(item['clients'])
        clients=[load_client(Path(p)) for p in paths]
        if len({c['match_id'] for c in clients})!=1 or len({c['client_id'] for c in clients})!=len(clients):
            raise ValueError('请选择同一对局且玩家不重复的诊断包')
        participant_counts={c['participants'] for c in clients}
        if len(participant_counts)!=1:
            raise ValueError('各玩家记录声明的对局人数不一致')
        expected=next(iter(participant_counts))
        if isinstance(expected,int) and not isinstance(expected,bool) and len(clients)>expected:
            raise ValueError('收到的玩家记录数超过声明的对局人数')
        complete=isinstance(expected,int) and not isinstance(expected,bool) and len(clients)==expected
        result=analyze_to_report(paths,stage/'report')
        source_rows=json.loads((stage/'report'/'sources.json').read_text(encoding='utf-8'))
        for source_row,client in zip(source_rows,clients):
            owner=next(i for i in imports if any(Path(p).name==client['client_id'] for p in i['clients']))
            bundle_index=imports.index(owner)
            source_row['path']=f"{sources[bundle_index]} :: {client['client_id']}"
        (stage/'report'/'sources.json').write_text(json.dumps(source_rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        analysis=json.loads((stage/'report'/'analysis.json').read_text(encoding='utf-8'))
        (stage/'report'/'report.html').write_text(render_report(analysis,source_rows),encoding='utf-8')
        (stage/'report'/'bundles.json').write_text(json.dumps({
            'match_id':clients[0]['match_id'],
            'expected_participants':expected,
            'received_clients':len(clients),
            'coverage':'complete' if complete else 'incomplete',
            'bundles':[dict(source=str(s),sha256=i['bundle_sha256']) for s,i in zip(sources,imports)]
        },ensure_ascii=False,indent=2),encoding='utf-8')
        (stage/'report').rename(output)
        for key in ('report','analysis','sources'):result[key]=str(output/Path(result[key]).name)
        return result


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_client(path: Path) -> dict:
    manifest_path = path / "manifest.json"
    events_path = path / "events.jsonl"
    if not manifest_path.is_file() or not events_path.is_file():
        raise ValueError(f"证据目录缺少 manifest.json 或 events.jsonl: {path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError(f"manifest 必须是对象: {manifest_path}")
    match_id = str(manifest.get("match_id", "")).strip()
    client_id = str(manifest.get("client_id", "")).strip()
    if not match_id or not client_id:
        raise ValueError(f"manifest 缺少 match_id/client_id: {manifest_path}")
    if not valid_client_id(client_id):raise ValueError('client_id 必须是字母、数字、下划线或短横线')
    return {
        "path": path,
        "match_id": match_id,
        "client_id": client_id,
        "participants": manifest.get("participants"),
        "status": manifest.get("status"),
        "manifest_sha256": sha256(manifest_path),
        "events_sha256": sha256(events_path),
    }


def build_bundle(client_paths: list[Path], output: Path) -> dict:
    if not client_paths:raise ValueError('至少需要一个玩家记录')
    clients = [load_client(path.resolve()) for path in client_paths]
    if len({item["match_id"] for item in clients}) != 1:
        raise ValueError("所有客户端必须属于同一个 match_id")
    if len({item["client_id"] for item in clients}) != len(clients):
        raise ValueError("client_id 重复，拒绝混合证据")
    participant_values = {item["participants"] for item in clients}
    if len(participant_values) != 1:
        raise ValueError("各客户端 participants 不一致")
    expected = clients[0]["participants"]
    valid_count = isinstance(expected, int) and not isinstance(expected, bool) and expected >= 1
    if valid_count and len(clients)>expected:raise ValueError('玩家数超过声明人数')
    missing = (expected - len(clients)) if valid_count and expected > len(clients) else 0
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    bundle_manifest = {
        "schema": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "match_id": clients[0]["match_id"],
        "expected_participants": expected,
        "received_clients": len(clients),
        "missing_clients": missing,
        "coverage": "complete" if valid_count and not missing else "incomplete",
        "clients": [
            {key: value for key, value in item.items() if key != "path"}
            for item in clients
        ],
    }
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("bundle-manifest.json", json.dumps(bundle_manifest, ensure_ascii=False, indent=2) + "\n")
        for item in clients:
            root = item["path"]
            prefix = f"clients/{item['client_id']}/"
            for source in sorted(root.rglob("*")):
                if source.is_file():
                    archive.write(source, prefix + source.relative_to(root).as_posix())
    return bundle_manifest | {"output": str(output)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("clients", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(build_bundle(args.clients, args.output), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
