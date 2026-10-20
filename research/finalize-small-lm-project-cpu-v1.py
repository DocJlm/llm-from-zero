from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
LAB='labs/121-small-lm-project/'
STAGE=LAB+'results/cpu-stage-v1/'
DEST=ROOT/'research/small-lm-project-cpu-acceptance-v1.json'
NOTE=ROOT/'research/reading/small-lm-project-cpu-intake-v1.md'
assert not DEST.exists() and not NOTE.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='fd7251d79e787a3e987ce420e445ebb6fcffef97'
report=obj(STAGE+'report.json');audit=obj(STAGE+'audit/audit.json')
assert report['passed'] and report['new_updates_executed']==36 and report['preflight_tests']==5
assert len(report['commands'])==6 and all(c['exit_code']==0 for c in report['commands'])
assert audit['passed'] and all(audit['state_comparisons'].values()) and len(audit['refusals'])==9
assert audit['logits_reference_max_abs_diff']<2e-6 and audit['reference_byte_nll_max_abs_diff']<2e-6
for name in ['continuous','prefix','resumed','dedup','audit']:assert raw(STAGE+name+'.stderr')==b''
assert b'Ran 5 tests' in raw(STAGE+'preflight.stderr') and b'OK' in raw(STAGE+'preflight.stderr')
for row in obj(STAGE+'before-execution-sources.json'):
    p='research/small-lm-project-cpu-intake-v1/README-before-cpu-status.md' if row['path']==LAB+'README.md' else row['path']
    assert sha(raw(p))==row['sha256'] and len(raw(p))==row['bytes'],row['path']
checkpoints=[];segments=[];sources={}
for name in ['continuous','prefix','resumed','dedup']:
    run=obj(STAGE+name+'/run.json');segments.append(run)
    assert run['parameters']==34784 and run['parameter_max_delta_this_segment']>0
    for file,digest in run['identity']['sources'].items():
        assert sha(raw(LAB+file))==digest==sha(raw(STAGE+name+'/source/'+file))
        sources[file]=digest
    for filename,key in [('profiles-v1.json','profiles_sha256'),('training-contract-v1.json','contract_sha256')]:
        assert sha(raw(LAB+filename))==run['identity'][key]==sha(raw(STAGE+name+'/source/'+filename))
    for entry in run['checkpoints']:
        p=STAGE+name+'/'+entry['file']
        assert len(raw(p))==entry['bytes'] and sha(raw(p))==entry['sha256']
        checkpoints.append({'path':p,**entry})
assert len(checkpoints)==10
assert [s['new_updates'] for s in segments]==[12,5,7,12]
assert sum(s['new_target_presentations'] for s in segments)==4608
assert audit['baselines']['test']['estimator']['denominator']==3102
for row in obj('research/manifests/small-lm-torch-sources-v1.json')['files']:
    assert sha(raw(row['path']))==row['sha256'] and len(raw(row['path']))==row['bytes']
for row in obj('research/small-lm-project-data-acceptance-v1.json')['files']:
    # Only current README is intentionally updated; its previous bytes are retained.
    p='research/small-lm-project-cpu-intake-v1/README-before-cpu-status.md' if row['path']==LAB+'README.md' else row['path']
    if p in ['HANDOFF.md','research/curriculum-independent-research.md','research/implementation-log.md']:continue
    assert sha(raw(p))==row['sha256'],p
