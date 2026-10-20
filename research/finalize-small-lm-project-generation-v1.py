from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
LAB='labs/121-small-lm-project/'
STAGE=LAB+'results/generation-v1/'
DEST=ROOT/'research/small-lm-project-generation-acceptance-v1.json'
NOTE=ROOT/'research/reading/small-lm-project-generation-intake-v1.md'
assert not DEST.exists() and not NOTE.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='17996f84f5dcf73593dace2c19c0c5e2033ff92a'
execution=obj(STAGE+'report.json');audit=obj(STAGE+'audit.json')
assert execution['passed'] and execution['preflight_methods']==7 and execution['sources_and_checkpoint_bytes_unchanged']
assert [c['exit_code'] for c in execution['commands']]==[0,0,0,0,1]
assert audit['passed'] and len(audit['samples'])==8
assert all(not r['valid_utf8'] and r['steps']==r['bytes']==32 and r['stop_reason']=='step_budget' for r in audit['samples'])
assert b'Ran 7 tests' in raw(STAGE+'preflight.stderr') and b'OK' in raw(STAGE+'preflight.stderr')
for name in ['retain','dedup','audit']:assert raw(STAGE+name+'.stderr')==b''
assert b'generation output already exists' in raw(STAGE+'existing-refusal.stderr')
for row in obj(STAGE+'before-execution-inputs.json')+obj(STAGE+'checkpoint-inputs.json'):
    assert sha(raw(row['path']))==row['sha256'],row['path']
samples=[]
for condition in ['retain','dedup']:
    for name in ['empty','tea','rain','long-note']:
        record=obj(STAGE+condition+'/'+name+'.json');b=raw(STAGE+condition+'/'+name+'.bin')
        assert b==bytes(x for x in record['sampled_ids'] if x<256)
        assert b.hex()==record['raw_hex'] and sha(b)==record['raw_sha256'] and len(b)==32
        if name=='long-note':assert record['prompt_bytes']==75 and record['trace'][0]['dropped_history_tokens']==44
        samples.append({'condition':condition,'id':name,'bytes':len(b),'sha256':sha(b),'valid_utf8':False})
differences={name:sum(a!=b for a,b in zip(raw(STAGE+'retain/'+name+'.bin'),raw(STAGE+'dedup/'+name+'.bin'),strict=True))
             for name in ['empty','tea','rain','long-note']}
assert differences=={'empty':0,'tea':0,'rain':1,'long-note':0}
static=obj('research/small-lm-project-candidate-static-v2.json')
assert static['passed'] and static['math']==48 and static['display_math']==10 and static['headings']==[1,8,36]
assert sha(raw(static['file']))==static['sha256'] and len(raw(static['file']))==static['bytes']
first_static=obj('research/small-lm-project-candidate-static-v1.json')
assert first_static['passed'] and sha(raw('research/small-lm-project-generation-intake-v1/candidate-before-clarification.md'))==first_static['sha256']
for row in obj('research/manifests/small-lm-generation-sources-v1.json')['files']:
    assert sha(raw(row['path']))==row['sha256'] and len(raw(row['path']))==row['bytes']
for row in obj('research/small-lm-project-public-acceptance-v1.json')['files']:
    if row['path'] in ['HANDOFF.md','research/curriculum-independent-research.md','research/implementation-log.md',LAB+'README.md']:continue
    assert sha(raw(row['path']))==row['sha256'],row['path']
review={'scope':'author reread and limited static/numeric checks, not independent chapter review',
        'candidate_first_draft_sha256':sha(raw('research/small-lm-project-generation-intake-v1/candidate-first-draft.md')),
        'candidate_final_sha256':static['sha256'],
        'changes':['removed erroneous duplicate factor in first-draft cosine display and wrote the full warmup/cosine piecewise rule before static-v1',
                   'used U for update count instead of overloading N used for block count',
                   'stated unigram/full-canonical exposure versus 1536 model target presentations; not equal-budget algorithm comparison',
                   'limited generation conclusion to the eight actual outputs',
                   'clarified NFC, uint16 storage, fixed salt and linear-parameter breakdown before static-v2'],
        'actual_readbacks':['34a23a','7c9502','493c1f','504394','d50008','042754','6cf278'],
        'original_experiment_outputs_modified':False}
with (ROOT/'research/small-lm-project-generation-intake-v1/editorial-review.json').open('x',encoding='utf-8') as f:
    json.dump(review,f,ensure_ascii=False,indent=2);f.write('\n')
