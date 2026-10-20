from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/failure-evidence-intake-acceptance-v1.json';assert not DEST.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='6584519009ab5b22b1cacf29811792ca832e93cd'
candidate=obj('research/failure-evidence-candidate-static-v2.json')
assert candidate['passed'] and sha(raw(candidate['file']))==candidate['sha256']
assert candidate['headings']==[1,8,34] and candidate['math']==27
assert sha(raw('research/failure-evidence-intake-v1/candidate-first-draft.md'))==obj('research/failure-evidence-candidate-static-v1.json')['sha256']
assert not (ROOT/'docs/zh-cn/course/17-independent-research/learning-from-failed-experiments.md').exists()
base='labs/119-failure-evidence';commands=obj(base+'/results/reference-v1/commands.json')
assert len(commands)==3 and all(x['passed'] for x in commands) and commands[-1]['original_unchanged']
assert b'Ran 8 tests' in raw(base+'/results/reference-v1/tests.stderr')
for item in obj(base+'/results/reference-v1/before-execution-sources.json'):
    assert sha(raw(item['path']))==item['sha256'] and len(raw(item['path']))==item['bytes']
report=obj(base+'/results/reference-v1/execution/report.json')
assert len(report['cases'])==5 and not report['observations_collected'] and not report['model_executed'] and not report['archived_experiments_rerun']
assert [x['quadrant'] for x in report['cases']]==['undetermined','equivalent_not_nonzero','nonzero_and_equivalent','nonzero_not_equivalent','nonzero_not_equivalent']
assert raw(base+'/normal-scenarios-v1.json')==raw(base+'/results/reference-v1/execution/input.json')
assert raw(base+'/interpret_v1.py')==raw(base+'/results/reference-v1/execution/interpret_v1.py')
for name,key in [('normal-scenarios-v1.json','input_sha256'),('interpret_v1.py','script_sha256')]:assert sha(raw(base+'/'+name))==report['sources'][key]
bindings=obj('research/failure-evidence-intake-v1/archive-source-bindings.json')
for x in bindings:assert sha(raw(x['path']))==x['sha256'] and len(raw(x['path']))==x['bytes']
cases=obj(base+'/archived-cases-v1.json')['cases'];assert len(cases)==3
original=obj('labs/117-replication-target/results/reference-v1/execution/report.json')
for row in cases[2]['observed']:
    value=original
    for key in row['pointer'].strip('/').split('/'):value=value[int(key)] if isinstance(value,list) else value[key]
    assert value['comparison']['passed']==row['passed'] and value['comparison']['max_abs_error']==row['max_abs_error']
manifest=obj('research/manifests/failure-evidence-sources-v1.json')
assert sha(raw(manifest['pdf']['path']))==manifest['pdf']['sha256']
for page in manifest['pages']:
    for key in ['text','image']:
        x=page[key];assert sha(raw(x['path']))==x['sha256']
adopted=obj('research/manifests/failure-evidence-adopted-v1.json')
for x in [adopted['documentation']]+adopted['reading_text']+adopted['reused_pineau']+adopted['viewed_images']:
    assert sha(raw(x['path']))==x['sha256'] and len(raw(x['path']))==x['bytes']
marker='下方保留历史迁移记录。'.encode();tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
def prepend(p,s):
    b=raw(p);i=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:i]+b'\n'+s.encode('utf-8')+b[i:])