marker='下方保留历史迁移记录。'.encode()
tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
note=f'''# 1707 / Lab121：CPU训练、评测与真实磁盘恢复

2026-10-20，父{parent}，Goal active。先前数据阶段已私有同步fd7251d7，HEAD/origin/真实远端一致且PRIVATE，干净后进入本批。此处不是1707正式站或全书验收。

## 实现及评分前冻结

原创model_v1.py实现显式因果attention、pre-LN、精确GELU、learned positions、绑定输出；train_v1.py执行唯一CPU机制档，研究GPU/DDP入口明确拒绝尚未实现。当前训练34,784参数；较大研究配置仅在CPU实例化核4,870,912参数，不是研究训练或GPU测量。

新增training-contract-v1.json在任何模型评分之前固定完整更新计数、学习率边界、单独采样器、checkpoint状态、unigram加一估计及工程运行矩阵。profiles-v1.json保留之前的设计状态和字节，当前实现状态见README/CPU说明，不回写历史pending。unigram采用共同规范训练的2827字节+16EOS，259类各加1，分母3102；BOS/PAD观察0，不读取验证/test频数。

CPU运行身份绑定准备manifest、profile/contract、train/model/prepare源码、Python/Torch、CPU线程与确定性选项。模型初始化与采样用途分开，stop-after只控制退出点，不改12次学习率计划；恢复检查外部保存的检查点SHA、完整状态和相同身份。每次保存有模型、AdamW、完成计数/目标呈现、训练/验证历史和CPU/Python/采样器状态。没有使用其他随机库；GPU状态和world变化在本版范围外。

固定PyTorch v2.9.1三原件只读指定段，详见small-lm-project-torch-primary-v1.md。Context7混合main/tag返回不当作固定证据；无全文论文/Datawhale新信用，无依赖安装或预训练权重下载。

## 实际执行

a47a7b启动，19587a回收前置成功，a2ed86回收所有命令成功，已终止无待poll。五个前置方法耗6.385秒，整个进程23.388秒，两者不混用。核实际参数数/共享结构、未来token对前文不产生变化、未来位置梯度0、学习率端点、Unicode每字节/EOS覆盖、独立采样器重放。不是旧数据十检查或全站208测试重跑。

四段优化新步数12/5/7/12，共36次、4608个训练目标呈现，十个检查点。恢复报告包含此前五步历史，但新增只计7。段计时包括验证与保存，分别{[round(s['segment_seconds_including_validation_and_checkpoint_io'],6) for s in segments]}秒；进程计时还包括导入/启动/检查，不能作为稳态吞吐或GPU费用。没有测能耗/金额，不填零。

连续12与5+7恢复十类状态全部相等，包括模型/优化器/两段累积历史/验证/随机源。下一批起点{audit['next_window_starts']}完全相同，实际下一批x/y也相等。两个保存文件SHA不同而加载状态相等，不声称压缩文件逐字节一致。AdamW所有状态step等于各自完成更新、参数/状态均有限，当前段参数确有改变。

九个拒绝分支实际执行：预期数据身份、条件、seed、源码身份不符，checkpoint SHA不符，只有权重，恢复倒退，输出已存在，准备成员追加两字节。前四个通过向checkpoint验证器传入不同预期identity来检查相同匹配门，未实际修改共享源码。错误字符串保存在audit.json。临时故障材料在专属临时目录内自动清理，原结果及十checkpoint重新核SHA未变。

独立前向从保存权重用float64算式逐头/逐位置计算，不调用Decoder/Block/functional前向；范围是一个验证文档前8位置的全部层。logits最大差{audit['logits_reference_max_abs_diff']:.12g}，scalar logsumexp与实现字节NLL最大差{audit['reference_byte_nll_max_abs_diff']:.12g}，均小于预定2e-6。不是所有输入/整个评估的独立数学证明。

## 真实分数及限制

审计先写before-scoring.json冻结四个最终checkpoint身份，再评工程test；作者已写过全部短文，所以不是未见科学确认。验证765字节/test747字节，每个角色4EOS，字节与EOS分开聚合。retain验证/test bpb 7.895443275388399/7.912287247654777；dedup 7.89803637233509/7.912728488275725。uniform259为8.016808287686553；共用unigram为5.823480810337608/5.821051015178899。

短程模型落后于unigram。两臂一个seed、人工材料、12更新的小差值不支持去重效果判断。首尾train loss来自不同窗口，也不当作同批目标前后提升。完整每文档字节/EOS原值、频数及checkpoint保留，未挑样本或伪画曲线。

08c307实际读全部状态比较、拒绝、差值、工作量和分数摘要，02f96b读前置stderr，五执行stderr为0B。b854d3完整作者复读CPU说明；主README更新时旧字节先保存在cpu-intake-v1/README-before-cpu-status.md，全部执行源身份不变。CPU说明给出准备后连续/前缀/恢复/去重与专用审计命令，说明审计固定计数只针对本fixture、已有结果不覆盖；这些文档命令对应已运行CLI，并未为了文档再重跑。

## 直接下一步

实现公开源获取/完整源校验/故事转换与20k/2k冻结子集、GPU/DDP设计和入口、研究执行组织与报告。完整公开源仍未下载、研究三seed仍未运行、GPU未用。再制作完整1707正文、练习答案、交互、独立包和正式站验收；不要重跑本批36步来替代剩余工作。

正式站仍258内容+7导航，本批无build/browser或公开部署。1708—1710、三项目、家族/原文/Datawhale及整书最终公开保持；B完整听核沿用不重复问，短窗/词时间/TTS另核，Inter待全站性能审校。首LF前缀与历史12558B、课程前缀和日志追加、旧1607保持。持续私有commit/push，Goal active。
'''
NOTE.write_bytes(note.encode())
def prepend(path,text):
    b=raw(path);i=b.index(b'\n')+1
    (ROOT/path).write_bytes(b[:i]+b'\n'+text.encode()+b[i:])
