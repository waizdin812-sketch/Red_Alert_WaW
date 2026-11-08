"""Export a reviewable two-process production test; ordinary RE diagnosis stays gated."""
import argparse
import hashlib
import html
import json
from pathlib import Path

from .re_case_bundle import build_bundle
from .re_production_evidence import _changes
from .re_difference_inventory import semantic
from .validate_re_production_fixture import validate, LABELS

NAMES=dict(zip(LABELS,['展开基地车','开始生产发电厂','暂停','恢复','取消','再次生产发电厂']))


def render(validation):
    esc=lambda value:html.escape(str(value),quote=True)
    pieces=['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
        '<title>双进程生产记录实测</title><style>body{font:16px/1.6 system-ui;max-width:1280px;margin:32px auto;padding:0 20px;color:#233044}table{border-collapse:collapse;width:100%;margin:20px 0}td,th{border:1px solid #ccd5df;padding:10px;text-align:left;vertical-align:top}th{background:#e8eef5}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5f8;padding:12px}.notice{border-left:5px solid #b87813;padding:14px;background:#fff6dd}</style>',
        '<h1>真实双进程：生产命令 → 函数调用 → 状态变化</h1>',
        '<p class="notice">这是本机两个真实游戏进程的受控测试。测试脚本向游戏原生出站队列提交命令，另一端只记录；不是人工点击，也不是自然 RE 复现。本轮没有发生失步。记录用于证明生产链能被采集和核验，不能据此宣称找到了历史 RE 根因。</p>',
        '<p>严格验证：'+('通过' if validation['experiment_validated'] else '未通过')+
        '；共同 CRC 帧数：'+esc(validation['common_crc_frames'])+'；范围：'+esc(validation['crc_frame_range'])+'。</p>',
        '<p><a href="player0.zip">玩家 0 完整记录</a> · <a href="player1.zip">玩家 1 完整记录</a> · <a href="validation.json">完整验证 JSON</a></p>']
    if validation['issues']:
        pieces.append('<h2>未通过项目</h2><pre>'+esc(json.dumps(validation['issues'],ensure_ascii=False,indent=2))+'</pre>')
    pieces.append('<h2>逐条命令与调用</h2><p>余额字段表示尚需支付的生产费用，不是玩家总资金。两端地址和本地序号允许不同；调用位置使用模块名及相对偏移。</p>')
    pieces.append('<table><tr><th>步骤 / 执行帧</th><th>玩家 0</th><th>玩家 1</th></tr>')
    for index,label in enumerate(LABELS):
        fragments=[];frames=[]
        for client in validation['clients']:
            events=client['events'];sequences=client['executed_event_sequences']
            frame=events[index]['frame'] if index<len(events) else None;frames.append(frame)
            event_seq=sequences[index] if index<len(sequences) else None
            calls=sorted((c for c in client['production_calls'] if c['event_seq']==event_seq),key=lambda c:c['entry_seq'])
            lines=['命令记录 seq '+esc(event_seq)]
            for call in calls:
                changes=_changes(semantic(call['before']),semantic(call['after']))
                readable=['{}: {} → {}'.format(x['field'],x.get('before'),x.get('after')) for x in changes]
                location=call.get('caller') or {}
                lines.extend(['<b>'+esc(call['name'])+'</b>，返回 '+esc(call['return_value']),
                    esc(location.get('module'))+' + '+esc(location.get('rva'))+
                    '；seq '+esc(call['entry_seq'])+' → '+esc(call['leave_seq']),
                    '<pre>'+esc(chr(10).join(readable) or '记录字段未变化')+'</pre>'])
            fragments.append('<td>'+'<br>'.join(lines)+'</td>')
        pieces.append('<tr><td>'+esc(NAMES[label])+'<br>执行帧 '+esc(frames)+'</td>'+''.join(fragments)+'</tr>')
    pieces.append('</table><h2>生产完成的证据</h2>')
    for client in validation['clients']:
        ready=client['ready_for_placement']
        pieces.append('<h3>'+esc(client['client'])+'</h3><pre>'+esc(json.dumps(ready,ensure_ascii=False,indent=2))+'</pre>')
    pieces.append('<p>完成标准：同一候选生产对象为 GAPOWR，进度 54，待支付余额 0，生产暂停以等待放置；之后继续核对至少 120 帧 CRC。此测试没有执行建筑放置或单位批量生产。</p>')
    writes=validation.get('production_write_comparison')
    if writes and any(c['writes'] for c in writes['clients']):
        pieces.append('<h2>实际指令写入与地址复用</h2><p>两端配对确认写入 '+esc(writes['matched_writes'])+
            ' 次。下表显示各写入位置的首个观测；全量见 validation.json。空闲时的生产更新没有直接命令父链，不强行归给最近命令。</p>')
        for client in writes['clients']:
            pieces.append('<h3>'+esc(client['client'])+'</h3><details><summary>工厂创建、销毁及内存地址复用</summary><pre>'+esc(json.dumps(client['lifetimes'],ensure_ascii=False,indent=2))+'</pre></details>')
            pieces.append('<table><tr><th>写入类别 / 帧</th><th>实际指令及字段</th><th>旧值 → 输入 → 实际值</th></tr>')
            seen=set()
            for write in client['writes']:
                anchor=write['anchor'];name=anchor['name']
                if name in seen:continue
                seen.add(name)
                fields=write['fields'];lines=[];values=[]
                for f in fields:
                    site=f.get('instruction') or anchor.get('site') or {}
                    lines.append(esc(f['name'])+' · '+esc(site.get('module'))+' + '+esc(site.get('rva')))
                    if 'actual' in f:values.append(esc(f['old'])+' → '+esc(f['proposed'])+' → '+esc(f['actual']))
                    else:values.append('指针空/非空 '+esc(f.get('old_nonnull'))+' → '+esc(f.get('new_nonnull')))
                pieces.append('<tr><td>'+esc(name)+' / '+esc(anchor['frame'])+'</td><td>'+'<br>'.join(lines)+'</td><td>'+'<br>'.join(values)+'</td></tr>')
            pieces.append('</table>')
    pieces.append('<h2>怎样核验</h2><ol><li>验证 EXE359、模块哈希、双方身份、记录连续性和归档探针哈希。</li><li>把发送端命令按有效参数与两端实际执行事件关联，再连接函数入口、返回及状态。</li><li>检查暂停、恢复、取消和再次生产的具体效果；按调用位置区分同一命令内的两次取消。</li><li>比较两端状态和完成观察，并确认后续 CRC 连续一致、进程已清理、克隆配置已还原。</li></ol>')
    pieces.append('<p>所选写入点已记录实际指令、输入及确认值；工厂的已观测创建/销毁用于区分地址复用。尚未覆盖全部写入者、产品对象生命周期和延迟更新的完整因果链。普通 RE 分析器仍会将此类测试干预记录标为证据不足，专用验证器不会把它伪装成自然 RE。</p></html>')
    return ''.join(pieces)


