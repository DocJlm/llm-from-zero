from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/small-lm-project-data-acceptance-v1.json'
assert not DEST.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='6e95063534b5a181885c641cb35dce91cba8d420'
root='labs/121-small-lm-project/'
for v in ['v1','v2']:
    report=obj(root+f'results/data-stage-{v}/report.json')
    assert report['passed'] and report['tests']==10 and not report['model_executed']
    assert [c['exit_code'] for c in report['commands']]==[0,0,0,1]
for row in obj(root+'results/data-stage-v2/before-execution-sources.json'):
    assert len(raw(row['path']))==row['bytes'] and sha(raw(row['path']))==row['sha256'],row['path']
for row in obj('research/manifests/small-lm-project-sources-v1.json')['files']:
    assert len(raw(row['path']))==row['bytes'] and sha(raw(row['path']))==row['sha256']
assert sha(raw(root+'results/data-stage-v2/prepared/manifest.json'))=='f3b7fe1047af8dae67f0858385d2f6d6922b88e63ed5e7f26f4bacfa1d88765f'
assert raw(root+'results/data-stage-v2/independent-audit.stderr')==b''
assert sha(raw('research/small-lm-project-data-intake-v1/before-json-fix-prepare_v1.py'))=='d12955307362c5678e8d4b93cc90ba333883c5e92628900d3f2a6c00cac8f65c'
marker='下方保留历史迁移记录。'.encode()
tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
def prepend(path,text):
    b=raw(path);i=b.index(b'\n')+1
    (ROOT/path).write_bytes(b[:i]+b'\n'+text.encode()+b[i:])
prepend('HANDOFF.md','''> **最新续作定位（1707设计与Lab121数据阶段）**：2026-10-20，Goal active，父6e950635。固定精确副本retain/dedup研究合同、三档profiles、原创24篇/30原件与TinyStories源锁；数据准备及不导入生产模块的独立重建已实际通过。v2十个检查方法、准备/独立审计/已有目录拒绝退出0/0/0/1；训练22→16文档，验证/工程test各4。详见reading/small-lm-project-data-intake-v1.md、primary-v1.md及data-acceptance-v1.json。
>
> **修正与证据**：旧JSON解析器接受NaN/1e999，旧源码/探针/v1结果保留；修后拒绝，v2完整执行源与输出身份冻结，15文件manifest f3b7fe1047af8dae67f0858385d2f6d6922b88e63ed5e7f26f4bacfa1d88765f。参数/资源仅公式，未实例化模型或评分。
>
> **直接下一步**：公开源获取/整文件身份/故事转换与冻结子集；原创decoder、训练、字节与EOS评估/基线、CPU连续12与5+7磁盘恢复，GPU/DDP入口；然后完整1707正文/练习/交互/读者包/正式站验收。不能把数据阶段称1707完成。1708—1710、三项目、家族/原文/Datawhale与全书公开范围保持。
>
> **来源与边界**：实际读TinyStories卡、nanoGPT字符prepare与LICENSE、train指定选段；两个源文件各64KiB只查格式，完整约1.94GB未下载，无新全文论文/Datawhale信用。网站仍258+7；无新依赖/代理/模型训练/权重/GPU/费用/公开站，无浏览器/待poll。B完整听核已确认不重复问，短窗/词时间/TTS另核；Inter待全站性能审校。持续私有同步，首LF/历史12558B、课程前缀/日志追加、旧1607保持。
>

''')
prepend('research/curriculum-independent-research.md','''> **1707数据阶段**：2026-10-20，父6e950635。Lab121研究设计/三档预算/原创原件/公开源锁及数据准备、独立重建已落盘，严格JSON修复前后证据保留，v2十检查与三CLI符合预期。正式仍258+7。见reading/small-lm-project-data-intake-v1.md；直接模型/训练/恢复与公开源转换，再完整1707正文及验收，其余范围保持。

''')
with (ROOT/'research/implementation-log.md').open('ab') as f:
    f.write('''\n## 2026-10-20 — 1707研究设计与Lab121数据基础

父6e950635，上一轮/本轮progress。原创24篇/30原件、固定source/profile合同；标准库数据prepare、独立重建、十个检查方法，初版432f1b执行后1c2172发现JSON NaN/1e999接受问题，保存旧源码/探针，390eff修后v2全部按预期0/0/0/1通过，旧输出不变。当前22/16训练、4/4共同工程评估文档，15文件manifest f3b7fe1047af8dae67f0858385d2f6d6922b88e63ed5e7f26f4bacfa1d88765f。公式参数和预算不是模型实例或性能；未产生模型评分。

fc0f08取得固定TinyStories/nanoGPT元数据和指定源，268f33/7747b6及a37b34实际读取范围见primary-v1；13ba0b两个64KiB格式前缀，只查结构而非通读/全文校验。efb781完整读回24篇基础文本；c41889读完整设计、7f1cdb读数据实现、16cae7核空审计stderr。作者见过test，不称科学未见集。没有论文全文/Datawhale新信用。

直接公开源获取/转换、模型/训练/评测与真实12对5+7恢复，再GPU/DDP及完整1707正文/互动/读者包/站点验收。正式258+7不放占位。本批无新代理/依赖/权重/训练/GPU/费用/公开站，无待poll。B完整听核沿用，短窗/词时间/TTS另核；Inter待全站审校。全目标保持active，持续私有commit/push，历史尾、前缀与追加约束保持，旧1607不改。\n'''.encode())
assert raw('HANDOFF.md').split(marker,1)[1]==tail
for p in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+p],cwd=ROOT)
    assert raw(p).endswith(old[old.index(b'\n')+1:])
assert raw('research/implementation-log.md').startswith(subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT))
paths=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    paths.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(p=='HANDOFF.md' or p.startswith(('research/','labs/121-small-lm-project/')) for p in paths)
assert all('1607' not in p and '__pycache__' not in p for p in paths)
receipt={'parent':parent,'scope':'1707 design and Lab121 data stage only','goal_status':'active','passed':True,
         'model_executed':False,'full_public_corpus_downloaded':False,'source_format_prefix_bytes':131072,
         'formal_content':258,'navigation':7,'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
         'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(paths)]}
DEST.write_bytes((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'passed':True,'files_before_receipt':len(paths),'goal':'active'}))
