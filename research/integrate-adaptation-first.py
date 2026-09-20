"""Integrate reviewed candidates without altering their frozen author versions."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
READ=ROOT/'research/reading'
targetdir=ROOT/'docs/zh-cn/course/10-finetuning'
targetdir.mkdir(parents=True,exist_ok=True)
for name,keys in [('adaptation-lab-freeze.json',['files']),
                  ('adaptation-intro-freeze.json',['products','dependencies','fixed_sources'])]:
    data=json.loads((READ/name).read_text(encoding='utf-8'))
    for key in keys:
        for row in data[key]:
            p=ROOT/row['path']
            assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],row['path']

def once(text,old,new):
    assert text.count(old)==1,old[:80]
    return text.replace(old,new)

rows=[]
for sub,name in [('sft-drafts','choosing-adaptation'),('sft-drafts','chat-templates-and-labels'),
                 ('adaptation-drafts','lora-low-rank-updates'),('adaptation-drafts','qlora-quantized-base')]:
    source=READ/sub/(name+'.md')
    raw=source.read_text(encoding='utf-8')
    changes=[]
    if name=='choosing-adaptation':
        raw=once(raw,'  - course-chat-templates-labels\n','  - course-chat-templates-labels\n  - course-lora-low-rank-updates\n')
        raw=once(raw,'接下来可以把一条问答摊成真正的 token 序列：','接下来在[对话模板与回答标签](./chat-templates-and-labels)一章，把一条问答摊成真正的 token 序列：')
        raw=once(raw,'具体参数量、初始化与梯度将在后续展开。','具体参数量、初始化与梯度会在 [LoRA 一章](./lora-low-rank-updates)展开。')
        changes.append('Connect template and low-rank chapters in related links and prose.')
    elif name=='chat-templates-and-labels':
        assert hashlib.sha256(source.read_bytes()).hexdigest()=='d70284ab63fb88dc975814cd233afedd36962709fb86cf0a580f10088e8a6f3b'
        raw=once(raw,'prerequisites:\n','prerequisites:\n  - id: course-choosing-adaptation\n    title: 想让现成模型做好一件事，先决定改哪里\n    link: ./choosing-adaptation\n')
        changes.append('Add reviewed adaptation-choice prerequisite; keep prior token and formula corrections.')
    elif name=='lora-low-rank-updates':
        raw=once(raw,'\n中文学习助手准备','\n# 只改一小部分参数：LoRA 的低秩增量\n\n中文学习助手准备')
        raw=once(raw,'prerequisites:\n','prerequisites:\n  - id: course-choosing-adaptation\n    title: 想让现成模型做好一件事，先决定改哪里\n    link: ./choosing-adaptation\n')
        raw=once(raw,'下一章的两个量化状态再检查 92 个。','[下一章的两个量化状态](./qlora-quantized-base)再检查 92 个。')
        raw=once(raw,'$r$ 叫**秩参数**。','$r$ 叫**秩参数**；$\\alpha$ 是人为指定的缩放超参数，与 $r$ 一起决定 $s$。这条由 A/B 组成的增量分支常叫 **adapter（适配器）**。')
        raw=once(raw,'我们关心的是：哪些数参与更新，梯度怎样穿过冻结的层，保存后怎样恢复同一个函数。','我们关心的是：哪些数参与更新，梯度怎样穿过冻结的层，保存后怎样恢复同一个函数。换回语言模型做 SFT 时，仍要按[对话模板与回答标签](./chat-templates-and-labels)检查回答位置、一次 shift 和 padding；LoRA 改变的是允许更新哪些参数。')
        raw=once(raw,'训练态固定 Dropout 掩码时，差异约为 `0.03111`，不能把这种训练路径当成一个固定的合并矩阵。',
          '训练态使用本例保存的 Dropout 掩码时，与上述推理合并矩阵的差异约为 `0.03111`。若只看一张固定掩码，把它写成对角矩阵 $D$，这一层可以合并为 $W_0+sBAD$。但本例各行的掩码不同，训练时还会重新抽取，不能直接用同一张推理矩阵 $W_0+sBA$ 代表所有这些输出。')
        changes.extend(['Add H1 and choice prerequisite; define adapter/alpha and connect template supervision and quantization.','Clarify one fixed Dropout mask can be absorbed into a matrix; distinguish per-row/redrawn masks and ordinary eval merge.'])
    else:
        raw=once(raw,'\n上一章只让 A/B 更新','\n# 基座用低精度保存：QLoRA 怎样继续反传\n\n[上一章](./lora-low-rank-updates)只让 A/B 更新')
        raw=once(raw,'“IEEE E4M3 浮点格式”','“E4M3 八位浮点格式”')
        changes.extend(['Add H1 and link to low-rank chapter.','Remove unsupported IEEE attribution from E4M3 terminology.'])
    target=targetdir/(name+'.md')
    with target.open('x',encoding='utf-8',newline='\n') as h:h.write(raw)
    rows.append({'source':source.relative_to(ROOT).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                 'target':target.relative_to(ROOT).as_posix(),'initial_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'changes':changes})
out={'date':'2026-09-20','status':'integrated_root_technical_review_complete_site_acceptance_pending','rows':rows}
with (READ/'adaptation-first-integration.json').open('x',encoding='utf-8',newline='\n') as h:json.dump(out,h,ensure_ascii=False,indent=2);h.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