def export(run_path,output):
    run_path,output=Path(run_path),Path(output)
    report=json.loads(run_path.read_text(encoding='utf-8'))
    paths=[Path(c['capture_directory']) for c in report['clients']]
    validation=validate(paths,report)
    output.mkdir(parents=True,exist_ok=False)
    bundles=[]
    for index,path in enumerate(paths):
        bundle=output/f'player{index}.zip';build_bundle([path],bundle)
        bundles.append(dict(name=bundle.name,sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),size=bundle.stat().st_size))
        excerpt=[]
        with (path/'events.jsonl').open(encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line)
                if row['kind'].startswith(('production-','fixture-')) or row['kind']=='factory-lifetime' or (row['kind']=='event-enter' and row.get('event_type') in (9,14,15,16)):
                    excerpt.append(row)
        (output/f'player{index}-excerpt.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+chr(10) for r in excerpt),encoding='utf-8')
    (output/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'report.html').write_text(render(validation),encoding='utf-8')
    source=dict(source_run=str(run_path.resolve()),source_run_sha256=hashlib.sha256(run_path.read_bytes()).hexdigest(),
                source_captures=[str(p) for p in paths],bundles=bundles,
                evidence_origin='Actual two-process controlled production test; not natural RE; no divergence induced')
    (output/'sources.json').write_text(json.dumps(source,ensure_ascii=False,indent=2),encoding='utf-8')
    return dict(report=str((output/'report.html').resolve()),validated=validation['experiment_validated'],issues=validation['issues'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=export(args.run,args.output);print(json.dumps(result,ensure_ascii=False))
    return 0 if result['validated'] else 1


if __name__=='__main__':raise SystemExit(main())