prepend('HANDOFF.md','''> **最新续作定位（1707/Lab121 CPU真实训练与恢复）**：2026-10-20，Goal active，父fd7251d7。原创decoder/训练/字节与EOS评估/unigram已实现；评分前合同冻结。五前置方法通过，12/5/7/12四段共36实际优化、4608目标、十checkpoint，audit通过。正式仍258+7，未挂1707占位。见reading/small-lm-project-cpu-intake-v1.md及cpu-acceptance-v1.json。
>
> **关键证据**：连续12与5+7的十类状态及下一批窗口相同；九拒绝条件通过；独立权重前向logits/NLL差约9.55e-8/4.43e-8。CPU34,784参数，研究4,870,912仅CPU实例化核参数。工程test两臂bpb约7.9123/7.9127，均差于unigram5.8211，不作语言能力或去重收益判断。已有资料/结果不覆盖，README旧字节已留。
>
> **直接下一步**：公开源获取/完整文件校验/故事转换与20k/2k固定子集、GPU/DDP入口与设计、研究组织/报告，再1707完整正文/练习/互动/读者包及网站验收。别重跑已通过的CPU矩阵。1708—1710、三项目、家族/原文/Datawhale及全书公开范围保持。
>
> **边界与运行**：固定Torch v2.9.1选段实际读，无新全文信用；无预训练权重下载/依赖安装/新代理/GPU/云费用/公开站。完整公开语料仍未下载，研究三seed未跑。所有命令终止无待poll，无浏览器。B完整听核沿用，短窗/词时间/TTS另核；Inter待全站审校。持续私有同步；首LF/历史12558B、课程前缀/日志追加、旧1607保持。
>

''')
prepend('research/curriculum-independent-research.md','''> **1707 CPU进展**：2026-10-20，父fd7251d7。Lab121原创decoder/训练/评估与真实12对5+7恢复通过，五前置方法/九拒绝，四段共36新更新，独立权重前向差在2e-6内。分数仍落后unigram，不作科学效果结论。见reading/small-lm-project-cpu-intake-v1.md。直接公开源转换与GPU/DDP/研究组织，再完整1707正式验收，仍258+7。

''')
with (ROOT/'research/implementation-log.md').open('ab') as f:
    f.write('''\n## 2026-10-20 — Lab121 CPU模型、评估与磁盘恢复

父fd7251d7，上一轮/本轮progress。fd7251d7私有push及真实远端/PRIVATE/干净树已核；新增评分前training-contract、原创model/train/test/audit。a47a7b执行，a2ed86终止成功：五前置方法、四新进程12/5/7/12共36更新/4608目标、十checkpoint、一次审计。十类状态/下一批窗口相同，九拒绝、独立前8位置全层float64权重算式logits差9.545e-8/NLL差4.425e-8。08c307读全结果摘要：工程test retain/dedup 7.912287/7.912728 bpb，均落后共享unigram5.821051；只工程检查，不作研究效果。分段计时含验证/保存，不称硬件吞吐/费用。

固定Torch2.9.1三原件取得并读指定选段，Context7混合版本仅定位；来源manifest/reading保留，无论文全文/Datawhale信用。README在运行后更新，旧版de2382冻结，CPU说明b854d3完整读回；源码/准备/v1数据证据未改。直接公开源获取/转换/固定子集、GPU/DDP与研究组织，再完整1707正文/练习/互动/读者包/正式站验收。网站仍258+7，本批无build/browser、新代理/依赖/预训练权重/GPU/云费/公开站；所有命令终止。B完整听核沿用，短窗/词时间/TTS另核，Inter待全站审校。全目标active，持续私有同步，历史/前缀/追加约束及旧1607保持。\n'''.encode())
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
receipt={'parent':parent,'scope':'Lab121 CPU engineering and documentation, not 1707 formal acceptance','goal_status':'active','passed':True,
         'preflight_methods':5,'new_updates':36,'new_target_presentations':4608,'checkpoint_count':10,
         'checkpoint_identities':checkpoints,'state_comparisons':audit['state_comparisons'],'refusals':audit['refusals'],
         'logits_reference_max_abs_diff':audit['logits_reference_max_abs_diff'],'source_identities':sources,
         'formal_content':258,'navigation':7,'model_executed':True,'GPU_used':False,'scientific_study_pending':True,
         'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
         'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(paths)]}
DEST.write_bytes((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'passed':True,'files_before_receipt':len(paths),'checkpoints':len(checkpoints),'new_updates':36,'goal':'active'}))
