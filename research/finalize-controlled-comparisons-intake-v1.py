from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/controlled-comparisons-intake-acceptance-v1.json'
assert not DEST.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='2eb94c84677dfbcdfea3ef22e15fa7e2a3a1ea23'
candidate=obj('research/controlled-comparisons-candidate-static-v2.json')
assert candidate['passed'] and sha(raw(candidate['file']))==candidate['sha256']
assert candidate['headings']==[1,8,33] and candidate['math']==30
assert sha(raw('research/controlled-comparisons-intake-v1/candidate-first-draft.md'))==obj('research/controlled-comparisons-candidate-static-v1.json')['sha256']
assert not (ROOT/'docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md').exists()
base='labs/118-controlled-comparisons'
commands=obj(base+'/results/reference-v1/commands.json')
assert len(commands)==3 and all(x['passed'] for x in commands) and commands[-1]['original_unchanged']
assert b'Ran 8 tests' in raw(base+'/results/reference-v1/tests.stderr')
for item in obj(base+'/results/reference-v1/before-execution-sources.json'):
    assert sha(raw(item['path']))==item['sha256'] and len(raw(item['path']))==item['bytes']
report=obj(base+'/results/reference-v1/execution/report.json')
assert report['question']['contrasts']['interaction_difference_of_differences']=='1/8'
assert report['parent']['contrasts']['interaction_difference_of_differences']=='1/12'
assert not report['model_executed'] and not report['training_executed'] and report['confidence_interval'] is None
assert not report['rng']['shared_next_stream_equal'] and report['rng']['separate_next_stream_equal']
assert raw(base+'/author-table-v1.json')==raw(base+'/results/reference-v1/execution/input.json')
assert raw(base+'/compare_v1.py')==raw(base+'/results/reference-v1/execution/compare_v1.py')
assert sha(raw(base+'/author-table-v1.json'))==report['source']['input_sha256']
assert sha(raw(base+'/compare_v1.py'))==report['source']['script_sha256']
plan=obj(base+'/study-design-v1.json')
assert plan['status']=='design_only_not_executed' and all(x['status']=='not_executed' for x in plan['controls'])
manifest=obj('research/manifests/controlled-comparisons-sources-v1.json')
for item in manifest['web_documents']+manifest['reused_files']:
    assert sha(raw(item['path']))==item['sha256'] and len(raw(item['path']))==item['bytes']
assert manifest['reused_files'][0]['sha256']=='7befbc13cc306daa9fa7dbff71b2c3da1aca245a22c7ebc1c7def28593ae857f'
marker='下方保留历史迁移记录。'.encode()
tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
def prepend(p,s):
    b=raw(p);i=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:i]+b'\n'+s.encode('utf-8')+b[i:])
