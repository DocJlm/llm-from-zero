"""Reconcile the earlier explicit picture reviews with their source references.

Keep the original corpus status and its denominator intact. No network fetch.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from hashlib import sha1, sha256
import json
import posixpath
import re
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AUDIT = 'systems-corpus-media-audit.jsonl'
# The numeric keys in the handwritten notes below are for this exact input order only.
FROZEN = 'e6d1f0bbe43fbe95dd2b578be8451600697a249cbff9c0dd50c0d398e085b254'
REVIEWED_AGAIN = {0,1,2,31,32,49,50,66,67}
SAME_BYTES = {53:31,71:66,72:67}
CATEGORIES = dict(i='teaching_dependency_interface', d='teaching_dependency_diagram',
                  t='teaching_dependency_table', c='teaching_dependency_chart',
                  f='teaching_dependency_equation', l='teaching_dependency_log_or_code',
                  s='teaching_dependency_example', u='duplicate_resource',
                  a='auxiliary_illustration')
NOTES = """
0 i 模型列表和向量模型分开指定。红框压住第 20 行，不能从注释估算整套服务所需显存。
1 i 第 191 行把上一幅列表里的名称映射到本地目录。第 192 行受红框遮挡，目录是否存在也要另查。
2 i 文字指向本地服务入口，图中弹窗示例遮住实例详情。只能说明交互顺序，不能把前景当成连接已成功的日志。
3 d 架构图把常驻的共享专家和按输入选出的子集分开。相邻概述笼统提到编解码，具体层结构要回模型定义核实。
4 d 这幅示例画 16 选 1，和另一张总览的 64 选 8 不能合并成一套参数。
5 t 文中强调视觉数据提早加入，表中另有文本推理一列中期略高。比较时须同时固定训练预算和指标。
6 t 联合训练的说明旁列三项变化。仅凭三个终点分数无法把变化归给某一类样本。
7 d 两轮分工图解释编排者怎样收回结果，示意任务数不能当作并发实测。
8 c 两条训练曲线同向变化，仍缺只调整并行度的对照。
9 t 各阶段有不同长度和冻结策略。联合训练的 token 总量不能填进每个阶段。
10 t 总分小幅变动时，单项有升有降。评价节省生成量也要保留各任务的变化。
11 f 公式中比值裁剪与对数比惩罚是两项。即便裁剪部分不再变化，也要另算惩罚项的梯度。
12 f 先判断轮到哪个阶段，再把组正确率和长度分别代入。单条回答长不能直接推出没奖励。
13 f 分位数只取答对的样本。若这组都错，长度集合为空，须说明实现会走哪个分支。
14 l 启动计时和监听地址只定位到服务就绪，尚未测到读者第一次收到内容的时间。
15 l 同屏有成功请求和找不到指定模型的请求，分段吞吐不能替代按状态分类的成功率。
16 l 进度条完成 64 个分片，正文把它列为读取阶段，与后面的进程就绪分开计。
17 l 多个进程的加载时长有差异。选择其中一行不能代表全部进程最后一次就绪。
18 l 占用读数旁的利用率为零。不能从占用总数倒推出缓存中的有效内容。
19 l 模型信息和对话请求各有返回码。二者都不能单独证明回答符合任务要求。
20 t 同一行里既有图文问答又有界面任务。逐列对齐后再判断哪些对手在哪一列领先。
21 t 表中两个屏幕定位任务的难度和得分差得很远。正文的总括描述不宜跨任务套用。
22 t 对比思考与普通版本时，保留 full 和 mini 各自的划分，不能把数字拼成同一份测试。
23 d 从可变分辨率编码，经投影再送入解码器。路由专家属于后一段，不能据图给视觉端分配同一套专家。
24 t 预训练阶段图将视觉、联合和长文本阶段串起。单独编码器的训练量与全模型联合量要分别列。
25 t 文中讲扩窗，表中最长一档文本和视频均有未命中。支持的最大长度不能代替定位成功率。
26 t 数据表按阶段区分序列长度。把最后一行窗口当成所有预训练样本的长度会高估预算。
27 t 系列表要区分激活量、模型总量和预告状态。相同激活量不能推出权重占用相同。
28 c 定位实验中有未命中的格子。文本长度与视频时长各自作轴，不能混成一个准确率。
29 d 共享分支和被选中的分支汇合。图中专家数只用于对应的结构例。
30 d 先按难度划分再进入不同训练环节，中难样本还有回流。步骤图不能证明每阶段收益。
31 s 998.jpg 的输入以 Yang–Mills 形式开头，尾端有两个带 a 上标的 F。与另一课的 06-9 文件相同。
32 s 渲染仍是双 F 公式，前文贴出的微调输出却是三项含 Φ 的式子。不能按同一条预测验收。
33 d 从整层到局部注意力的放大图解释归一化与旋转的位置。画出的层数只用于示意。
34 d 两路线性变换后逐元素相乘，要和跨专家加权求和区分。
35 d 代码旁的图把打分、筛选和合并画成三步。候选总量和实际选中的专家数分开数。
36 l 日志默认采样值与教程建议值有差别，复现应写明请求具体传入了什么。
37 l 各卡总量和各进程占用分列。空闲时的常驻量不能外推满载峰值。
38 c 多个独立基准并列展示，旁文的总体评价应拆成各项对比并核对应评测协议。
39 c 三轮只显示三个优化步，终点降低不足以判断泛化，更不能把轮数当样本数。
40 l 权重分片完成、进程监听和实际调用在不同阶段。启动图保留了警告，不能据此断言已通过请求测试。
41 l 输入长度与生成上限恰好加到窗口上限。允许生成的长度不能当本次实际返回量。
42 l 正文的 vLLM 与仓库文件名 vllm 大小写不同。图中权重占用和图捕获警告也不能合成性能测量。
43 l 看到一次分片加载及英文回答，仍缺对多条输入和停止条件的比较。
44 c 图中运行尚未结束，末点轮次也没有到下一整数。低训练损失不能替代留出样本评测。
45 l 同一训练中途截图在 Markdown 和 Notebook 都引用了。当前进度只能说明已经开始，不能计两次实验。
46 c 正文写梯度范数上升，旧看图记录的首尾却是下降且中间波动。判断过拟合还要看验证数据。
47 s 四组英文描述用来观察回答风格。要比较内容忠实度还需逐项检查可见对象与关系。
48 s 前一幅的双 F 公式在渲染中可辨，横向滚动框没有给出整行源码。匹配可见符号不能代替字符串全等。
49 s 997.jpg 开头可见 trires。第一组字母需要独立核对，不能只关注后面的三个分量。
50 s 输出图与文字开头都是 tries，和上幅相比少了一个 r。即使能排成公式也有字符差异。
51 c 图中选中的是 2B 的一条运行，旁栏还有其他规模。只比较当前曲线，不能代替跨运行的评估。
52 s 四组预测把图片和长文本排在一起。验证完全一致需要逐对比对，后文放大图显示有例外。
53 s 该输入与 MiniCPM 的 04-12 字节相同，比较两课时按一个样本计，分别查各自输出。
54 l 程序写的是固定三局。平局是否耗掉一次机会可以从循环看出，要另查最后的胜负规则。
55 l 终端只显示一局平局和第二次输入。不能由此断言三局结束后的分支也已跑通。
56 l 进度条和训练器汇总各有计时，分别保留读数。是否包含准备阶段需另查。
57 c 训练损失波动和梯度范数上升可同时出现。学习率降到零也不说明任务质量。
58 d 多轮图只把指定输入和输出带到下轮。拼接历史的办法不证明模型训练时用了同一种机制。
59 i 这次回答的计数可直接逐字核对。提到查询并不能证明发生了工具调用。
60 i 同一单词在另一个页面得到不同答案。只用一道题无法估计两种方法的总体正确率。
61 c 训练曲线缺少同批次验证损失，无法从梯度范数走势推出适用所有任务的轮数上限。
62 c 几种规模放在同一图。训练损失的相对大小还需配合分词、数据顺序和预算解释。
63 i 图里能核对设备数量与型号。批量、累积和耗时由旁文给出，应保留不同来源。
64 l 第一张图中有显存占用但利用率为零。单一时刻不能确定整次训练所需容量。
65 l 第二张卡在另一时间点测得，和上图的利用率不同。不是在同一训练步做的精度对照。
66 u 35B-A3B 教程中的启动图与 8B 教程相同，画面里没有可独立确认权重身份的字段。
67 u 两篇教程共用吞吐图，连采样时刻和警告都相同。不能据此给两个模型各记一组测试。
68 i 服务和管理接口分开写。表中只显示配置，未给出请求结果。
69 i 后端、设备列表和长度上限属于同一配置，不能把上限当作当前批次已经处理的位置。
70 i 单轮预填预算、并发上限与最大迭代数有不同单位。不能把三个上限同时当成实际负载。
71 l 末尾能读到服务就绪。该日志也被另一篇教程引用，画面能核进程但不能验权重。
72 l 活跃请求的区间还包含 4.0，结束时运行数为零的区间也有正吞吐。截图不能给出每个请求的生成时长。
73 l 就绪前两次请求的状态和后续启动状态分别记。启动成功不保证每一种请求方法都可用。
74 l 回复中的思考文字与单独的推理字段分开检查。字段为空不代表正文中没有这段文字。
75 l 此图第一次出现于注释，第二次才是图片标签。量化、输入长度与输出数都和对照不同。
76 l CPU 输出数远少于相邻 MLX 图。进程内存和另一图给出的峰值也需要统一定义后才能比较。
77 a 几何证明图按解析、求解和翻译组织。一个示例目标相遇不证明所有输入都正确。目录树中的文件名另记。
""".strip().splitlines()


def digest(raw):
    return sha256(raw).hexdigest()


@lru_cache(None)
def rows(name):
    return [json.loads(s) for s in (HERE/name).read_text('utf-8-sig').splitlines() if s.strip()]


def key(row):
    return row['repository'], row['path']


def file(row):
    return ROOT/'.references'/row['repository']/row['path']


def verify(row):
    b = file(row).read_bytes()
    assert len(b) == row['bytes'] and digest(b) == row['sha256'], key(row)
    assert sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() == row['blob_sha']
    return b


def locate(i, row, src):
    b = verify(src)
    name = posixpath.basename(row['path'])
    assert row['commit'] == src['commit']
    hits = []
    for number, line in enumerate(b.decode('utf-8-sig').splitlines(),1):
        if name.lower() not in unquote(line).lower():
            continue
        if i==77 and number==50:
            assert '|--architecture.png' in line
            hits.append(dict(line=number,kind='directory_listing'))
            continue
        m = re.search(r'!\[.*?\]\(([^)]+)\)|<img .*?src="([^"]+)"',line)
        assert m, (i,line)
        literal = unquote(m.group(1) or m.group(2))
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(src['path']),literal))
        assert resolved.lower()==row['path'].lower()
        kind = 'markdown_image' if m.group(1) else 'html_image'
        if '<!--' in line:
            assert '-->' in line
            kind = 'comment'
        if resolved != row['path']:
            assert i==42 and resolved.endswith('Qwen1.5-vLLM.png')
            kind = 'case_mismatch'
        hit = dict(line=number,kind=kind,literal=literal)
        if src['path'].endswith('.ipynb'):
            cells = json.loads(b)['cells']
            found = [(c,j) for c,cell in enumerate(cells) for j,t in enumerate(cell['source'])
                     if name in t]
            assert found==[(12,2)] and cells[12]['cell_type']=='markdown'
            hit.update(cell_zero_based=12,cell_line=3)
        hits.append(hit)
    assert sum(m['kind'] not in ('comment','directory_listing') for m in hits)==1
    return dict(path=src['path'],sha256=src['sha256'],references=hits)


def record(i, row, raw, index):
    serial, cat, note = NOTES[i].split(' ',2)
    assert int(serial)==i
    assert key(row)==key(raw) and raw['commit']==row['commit']
    assert raw['status']==row['reading_status'] and raw['read_scope']==row['read_scope']
    assert all(raw[field] for field in ('knowledge_points','writing_observations','technical_caveats'))
    sources = [s['path'] for s in row.get('source_references',[])]
    if i==42:
        assert not sources and row['path'].endswith('/Qwen1.5-vllm.png')
        sources = ['models/Qwen1.5/07-Qwen1.5-7B-Chat vLLM 推理部署调用.md']
    anchors = [locate(i,row,index[row['repository'],p]) for p in sources]
    assert len(anchors)==(2 if i==45 else 1)
    line = next(x['line'] for x in anchors[0]['references'] if x['kind'] not in ('comment','directory_listing'))
    result = dict(repository=row['repository'],commit=row['commit'],path=row['path'],
                  sha256=row['sha256'],category=CATEGORIES[cat],source=sources[0],source_lines=[line,line],
                  references=anchors,context_scope='对照原图记录、文件身份、引用行与局部旁文。沿用原视觉范围。',
                  original_ledger=row['ledger'],original_line=row['ledger_line'],
                  visual_review='revisited_visible_regions' if i in REVIEWED_AGAIN else 'prior_scope_only',
                  prior_status=raw['status'],needs_playback=False,classification_evidence=[note])
    return result


def main():
    assert __debug__ and digest((HERE/AUDIT).read_bytes())==FROZEN
    media = rows(AUDIT)
    index = {key(r):r for r in rows('systems-corpus-coverage-audit.jsonl')}
    previous = [r for j in range(186,221) for r in rows(f'systems-media-context-batch{j}.jsonl')]
    old = {key(r) for r in previous}
    assert len(old)==len(previous)==395
    known = [m for m in media if m['reading_status']!='unrecorded']
    pending = [m for m in media if m['reading_status']=='unrecorded']
    assert len(media)==len(set(map(key,media)))==2579 and len(known)==473
    assert old.issubset(set(map(key,known)))
    for r in previous:
        assert r['commit']==index[key(r)]['commit'] and r['classification_evidence']
    groups = defaultdict(list)
    for row in known:
        verify(row)
        groups[row['blob_sha']].append(row)
    new = [r for r in known if key(r) not in old]
    assert len(new)==len(NOTES)==78
    out = [record(i,r,rows(r['ledger'])[r['ledger_line']-1],index) for i,r in enumerate(new)]
    pairs = [(i,j) for i,m in enumerate(new) for j,n in enumerate(new[:i]) if m['sha256']==n['sha256']]
    assert pairs==list(SAME_BYTES.items())
    for i,j in pairs:
        assert file(new[i]).read_bytes()==file(new[j]).read_bytes()
        out[i]['identical_to']=new[j]['path']
        out[i]['visual_review']='same_bytes_as_revisited'
    occurrences = Counter(p['kind'] for r in out for src in r['references'] for p in src['references'])
    assert sum(occurrences.values())==81 and occurrences['case_mismatch']==1
    # Pending paths are compared by pinned Git object identity only. Do not mark them read.
    positions = {key(m):j for j,m in enumerate(media,1)}
    repeat = []
    queue = defaultdict(list)
    for r in pending:
        blob = r['blob_sha']
        direct = any(s['record_kind']=='independent_article' for s in r.get('source_references',[]))
        if blob in groups:
            matched = groups[blob]
            assert all(r['bytes']==x['bytes'] for x in matched)
            repeat.append(dict(pending=positions[key(r)],path=r['path'],repository=r['repository'],
                               known=[positions[key(m)] for m in matched],blob=blob))
        else:
            queue[blob].append((positions[key(r)],direct))
    assert len(groups)==454 and len(repeat)==9 and len(queue)==1786
    # The first integer in each list is the source row to try first, not evidence of review.
    planned = {'article':[], 'other':[]}
    for entries in queue.values():
        entries.sort(key=lambda z:(not z[1],z[0]))
        section = 'article' if entries[0][1] else 'other'
        planned[section].append([n for n,d in entries])
    assert sorted([k for v in planned.values() for g in v for k in g]+[r['pending'] for r in repeat])==[
        positions[key(r)] for r in pending]
    checks = Counter(r['visual_review'] for r in out)
    audit = dict(input=AUDIT,input_sha256=FROZEN,rows_are_one_based=True,
                 previous=len(previous),added_contexts=len(out),original_reading_counts=Counter(
                     r['reading_status'] for r in new),image_checks=checks,occurrences=occurrences,
                 files_with_references=len({(r['repository'],a['path']) for r in out for a in r['references']}),
                 reviewed_paths=len(known),reviewed_blobs=len(groups),unrecorded=len(pending),
                 unrecorded_per_repo=Counter(r['repository'] for r in pending),matching_blobs=repeat,
                 groups_by_role={k:len(v) for k,v in planned.items()},
                 unrecorded_grouped_by_blob=planned,
                 scope='File identity and explicit context only. No new full article or playback claims.')
    (HERE/'systems-media-context-batch221.jsonl').write_text(
        ''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in out),encoding='utf8',newline='\n')
    (HERE/'systems-media-map-20261213.json').write_text(
        json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print({k:v for k,v in audit.items() if k not in ('matching_blobs','unrecorded_grouped_by_blob')})


if __name__=='__main__':
    main()