marker='下方保留历史迁移记录。'.encode();tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
note=f'''# 1707完整候选、Lab121固定生成与综合报告

2026-10-20，父{parent}，Goal active；上一轮progress、本轮progress。db8368/477f7e核干净树和断点，8e0161/75e772核两既有最终CPU检查点，未重新训练或改变公开停止决定。

## 生成合同和实际执行

generation-plan-v1.json在任何本轮生成输出前冻结四提示、采样seed1701—1704、温度1、最多32采样步，使用既有retain/dedup final12检查点。允许0—255字节与EOS257，屏蔽BOS256/PAD258；每步独立抽一个ID，不把单次无放回解释成整段禁重复。完整模型概率和采样概率分开保存。

generate_v1.py核外部预期checkpoint SHA及CPU数据/配置/代码/环境身份，保留每步实际输入、裁去长度、选择/两概率、首步完整logit、原字节/hex和严格UTF-8状态。EOS不写入字节；替换预览显式独立。七方法覆盖EOS/禁止ID/窗口/UTF-8/独立RNG/坏方案和身份/非有限值，非有限错误也恢复原mode。

574b39启动，92381b确认所有命令终止：七方法、两生成CLI、独立审计、已有目录拒绝退出0/0/0/0/1。383354读7 tests / 2.593s / OK及三个空stderr。全部八份都是32步32字节、step_budget停止、严格UTF-8失败。三对样例字节相同，rain一对仅一个字节不同；没有改变提示、seed、温度、预算或检查点来挑更好文本。

audit_generation_v1.py不导入生成器，以独立规范化、标量exp/fsum、Generator重放、上下文与字节构造核全部256步；仍复用同一Decoder，不冒称独立模型数学实现。长提示75字节+BOS，第一次裁44个ID；所有trace和raw文件可定位。程序源、两checkpoint和已有输出字节未变，没有优化器更新或GPU执行。

## 来源与完整报告

e2a2ec取得RFC3629与Torch v2.9.1文档源。cd1acd/107388实际读RFC第3/4节，0f7075读multinomial段；说明非负有限权重、独立发生器、字节合法性，并保留文档lower-than措辞与单一非零权重可抽1的实际边界区别。没有整份RFC/Torch文档、论文或Datawhale全文信用，详见generation-primary-v1.md。

PROJECT-REPORT-v1.md汇总原问题、两材料、CPU恢复/字节计分、基线、公开退化停止、Gloo失败、资源与生成。首次报告24861c生成，首稿及当时生成脚本已保留；作者补充unigram使用全部规范材料而模型每份只呈现1536目标，不是相同曝光/计算预算的算法比较，并把质量结论限制在八份实际输出。493c1f完整读回，数值和实验原件未改。

GENERATION-README给出实际入口、identity要求、masked采样与原概率区别、32步/字节/字符区别、显示预览边界；6cf278完整读回。主README增加生成与报告入口，正式课程仍未接入。

## 完整课程候选与校对

`{static['file']}`最终{static['bytes']}B，SHA `{static['sha256']}`。八节36正文小节，48处公式（10显示）、六题完整答案、六来源，覆盖来源/分组/目标、原创decoder、更新、真实恢复、完整生成、评价/材料停止、单多卡与交付。

初稿在4.5错误展示重复学习率差因子，并出现N同时作层数与更新数；34a23a作者回读定位后，7e70b2保留初稿，修成完整warmup/cosine分段式并以U表示更新数。e64e94静态v1通过（42公式），原版本存candidate-before-clarification。随后补NFC、uint16为何两字节、固定salt和参数线性项逐项来源；c8b66a最终静态v2通过。不是静态工具自动发现代数错误，也不是对独立审阅的替代。

7c9502/504394/d50008按连续范围完整作者复读；042754定点读最终补段。严格KaTeX、Markdown结构、现有prerequisite/related、六答案和源入口通过；独立JS算式核保存的12步LR、参数数、8192全局预算和练习分母。所有公式无warning，未据此声称前端显示或手机验收完成。

## 直接下一步

制作保存证据互动：一项对照原创/公开材料的角色计数、精确副本和真实停止状态；一项回看八份生成的32步输入窗口、模型/采样概率、原hex与完整UTF-8错误。只回看已有记录，不在浏览器执行训练，不在UI清理失败字节。然后正式1707与Lab121页、原创读者包及来源/目录互链、全站构建和浏览器/手机/下载验收。

不要再首次执行CPU36步、22k公开转换或八份生成，也不修改公开材料追求差异。真实DDP/CUDA按完整设计如实保留环境验证边界，不强制购卡。正式仍258内容+7导航，没有候选占位页。

1708—1710、三个综合项目、模型家族、原文/Datawhale及整书最终公开范围保持。本轮无新代理/依赖/权重下载/训练/GPU/云费用/公开站；无build/browser，所有命令终止无待poll。B完整听核沿用，短窗/词时间/TTS和Inter仍分别收束。首LF/历史12558B、课程前缀/日志追加、旧1607保持，持续私有同步，Goal active。
'''
NOTE.write_bytes(note.encode())
def prepend(path,text):
    b=raw(path);i=b.index(b'\n')+1;(ROOT/path).write_bytes(b[:i]+b'\n'+text.encode()+b[i:])