prepend('HANDOFF.md','''> **最新续作定位（1704完整候选与Lab118已落盘）**：2026-10-20，Goal active，父2eb94c84。1704“怎样把对照、消融和随机性放进同一项研究”八节33小节/30公式7显示/六题五来源，作者完整复读并补目标题分布和固定预训练起点边界后36260B/SHA 55261a9f00fc4e124aca906ce180d14aceb15add51c12af2d2125c448ddbf487。c3c463严格静态v2通过，初稿/v1保留；正式仍252内容+7导航，没有1704占位页。
>
> **真实执行边界**：341cae冻结源后八项检查、一次CPU标准库CLI、一次已有目录拒绝通过；6e81fe核完整输出。作者八题四格题等权I=1/8、父材料等权I=1/12；共用随机状态前段多取一次使后段变化，按用途分开实例后后段相同。不声称统计独立。真实模型study-design仍未执行，对照/12次训练/192评测仅设计，未伪填结果。见reading/controlled-comparisons-intake-v1.md。
>
> **采用来源**：NIST两网页文字/表格与Python Random指定段，新HTML已取原件；Bouthillier旧23页原件重读p2/3/4/14文字、p10前52行及p3/4/14图，PyTorch2.9.1随机源文前68行。完整范围见primary-v1与manifest；不计新论文全文或Datawhale信用，原件仍在.references忽略。
>
> **直接下一步**：使用既有结果制作四格/权重/条件差互动与随机状态互动，正式1704/Lab118读者页及原创包、关联/目录，再生产站验收，随后1705。不要再首次执行旧Lab118矩阵。1705—1710/三项目/家族/原文/Datawhale/全书验收与完整公开保持，本批不是整书完成。
>
> **运行与边界**：本轮无主站build/browser、依赖安装、新代理、模型权重/训练/GPU/性能/云费用/公开站。全目录宽搜索已结束，所有命令终止，无待poll。B两段完整音频已获用户听核，不重复问；短窗/词时间与TTS再分发另核。上一轮本轮progress，持续私有同步；HANDOFF首LF前缀/历史12558B、课程前缀、日志追加，旧1607不改。
>

''')
prepend('research/curriculum-independent-research.md','''> **1704候选与Lab118进展**：2026-10-20，父2eb94c84。完整八节/六题候选已作者复读，四格/权重/消融/随机性与开发确认设计齐备；八项标准库检查、一次作者表与随机状态CLI、已有目录拒绝通过。真实模型研究仍为未执行设计，正式252+7。按reading/controlled-comparisons-intake-v1.md继续两互动/正式1704和Lab118/下载/站点验收，再1705；其余整书范围不缩。

''')
log='''\n## 2026-10-20 — 1704对照、消融与随机性候选及Lab118\n\n父2eb94c84，上一轮progress、本轮progress。afac6c核干净树与当前交接，21a218对1701/1405开头和Lab115排重；不把旧计数/统计再跑一遍。NIST两页与Python指定段新获取，Bouthillier定点重读与三页图、PyTorch2.9.1前68行，原件SHA见controlled-comparisons-sources-v1.json。首次全目录枚举过宽后改固定路径，宽搜索77795已终止；截断输出无全文信用，无新论文全文或Datawhale通读信用。\n\nLab118先写作者八题四格与独立未执行study-design，再341cae冻结源/输入，八标准库检查、一次CLI、一次已有目录拒绝通过，原报告不变。6e81fe完整读回：I题等权1/8、父材料等权1/12，删A/B下降之和1/2而整体3/8；Random共享状态错一位、分实例状态不变，不主张统计独立。32个作者值不是模型实测，三个科学对照仍待执行；12训练/192评测只为另一个训练因素设计的计数。无模型/上游执行。\n\neb2f5c保存候选首稿35861B/7725c029、严格静态v1。a70645/192cee/1ddcbd完整作者复读八节33小节六解答，补B使用比例需匹配目标题分布及适配重复仍条件于预训练起点；0b6a25读回改文和完整README。c3c463精确核比例/对数几率尺度反例0与log(49/54)，静态v2通过36260B/55261a9f、30公式7显示五来源。初稿与原报告保留，作者复读不称独立审阅。\n\n直接两互动、正式1704/Lab118/原创包/站点检查，再1705。正式252+7、没有1704占位。无主站build/browser、依赖安装、新代理、权重/训练/GPU/云费/公开站，全部本批命令终止无待poll。B完整两段已用户听核不重复问，短窗/词时间/TTS公开再分发另核。整书其余与最终公开不缩，Goal active；持续私有commit/push，历史12558B、课程前缀、日志追加、旧1607不改。\n'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf-8'))
assert raw('HANDOFF.md').split(marker,1)[1]==tail
for p in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+p],cwd=ROOT);assert raw(p).endswith(old[old.index(b'\n')+1:])
oldlog=subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT)
assert raw('research/implementation-log.md').startswith(oldlog)
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv','docs/')) for p in files)
receipt={'parent':parent,'scope':'1704 complete candidate and Lab118 bounded arithmetic/RNG execution; formal site remains pending',
    'previous_turn':'progress','current_turn':'progress','goal_status':'active','candidate':candidate,
    'author_review':['a70645','192cee','1ddcbd','0b6a25'],'independent_review':False,
    'actual_execution':'8 standard-library checks, one teaching CLI, one output refusal; no model or training',
    'lab_commands':base+'/results/reference-v1/commands.json','source_manifest':'research/manifests/controlled-comparisons-sources-v1.json',
    'formal_content':252,'navigation':7,'pending_handles':[],'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
    'next':'two retained-result widgets, formal1704/Lab118/download/site checks, then1705 and full remaining goal',
    'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
DEST.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files_before_receipt':len(files),'candidate_bytes':candidate['bytes'],'formal_content':252,'goal':'active'}))