prepend('HANDOFF.md','''> **最新续作定位（1705完整候选与Lab119）**：2026-10-20，Goal active，父65845190。1705“实验没有达到预期，下一步查什么”八节34小节/27公式4显示/六题四来源，完整作者复读后33401B/SHA 099ddfe5c9fa0ab447a69151c4b943aaf5661769550bbc7415e0b5e9b5d483e3，c18c55严格静态v2通过；初稿/v1保留。正式仍254内容+7导航，未挂1705占位页。
>
> **真实证据与边界**：4c8095绑定三项旧PPO路径/DPO身份/LoRA弱检查记录及六原件SHA，只读存档、不重跑模型。Lab119五组已知s正态情形是作者假设，不是实测；5b55f1冻结源后八检查、一次条件算术CLI、一次已有目录拒绝通过，3ff8b1核完整输出。TOST与零差异四逻辑组合及负方向、临界精度保护有明确条件，不推成通用统计器或根因裁决。
>
> **来源与复读**：Lakens2017大学出版库PDF新取306844B，物理2—4/6—7页文字、3/4/6页图实际读；整篇部分阅读，相关/Meta记号疑点不采用、不扩全篇勘误。PMC浏览器检查未处理；Pineau旧p7/10文字及Python NormalDist定义定点采用。没有新全文论文/Datawhale信用。687ff1/32e80c/453bd4完整作者复读，推导改精确分位符号、近似小数只阅读，代码/旧结果不改。
>
> **直接下一步**：三存档证据互动、五假设情形的95/90区间对照互动，正式1705/Lab119七节读者页与原创包/关联/目录，再生产站验收，随后1706。旧Lab119矩阵不再列首次任务。1706—1710/三项目/家族/原文/Datawhale/全书最终验收与完整公开范围保持。
>
> **保留收束项与运行**：上轮Inter预加载累计7条提示与原false报告保留，全站性能审校再核；两段B完整音频已用户听核不重复问，短窗/词时间/TTS再分发另核。本轮无主站build/browser、依赖安装、新代理、权重/模型训练/GPU/费用/公开站，所有命令终止无待poll。上一轮本轮progress，持续私有同步；首LF前缀/历史12558B、课程前缀、日志追加，旧1607不改。
>

''')
prepend('research/curriculum-independent-research.md','''> **1705候选与Lab119进展**：2026-10-20，父65845190。完整八节/六题候选已作者复读；三真实历史记录分层解释，五作者正态假设与TOST/零差异算术通过八项检查和一次CLI，原件与来源范围保留，正式254+7。按reading/failure-evidence-intake-v1.md接两互动/正式1705与Lab119/下载/站点验收，再1706；不重跑旧模型，不把条件算术或模板当实测。其余整书范围保持。

''')
log='''\n## 2026-10-20 — 1705失败解释候选与Lab119\n\n父65845190，上一轮progress、本轮progress。db68bd核干净树/断点与AGENTS，f6f84d排重1405/1701范围；987b35读DPO/PPO原失败笔记，8eaee8核身份回归和旧checkpoint存在而不加载，eb39fc定点读旧/新identity函数。4c8095六源SHA与三存档案例分离观察/作者解释/下一检查，旧Lab117四敏感性观察直接从原报告提取，未执行旧实验。\n\nLakens2017大学公开出版库9页原件27edff取得，PMC只返回浏览器检查未处理；首次pypdf layout空格/控制符多且输出截断，保留原件并用另存reading文本阅读。304b7b/a87e5b/eb39fc实际读物理2/3/4/6/7文字、3/4/6图；原文相关/Meta公式方向疑点不采用，整篇仍部分阅读。cbb57e读Pineau旧p7/10，Python官方NormalDist/cdf/inv_cdf定义定点采用，无新全文论文或Datawhale信用。资料定位中一次通配路径与一个猜测旧文件名读取失败，改用固定文件及rg枚举，不冒称那些失败读取完成了审阅。\n\nLab119冻结作者五情形/源码及存档摘录，5b55f1八标准库检查、一次CLI、一次已有目录拒绝通过，旧文件不变。3ff8b1完整读输出；0/.2未定、0/.05等效未非零、.1/.03非零且等效、±.4/.05非零不等效但方向相反。全部条件于给定正态/已知s/预定边界和停止，不是模型数据或通用统计裁决；原始输入/脚本/SHA/环境保留。无抽样/模型训练/GPU运行。\n\nd3daed冻结首稿33232B/a8387de6与静态v1；687ff1/32e80c/453bd4完整作者复读八节34小节六解答及README。将推导舍入临界数改精确分位符号，c18c55读回并静态v2通过33401B/099ddfe5、27公式4显示四来源。原代码/结果不变，不重跑矩阵。新增未填失败笔记，保留执行/测量/精度/条件的不同层次。\n\n直接三案例/五假设区间互动、正式1705/Lab119/原创包/站点检查，再1706；正式254+7无占位，本轮无主站build/browser、新依赖/代理、权重/训练/GPU/云费用/公开站，所有命令终止无待poll。字体preload七条原件与全站性能复查待项保持；B两完整音频用户已核不重复问，短窗/词时间/TTS再分发另核。全书其余与最终公开不缩，Goal active、持续私有commit/push；历史12558B、课程前缀、日志追加、旧1607不改。\n'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf-8'))
assert raw('HANDOFF.md').split(marker,1)[1]==tail
for p in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+p],cwd=ROOT);assert raw(p).endswith(old[old.index(b'\n')+1:])
assert raw('research/implementation-log.md').startswith(subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT))
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv','docs/')) for p in files)
receipt={'parent':parent,'scope':'1705 complete candidate, three archived cases and conditional normal arithmetic; formal site pending',
    'previous_turn':'progress','current_turn':'progress','goal_status':'active','candidate':candidate,
    'author_review':['687ff1','32e80c','453bd4','c18c55'],'independent_review':False,
    'lab_commands':base+'/results/reference-v1/commands.json','archive_sources':'research/failure-evidence-intake-v1/archive-source-bindings.json',
    'actual_new_execution':'8 standard-library checks, one conditional arithmetic CLI, one output refusal; no old-model rerun',
    'formal_content':254,'navigation':7,'pending_handles':[],'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
    'next':'two bounded evidence/interval widgets, formal1705/Lab119/package/site checks, then1706 and full remaining goal',
    'pending_carryover':['Inter preload timing at whole-site audit','B short-window/word alignment if adopted','TTS redistribution audit'],
    'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
DEST.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files_before_receipt':len(files),'candidate_bytes':candidate['bytes'],'formal_content':254,'goal':'active'}))