prepend('HANDOFF.md',f'''> **最新续作定位（1707完整候选与Lab121生成/报告）**：2026-10-20，Goal active，父17996f84。完整课程候选八节36小节、48公式10显示、六题六来源，作者全篇复读并核实际证据；{static['bytes']}B/SHA {static['sha256']}，c8b66a严格静态v2通过。项目报告与生成说明落盘，正式仍258+7。见reading/small-lm-project-generation-intake-v1.md及generation-acceptance-v1.json。
>
> **真实生成**：两既有final12检查点×四预定提示，七前置方法/两CLI/独立全轨迹重放/已有目录拒绝通过。八份全32步32字节、UTF-8全失败，完整raw/hex/输入/两概率/错误均保留；长提示初始裁44ID。没有新训练、挑选或修饰生成；unigram全规范材料与模型1536目标的曝光差已写清，不作等预算算法结论。
>
> **直接下一步**：原创/公开材料计数与停止状态互动、八份生成32步轨迹互动；正式1707/Lab121、原创包/互链/目录，再构建与浏览器手机下载验收。不要重跑CPU/22k转换/八份生成，不改变公开子集制造差异。真实DDP/CUDA保留设计验证边界，不强制购卡。1708—1710/三项目/家族/原文/Datawhale/全书公开保持。
>
> **校对与边界**：初稿余弦式重复因子及N符号混用已保留并修正，首稿/静态v1仍在；全章作者回读不是独立审阅。RFC3/4与Torch采样指定段实际读，无全文论文/Datawhale新信用。无新代理/依赖/权重下载/优化训练/GPU/云费/公开站，无build/browser，所有命令终止无待poll。B完整听核沿用，短窗/词时间/TTS/Inter另核。持续私有同步，首LF/历史12558B/课程前缀/日志追加/旧1607保持。
>

''')
prepend('research/curriculum-independent-research.md','''> **1707完整候选进展**：2026-10-20，父17996f84。八节36小节/48公式10显示/六题六来源已作者全篇复读、静态v2通过；Lab121八份固定生成全保留、独立重放通过、UTF-8全失败如实报告；综合报告完成。见reading/small-lm-project-generation-intake-v1.md，直接材料/生成互动、正式页/原创包与站点验收，仍258+7，其余范围不变。

''')
with (ROOT/'research/implementation-log.md').open('ab') as f:
    f.write('''\n## 2026-10-20 — 1707完整候选与Lab121固定生成、综合报告

父17996f84，上一轮/本轮progress。db8368核干净断点；两原final12 SHA核定，预定四提示/seed/温度1/32步先冻结。574b39/92381b七方法、两生成、独立全256步重放和已有目录拒绝按0/0/0/0/1通过；383354读八完整hex/严格错误/裁窗口，八份都32字节且UTF-8无效，不挑选样例；三对相同、rain一字节不同。checkpoint/源码/原结果不变，无新优化。e2a2ec两源获取，RFC3/4与Torch采样段实际读，不给全文论文/Datawhale信用。

报告24861c首稿保留后补unigram完整材料与模型1536目标曝光不同、限制生成结论，493c1f完整读回；GENERATION说明6cf278全读。课程八节36小节六题六来源；34a23a定位初稿重复学习率差因子/N符号复用，7e70b2保留旧稿后修正，e64e94静态v1通过42公式。补NFC/uint16/salt/参数线性项，7c9502/504394/d50008全篇读回、042754读最终补段，c8b66a严格v2通过48公式10显示及已有链接/预算/LR/记录一致性；最终35476B/SHA041d607e8598987d684b75bd9700e2584c78dada4f09630c2f90beab2f6bfbe8。不是独立审阅或正式站验收。

直接材料两集合实际计数/停止状态、八生成轨迹互动，正式1707/Lab121和原创包、目录互链、构建/browser/mobile/download验收；不重跑旧矩阵、不改公开数据追差异。站258+7未挂候选；无build/browser、新代理/依赖/权重下载/训练/GPU/云费/公开站，所有命令终止。全目标active，其余三项目/家族/原文/Datawhale/完整公开保持；B听核沿用，短窗/词时间/TTS及Inter另核，历史/前缀/追加与旧1607不变，持续私有push。\n'''.encode())
assert raw('HANDOFF.md').split(marker,1)[1]==tail
for p in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+p],cwd=ROOT)
    assert raw(p).endswith(old[old.index(b'\n')+1:])
assert raw('research/implementation-log.md').startswith(subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT))
paths=set()
for cmd in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    paths.update(p for p in subprocess.check_output(cmd,cwd=ROOT).decode().split('\0') if p)
assert all(p=='HANDOFF.md' or p.startswith(('research/','labs/121-small-lm-project/')) for p in paths)
assert all('1607' not in p and '__pycache__' not in p for p in paths)
receipt={'parent':parent,'scope':'Lab121 generation and full1707 candidate, not formal-site acceptance','goal_status':'active',
         'candidate':static,'generation_passed':True,'all_samples':samples,'sample_byte_differences':differences,
         'formal_content':258,'navigation':7,'new_optimizer_updates':0,'public_effect_estimated':False,
         'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
         'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(paths)]}
DEST.write_bytes((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'files_before_receipt':len(paths),'candidate_bytes':static['bytes'],'samples':8,'goal':'active'}))
