"""Offline multi-client diagnosis with a self-contained Chinese HTML report.

Launcher API: analyze_to_report(client_directories, new_output_directory).
Run in a worker thread; this module never attaches to a game or sends data.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
if __package__:
    from .analyze_re_flight import analyze
else:
    from analyze_re_flight import analyze

TITLES={
    'event_boundary':'指令执行与有效参数',
    'event_branch_boundary':'指令内部的函数返回与分支',
    'factory_boundary':'候选工厂的筛选输入',
    'object_boundary':'对象对 CRC 的独立贡献',
}


def escape(value):
    return html.escape(str(value),quote=True)


def location(identity):
    if not identity: return '未记录'
    return str(identity.get('module') or '未知模块')+' + '+str(identity.get('rva') or '未知偏移')


def details(value):
    return '<details><summary>查看原始证据字段</summary><pre>'+escape(json.dumps(value,ensure_ascii=False,indent=2))+'</pre></details>'


def production_section(evidence):
    labels = {
        'production-observed-input-divergence': '进入函数前，已观测输入就不同',
        'production-call-transition-divergence': '已观测入口状态相同，函数返回后出现不同',
        'production-call-alignment-unresolved': '缺少对应调用或重复调用，无法唯一对齐',
        'production-call-evidence-incomplete': '记录关联或版本证据不足',
    }
    pieces = ['<section><h2>生产命令 → 函数调用 → 字段变化</h2>',
              '<p>仅比较首个共同 CRC 分歧之前完整保留的调用。按命令、调用路径和候选工厂身份关联；重复或缺失调用不会强行按行号配对。候选 ID 尚未证明生命周期一致。</p>',
              '<p>“入口相同”仅指已记录字段；函数参数、内部全局状态和精确写入指令可能尚未覆盖。这里定位观察边界，不确诊根因。</p>',
              '<p>发现 ' + escape(evidence['total']) + ' 项；展示 ' + escape(min(50, evidence['shown'])) +
              ' 项，完整已保留字段见报告 JSON。</p>']
    for item in evidence['findings'][:50]:
        anchor = item['anchor']
        pieces.append('<h3>帧 ' + escape(anchor.get('frame')) + ' · ' +
                      escape(' → '.join(str(n) for n in anchor['call_path'])) + '</h3>')
        pieces.append('<p>' + escape(labels[item['classification']]) + '；候选工厂 ' +
                      escape(anchor.get('factory_id')) + '。</p>')
        records = item.get('evidence', [])
        if records:
            pieces.append('<table><tr><th>玩家 / 本地记录序号</th><th>命令 / 调用来源</th><th>调用期间的字段变化</th></tr>')
        for record in records:
            chain = ' → '.join(str(e['decoded'].get('event_name', e['event_type'])) +
                               '（事件 seq ' + str(e['seq']) + '）' for e in record['event_chain'])
            changes = record['changes']
            text = '<br>'.join(escape(c['field']) + ': ' + escape(json.dumps(c['before'], ensure_ascii=False)) +
                               ' → ' + escape(json.dumps(c['after'], ensure_ascii=False)) for c in changes[:20])
            pieces.append('<tr><td>' + escape(record['client']) + '<br>' + escape(record['entry_seq']) +
                          ' → ' + escape(record['leave_seq']) + '</td><td>' + escape(chain or '未处于已记录命令中') +
                          '<br>' + escape(location(record['caller'])) + '</td><td>' +
                          (text or '已记录字段无变化') + ('<br>其余字段见原始证据' if len(changes)>20 else '') + '</td></tr>')
        if records:
            pieces.append('</table>')
        pieces.append(details(item))
    if not evidence['total']:
        pieces.append('<p>在可配对的已保留调用中未发现差异；这不证明未观测生产状态一致。</p>')
    pieces.append(details(dict(clients=evidence['clients'], issues=evidence['issues'], scope=evidence['scope'])))
    pieces.append('</section>')
    return ''.join(pieces)


def production_write_section(evidence):
    pieces=['<section><h2>生产字段的实际写入与工厂生命周期</h2>',
        '<p>已配对确认写入 '+escape(evidence['matched_writes'])+' 次；差异或证据不足 '+escape(evidence['total'])+' 项。</p>',
        '<p>记录指定机器指令块的写入前值、输入操作数和后续实际值，并关联已观测的工厂创建与销毁。未覆盖所有写入；产品对象指针只比较空/非空。定时更新没有活动命令时，不把最近的一条命令当作直接原因。</p>']
    for item in evidence['findings'][:30]:
        anchor=item['anchor'];pieces.append('<h3>帧 '+escape(anchor.get('frame'))+' · '+escape(anchor.get('name'))+'</h3>')
        pieces.append('<p>'+escape(item['classification'])+'；指令位置 '+escape(location(anchor.get('site')))+'</p>'+details(item))
    if evidence['issues']:pieces.append(details(evidence['issues']))
    pieces.append('<p>写入位置和输入差异是进一步溯源的证据，仍不等于已证明最早根因。</p></section>')
    return ''.join(pieces)


def input_queue_section(evidence):
    labels={
        'rejected-at-observed-capacity-check':'容量检查拒绝，未观察到队列增长',
        'local-queue-entry-matched-to-dispatch':'本地队列增长，随后观察到内容匹配的候选派发',
        'queue-growth-without-matching-dispatch-before-crc':'本地队列增长，分析边界前未观察到内容匹配的派发',
        'queue-outcome-not-established':'队列结果未证实',
    }
    pieces=['<section><h2>生产与取消输入的本地队列证据</h2>',
        '<p>覆盖已插桩的普通/全部取消、普通/批量购买及通用栈事件入队函数；这些检查之前的 UI 拒绝仍未覆盖。有 CRC 分歧时只使用首差之前的记录，否则使用已保留区间。只搜索本次入队之后同事件头和完整 payload 的派发；调度改帧或未使用字节变化可能无法匹配，多个候选不强行配对，单个候选也不证明唯一身份、网络送达或根因。改帧过程另见本地队列转移证据。</p>']
    for client in evidence:
        pieces.append('<h3>'+escape(client.get('client') or '未知客户端')+'</h3>')
        observations=client.get('observations',[])
        if not observations:
            pieces.append('<p>'+escape(client.get('absence_meaning','未保留队列结果'))+'</p>')
            continue
        pieces.append('<table><tr><th>帧 / 记录序号</th><th>处理器</th><th>观察结果</th><th>队列变化</th><th>匹配派发</th></tr>')
        for row in observations:
            delta=str(row.get('queue_count_before'))+' → '+str(row.get('queue_count_after'))
            dispatch=', '.join('#'+str(item.get('seq'))+' 帧 '+str(item.get('frame')) for item in row.get('matching_dispatches',[])) or '未观察到'
            if row.get('dispatch_match_count',0)>1: dispatch+='（多个候选，关联不唯一）'
            pieces.append('<tr><td>'+escape(str(row.get('frame')))+' / #'+escape(str(row.get('result_seq')))+
                '</td><td>'+escape(row.get('name') or '')+'</td><td>'+escape(labels.get(row.get('classification'),row.get('classification','未知')))+
                '</td><td>'+escape(delta)+'</td><td>'+escape(dispatch)+'</td></tr>')
        pieces.append('</table>')
        pieces.append(details(observations))
    pieces.append('</section>')
    return ''.join(pieces)


def render_report(result,sources):
    verdict={
        'execution-divergence-localized':'已定位记录中的执行分叉；根因尚未确认',
        'insufficient-evidence':'证据不足，不能确认根因',
        'no-shared-crc-difference-observed':'共同记录区间未观察到 CRC 差异；不代表没有 RE',
    }.get(result.get('verdict'),'无法判定')
    pieces=['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>RE 因果诊断报告</title><style>',
        'body{font:16px/1.7 system-ui,sans-serif;color:#223044;background:#f5f7fa;margin:0}',
        'main{max-width:1080px;margin:auto;padding:28px}h1,h2{line-height:1.35}',
        'section{background:white;padding:20px;margin:18px 0;border:1px solid #dce1e8;border-radius:8px}',
        '.status{border-left:5px solid #b97400}.muted{color:#526174}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f4f8;padding:14px}',
        'table{border-collapse:collapse;width:100%}th,td{text-align:left;border-bottom:1px solid #dce1e8;padding:8px;overflow-wrap:anywhere}',
        'summary{cursor:pointer}li{margin:5px 0}</style><main><h1>RE 因果诊断报告</h1>',
        '<section class="status"><h2>'+escape(verdict)+'</h2>',
        '<p>本工具区分状态差异、执行分叉与已确认根因。当前分析器不作根因确诊；必须继续验证上游写入、对象生命周期和可重复实验。</p></section>']
    first=result.get('first_observed_crc_difference')
    origins = [{'client': s['client_id'], 'origin': s['evidence_origin']}
               for s in sources if s.get('evidence_origin')]
    if origins:
        pieces.append('<section class="status"><h2>记录来源说明</h2>' +
                      '<ul>' + ''.join('<li>' + escape(o['client']) + '：' + escape(o['origin']) + '</li>'
                                       for o in origins) + '</ul></section>')
    if result.get('production_evidence'):
        pieces.append(production_section(result['production_evidence']))
    if result.get('production_write_evidence'):
        pieces.append(production_write_section(result['production_write_evidence']))
    if result.get('input_queue_evidence'):
        pieces.append(input_queue_section(result['input_queue_evidence']))
    transfers=result.get('input_queue_transfers',[])
    if any(r.get('observations') for r in transfers):
        pieces.append('<section><h2>本地出队与调度改帧证据</h2><p>记录 OutList 原始事件、计划帧或延迟与玩家号、改写后事件、DoList 目标槽及两侧计数。只有快照与环形指针转换均通过校验才标为已观察转移；目标队列满时单独显示。派发记录可额外核对实际队列槽，关联截止下一次已观察到的同槽转移写入；槽复用与未观察写入仍未排除。入队和派发关联是候选，不能证明唯一命令身份、网络发送、远端接收或根因。</p>'+details(transfers)+'</section>')
    if result.get('retention'):
        pieces.append('<section><h2>滚动保留范围与生产覆盖</h2><p>早期详细记录可能已轮换；开局与摘要另行保留。没有报告差异不代表未覆盖状态一致。</p>'+details(result['retention'])+'</section>')
    if result.get('summary_history'):
        pieces.append('<section><h2>较早 CRC 摘要对照</h2><p>摘要可以提示差异早于详细窗口，不能还原已经轮换的操作。</p>'+details(result['summary_history'])+'</section>')
    if result.get('difference_inventory'):
        inv=result['difference_inventory']
        pieces.append('<section><h2>已保留操作与生产差异索引</h2><p>发现 '+str(inv['total'])+' 项，展示 '+str(inv['shown'])+' 项，省略 '+str(inv['omitted'])+' 项。序号错位可能产生连续差异，未解析字节不同不等于有效参数不同。</p>'+details(inv)+'</section>')
    if result.get('semantic_coverage_warnings'):
        pieces.append('<section><h2>未解析操作：不能认为参数一致</h2>'+details(result['semantic_coverage_warnings'])+'</section>')
    pieces.append('<section><h2>对局与记录范围</h2><p>客户端：'+escape('、'.join(result.get('clients',[])))+'</p>')
    pieces.append('<p>'+('最早共同记录到 CRC 不同的帧：'+escape(first['frame']) if first else '没有得到可对齐的 CRC 分叉帧。')+'</p>')
    pieces.append('<p class="muted">“最早观察到”不是证明整个对局的最初原因；晚启动、遗漏记录、存读档和未覆盖路径会限制判断。</p>')
    pieces.append('<table><tr><th>来源目录</th><th>对局 / 玩家</th><th>记录状态</th></tr>')
    for source in sources:
        pieces.append('<tr><td>'+escape(source['path'])+'</td><td>'+escape(source['match_id'])+' / '+escape(source['client_id'])+'</td><td>'+escape(source['status'])+'</td></tr>')
    pieces.append('</table></section><section><h2>证据完整性</h2>')
    issues=result.get('coverage_issues',[])
    if issues:
        pieces.append('<p>下列缺口会降低结论可信度。原始检查代码保留供排查：</p><ul>'+''.join('<li>'+escape(x)+'</li>' for x in dict.fromkeys(issues))+'</ul>')
    else:
        pieces.append('<p>本次已有检查未发现记录完整性错误；这不证明所有影响模拟的状态已被采集。</p>')
    pieces.append('</section>')
    damage_origins=result.get('invalidation_damage_origins',[])
    association=result.get('association_evidence',[])
    assignments=result.get('association_assignment_origins',[])
    if any(a.get('links') for a in assignments):
        pieces.append('<section><h2>关联字段的上游赋值来源</h2><p>只关联先前已确认的本端写入；对象身份变化、销毁、后续写入及缺记录会阻止直接归因。匹配不证明中间没有其他未记录变化。</p>'+details(assignments)+'</section>')
    if any(a.get('pairs') or a.get('issues') for a in association):
        pieces.append('<section><h2>对象关联字段的清除条件与写入</h2><p>记录 +0x11C 字段的分支输入、实际写入及写后确认。字段业务含义仍待验证；本端地址不是跨端对象身份，未记录到清除不能证明关联从未存在。</p>'+details(association)+'</section>')
    if any(o.get('origins') for o in damage_origins):
        pieces.append('<section><h2>引用清理的受伤调用来源</h2><p>依据同线程函数入口和返回重建嵌套关系，不按相同帧推测因果。入口伤害不等于最终扣血量；未观察到父调用不代表不存在其他上游路径。</p>'+details(damage_origins)+'</section>')
    notifications=result.get('invalidation_contexts',[])
    if any(n.get('chains') or n.get('issues') for n in notifications):
        pieces.append('<section><h2>引用失效通知与目标清理</h2><p>通过显式调用上下文关联目标清理和随机数记录；重复通知不等于重复状态变化。当前只覆盖此前观察到的网络目标，不能据此排除其他通知或证明根因。</p>'+details(notifications)+'</section>')
    origins=result.get('object_identity_origins',[])
    if any(o.get('command_links') for o in origins):
        pieces.append('<section><h2>命令对象的身份来源</h2><p>按本端时间顺序关联最近一次已观察 ID 分配。匹配不证明对象从未销毁或地址未复用；找不到分配也不代表对象从未创建。</p>')
        for origin in origins:
            pieces.append('<h3>'+escape(origin.get('client'))+'</h3>'+details(origin))
        pieces.append('</section>')
    mission=result.get('mission_comparison')
    if mission and mission.get('status')!='not-observed':
        labels={'unresolved':'命令或采集覆盖不足，不能继续对齐',
            'observed-stages-equal':'已记录的调用阶段一致；未记录路径仍未知',
            'observed-divergence':'已发现同一命令下的候选执行差异；不等于根因'}
        pieces.append('<section><h2>网络命令到字段写入</h2><p>'+
            escape(labels.get(mission['status'],mission['status']))+'</p>')
        pieces.append('<p>只比较相同已解码命令上下文。对象 ID 尚缺生命周期证明；写入确认与函数返回分开记录，缺记录不当作分支证据。</p>')
        pieces.append(details(mission)+'</section>')
    queued_origins=result.get('queued_mission_origins',[])
    if any(item.get('writes') or item.get('consumers') or item.get('issues') for item in queued_origins):
        pieces.append('<section><h2>跨帧任务写入与消费</h2><p>将网络派发中的任务写入与之后的对象任务队列快照按本地对象 ID、虚表和值连接；只有确认写入且消费前值匹配才标为候选关联。当前只覆盖一个 +0xB4 写点和一个消费函数，尚不能排除其他写入或对象复用，因此不构成根因确诊。</p>'+details(queued_origins)+'</section>')
    baseline=result.get('rng_initial_boundary')
    if baseline:
        labels={
            'rng-state-different-at-first-observed-use':'第一次观察随机数使用时，完整随机状态已经不同。应追查更早的初始化、读档或状态写入。',
            'rng-state-equal-at-first-observed-use':'第一次观察时的随机状态一致，可继续检查随后调用路径和未解释写入；不代表整个游戏状态一致。',
            'rng-first-use-context-different':'各端第一次观察的调用上下文不同，不能把这两个快照当作相同执行位置。',
            'rng-initial-state-unavailable':'部分客户端缺少有效的首次随机状态快照。',
        }
        pieces.append('<section><h2>随机状态的追溯起点</h2><p>'+escape(labels.get(baseline['kind'],baseline['kind']))+'</p>')
        boundary=baseline.get('seed_input_boundary')
        if boundary:
            pieces.append('<p><strong>已追溯到随机初始化的输入差异：</strong>各端 seed 为 '+
                escape('、'.join(str(x) for x in boundary['seeds']))+
                '。根据匹配版本的机器指令离线重算，分别得到各端记录的完整 250 项状态表，且复制后与首次使用状态吻合。</p>')
            pieces.append('<p>因此这里已不只是发现状态表不同：初始化函数收到的种子已经不同，并足以解释初态差异。'
                '但种子为何不同仍需追查配置读取和上游写入；不能仅由此认定历史 RE 的根因，也未重放完整游戏。</p>')
        for client,origin in zip(result.get('clients',[]),baseline.get('initialization_origins',[])):
            if not origin: continue
            pieces.append('<h3>'+escape(client)+'：初始化来源</h3>')
            initializer=origin.get('initializer')
            if initializer:
                pieces.append('<p>已观察种子 '+escape(initializer['seed'])+'，调用来源 '+escape(location(initializer.get('caller')))+
                    '；初始化证据 #'+escape(initializer['before_seq'])+' / #'+escape(initializer['after_seq'])+'。</p>')
            if origin.get('copy_site'):
                pieces.append('<p>经 '+escape(location(origin['copy_site']))+' 整块复制到本局随机状态；源与写后状态'+
                    ('吻合' if origin.get('copy_confirmed') else '不吻合')+'。</p>')
                if not origin.get('initializer_matches_copy_source'):
                    pieces.append('<p>尚未建立初始化结果与该复制源内容的一致性；不能把上述种子直接归因于本次复制结果。</p>')
            if 'matches_first_use' in origin:
                pieces.append('<p>该次写后状态与首次使用快照'+('一致' if origin['matches_first_use'] else '不同，中间过程尚未解释')+'。地址关联尚未排除对象复用。</p>')
            model=origin.get('seed_expansion')
            if model:
                pieces.append('<p>独立重算初始化状态表：'+('250 项及状态头全部吻合。' if model['matches'] else
                    '与记录不吻合，应检查运行时修改、记录内容及模型适用性。')+'</p>')
        pieces.append('<p class="muted">快照不是原始种子，也不能还原采集之前的执行过程；同地址重置和并发修改仍需追查。</p>'+details(baseline)+'</section>')
    artifact=result.get('seed_artifact_evidence')
    if artifact:
        pieces.append('<section><h2>保留的开局配置</h2><table><tr><th>玩家</th><th>spawn.ini 中的 Seed</th><th>初始化实参</th><th>证据状态</th></tr>')
        for row in artifact['clients']:
            pieces.append('<tr><td>'+escape(row['client'])+'</td><td>'+escape(row.get('settings_seed','未取得'))+
                '</td><td>'+escape(row['observed_initializer_seed'])+'</td><td>'+escape(row['status'])+'</td></tr>')
        pieces.append('</table><p>已核对文件哈希、读取稳定性及修改时间；事后保留的配置即使数值吻合，也不能单独证明游戏当时读取了这些字节。</p>'+details(artifact)+'</section>')
    for key,title in TITLES.items():
        finding=result.get(key)
        if not finding: continue
        pieces.append('<section><h2>'+title+'</h2><p>观察类型：'+escape(finding['kind'])+'</p>')
        if key=='factory_boundary':
            pieces.append('<p>先确认各端遍历的是同一候选对象，再比较筛选输入。筛选结果来自已验证指令的预测；尚未覆盖全部工厂选择条件。</p>')
            for client,write in zip(result.get('clients',[]),finding.get('preceding_writes',[])):
                if not write: continue
                pieces.append('<h3>'+escape(client)+'：电力字段的上游记录</h3>')
                if write.get('status')!='last-observed-write':
                    pieces.append('<p>未找到此前已确认的写入；不代表从未写入。</p>')
                    continue
                pieces.append('<ol><li>调用来源：'+escape(location(write.get('caller')))+'</li>')
                pieces.append('<li>写入函数：'+escape(write['writer'])+'；位置 '+escape(location(write['site']))+'</li>')
                pieces.append('<li>字段：旧值 '+escape(write['old_value'])+' → 写后确认值 '+escape(write['confirmed_value'])+
                    '（证据 #'+escape(write['write_before_seq'])+' / #'+escape(write['write_after_seq'])+'）</li>')
                pieces.append('<li>后续筛选读到 '+escape(write['consumer_value'])+'；'+('与该次确认值吻合' if write['matches_consumer'] else '与该次确认值不符，中间仍有未解释变化')+'</li></ol>')
                if write.get('entry_guard'):
                    pieces.append('<p>入口条件：'+escape(write['entry_guard']['predicate'])+'；按入口快照预测'+('允许' if write['entry_guard']['predicted_permits_write'] else '阻止')+'写入。</p>')
                pieces.append('<p class="muted">以上按本机地址、候选 ID 和虚表关联。未排除对象复用、未观察写入或运行时补丁，不能据此直接认定根因。</p>')
        pieces.append(details(finding)+'</section>')
    if any(item.get('enabled') for item in result.get('damage_evidence', [])):
        pieces.append('<section><h2>伤害调用链</h2><p>以下记录位于首次 CRC 差异之前，可查看建筑与飞机受伤的嵌套关系、入口血量、伤害参数、返回结果及关联随机数。它们尚不能证明 AOE 是原因；原始指针只能在本端关联，未建立跨端对象身份。</p>')
        for item in result['damage_evidence']:
            pieces.append('<h3>'+escape(str(item['client']))+'</h3><p>观察到 '+str(item['observed_entries'])+' 次入口；展示最近 '+str(len(item['recent_calls']))+' 次，省略 '+str(item['omitted_entries'])+' 次。</p>'+details(item['recent_calls']))
        pieces.append('</section>')
    if result.get('observations'):
        pieces.append('<section><h2>随机数执行分叉</h2><p>调用来源、输入状态或调用数量不同会改变后续随机序列；需要继续追分叉前的指令和状态写入。</p>'+details(result['observations'])+'</section>')
    continuity=[x for x in result.get('random_state_continuity',[]) if x.get('findings')]
    if continuity:
        pieces.append('<section><h2>未解释的随机状态变化</h2><p>可能存在重置、未覆盖写入、并发访问或采集问题，当前不指定原因。</p>'+details(continuity)+'</section>')
    pieces.append('<section><h2>下一步验证</h2><ol><li>补齐同一对局所有玩家的同版本记录，并排除丢日志、晚采集和存读档纪元混合。</li><li>从报告中的模块与偏移解析调用函数，追查不同输入的首次写入与触发条件。</li><li>在受控复现中验证改变该条件是否消除分叉；不能把压制 RE 弹窗当作修复。</li></ol>')
    pieces.append(details(result.get('next_steps',[]))+'</section>')
    pieces.append('<section><h2>完整机器可读结果与来源哈希</h2>'+details({'analysis':result,'sources':sources})+'</section></main></html>')
    return ''.join(pieces)


def file_hash(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''): digest.update(block)
    return digest.hexdigest()


def analyze_to_report(paths,output):
    paths=[Path(p).resolve() for p in paths]
    if len(paths)<2 or len(set(paths))!=len(paths):
        raise ValueError('请选择至少两个不同玩家的记录目录。')
    output=Path(output).resolve()
    if output.exists(): raise FileExistsError('报告目录已存在，请使用新目录：'+str(output))
    sources=[]
    for path in paths:
        manifest_hash=file_hash(path/'manifest.json')
        meta=json.loads((path/'manifest.json').read_text(encoding='utf-8'))
        sources.append(dict(path=str(path),match_id=meta.get('match_id'),client_id=meta.get('client_id'),
            status=meta.get('status'),manifest_sha256=manifest_hash,
            events_sha256=file_hash(path/'events.jsonl'), evidence_origin=meta.get('evidence_origin')))
    result=analyze(paths)
    # Detect a capture still changing while analysis is running; do not publish a
    # report whose source fingerprints describe a different byte stream.
    for path,source in zip(paths,sources):
        if source['manifest_sha256']!=file_hash(path/'manifest.json') or source['events_sha256']!=file_hash(path/'events.jsonl'):
            raise RuntimeError('分析期间记录文件发生变化，请停止采集后重试：'+str(path))
    document=render_report(result,sources)
    output.mkdir(parents=True,exist_ok=False)
    (output/'analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (output/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (output/'report.html').write_text(document,encoding='utf-8')
    return dict(verdict=result['verdict'],root_cause_confirmed=False,report=str(output/'report.html'),
                analysis=str(output/'analysis.json'),sources=str(output/'sources.json'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clients',nargs='+',type=Path)
    parser.add_argument('--output',required=True,type=Path,help='新报告目录')
    args=parser.parse_args()
    try: print(json.dumps(analyze_to_report(args.clients,args.output),ensure_ascii=False))
    except (OSError,ValueError,KeyError,TypeError,RuntimeError) as exc:
        parser.exit(2,'诊断失败：'+str(exc)+'\n')


if __name__=='__main__': main()
