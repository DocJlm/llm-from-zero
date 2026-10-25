from pathlib import Path
import json,re,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'research/hunyuan-audio-code-v1/candidates';L=R/'labs/153-beat-preservation'
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,text):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf8',newline='\n')
def quiz(text):
    before,part=text.split('## 8. 六个练习',1);qpart,apart=part.split('<details>',1)
    questions=re.findall(r'^\d+\. (.+)$',qpart,re.M);answers=re.findall(r'^\d+\. (.+)$',apart,re.M);assert len(questions)==len(answers)==6
    return before+'## 8. 六个练习\n\n'+'\n\n'.join(f'<details class="check-question"><summary>检查{i}：{q}</summary>\n\n{a}\n\n</details>' for i,(q,a) in enumerate(zip(questions,answers),1))+'\n'

ids=['model-hunyuan-audio','paper-hunyuan-foley','paper-hunyuan-auk','lab-beat-preservation']
slugs=['models/hunyuan-audio','papers/hunyuan-foley','papers/hunyuan-auk','labs/beat-preservation']
titles=['混元声音：对齐时刻，限定改动','读HunyuanVideo-Foley：音色对了，时间也对了吗','读AuK：该改的改了，其余保住了吗','敲对拍点，保留背景']
descriptions=['区分视频配声与语音编辑，追踪音画时间、语义与声学条件、完整任务成功。','从三路条件、交错RoPE与REPA读到数据筛选、表格方向和公开运行边界。','沿数据构造、两条条件路径、覆盖式撤除、偏好训练与任务分流拆解语音编辑。','原创三次触线与四轨短音实验，含真实文件评分、完整状态恢复与CPU至八GPU设计。']
sources=[{'title':'HunyuanVideo-Foley报告v1','url':'https://arxiv.org/abs/2508.16930v1','version':'12页；配声条件、表示对齐与评测'}, {'title':'Foley固定源码','url':'https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley/tree/df7b005b5023df2a9b73e1d66dd51d452799884e','version':'采用的配置、插值、同步与采样路径'}, {'title':'AuK报告v1','url':'https://arxiv.org/abs/2609.08936v1','version':'31页；语音生成、编辑与蒸馏'}, {'title':'AuK固定源码','url':'https://github.com/Tencent-Hunyuan/AuK/tree/370b4d922157289d33ca19dbd566c741e67146c0','version':'采用的条件融合、CFG、分流、PE与保存路径'}]
links='继续阅读：[混元声音专题](/zh-cn/models/hunyuan-audio)、[Foley带读](/zh-cn/papers/hunyuan-foley)、[AuK带读](/zh-cn/papers/hunyuan-auk)与[敲对拍点实验](/zh-cn/labs/beat-preservation)。先备概念可接[声音输入](/zh-cn/course/16-multimodal/audio-inputs)、[语音生成与对话](/zh-cn/course/16-multimodal/speech-generation-dialogue)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。'
pages=[]
for i,name in enumerate(['hunyuan-audio.md','hunyuan-foley.md','hunyuan-auk.md']):
    text=(C/name).read_text(encoding='utf8');text=re.sub(r'\n制作状态：[^\n]+\n','\n',text,count=1);text=re.sub(r'^# .+', '# '+titles[i],text,count=1);text=quiz(text)
    if i==0:
        text=text.replace('## 3. 声音有两种时间刻度','## 3. 先用秒数对齐不同计数')
        text=text.replace('它们都涉及声音，但输入、输出和成功条件不同。','“冻结”表示在这一步不更新编码器参数，不表示换输入后输出不变。它们都涉及声音，但输入、输出和成功条件不同。',1)
        text=text.replace('24000/480=50,\\qquad 8\\times50=400.','\\frac{24000}{480}=50.\n$$\n\n$$\n8\\times50=400.')
        anchor='## 4. Foley怎样把'
        pos=text.index(anchor);text=text[:pos]+'''把波形或潜在位置换回秒数，才能与视频帧比较。以下用原创Lab153的12fps画面和50Hz控制作手算；它不是Foley的RoPE实现。另一个0到1的生成时间表示从噪声走向目标的过程，也不是音频第几秒。

<AudioClockLab />

'''+text[pos:]
        text=text.replace('在报告的双流块里，音频与视觉先共同做自注意力','每个位置先表示成一串数，注意力再决定哪些位置的信息应该互相参考。在报告的双流块里，音频与视觉先共同做自注意力',1)
        begin=text.index('已有Lab143讨论');end=text.index('## 8.',begin)
        text=text[:begin]+'''[参考声音实验](/zh-cn/labs/reference-voice)讨论输入声音与目标内容隔离；[纸船转弯实验](/zh-cn/labs/turning-boat)讨论视频顺序。[Lab153：敲对拍点，保留背景](/zh-cn/labs/beat-preservation)进一步把原创圆点的三次触线与程序短音对应，再要求只改某一次声音，同时保住其他短音和背景。

完整数据包含768世界、6144请求，时间模板按训练/开发/测试隔离。生成指令明确提供类别和幅度；编辑只给原声音与动作。G和E推理目录物理分开，因为E的原声音正好等于同世界G的答案。

两组都是79524参数的小模型：timed保留条件时间，pooled先平均再广播。当前只训练到第6步，连续6步与2+4恢复的完整状态相同。64条主要输出协议全部通过，事件、时刻、幅度、背景与严格成功全部未通过。条件参与了计算、过程能够恢复，不等于模型已经学会配声或编辑。

规则答案和反例用于校准评分器，实际神经输出另行保存并读回。程序短音没有中文词句，不适合拿WER评分，也不能替代自然声音或真人语音质量评测。完整2000步、三个种子及CPU至八GPU已有设计，短程诊断没有提供完整学习结论。

'''+text[end:]
    elif i==1:
        text=text.replace('位置编号也不是物理时间。','Q表示当前位置要查询的信息，K用于匹配，V携带被混合的内容；旋转Q/K与重采样V不是同一个操作。位置编号也不是物理时间。',1)
        text=text.replace('## 4. REPA教的是','下面用Lab153的12fps/50Hz规则画面说明坐标区别。Foley的视觉与同步输入另用8/25fps，不能把这个手算当成上游插值或质量复现。\n\n<AudioClockLab />\n\n## 4. REPA教的是',1)
        text=text.replace('两个零向量不能直接代入这个式子；','例如a=(1,0)、b=(1,0)时损失为−1；把b换成(0,1)时为0。把a整体放大两倍，方向不变，结果仍为−1，所以它没有直接检查幅度是否正确。\n\n两个零向量不能直接代入这个式子；',1)
        text=text.replace('调度器不会自动替模型输出再变号。','调度器不会自动替模型输出再变号。只为算清方向，取一维路径x(σ)=σ：σ从1降到0时，速度是+1，步长是负数，x仍从1走到0。换成t=1−σ后，同一条路径写成x(t)=1−t，速度变−1、步长为正；必须连同路径定义一起看符号。',1)
        text=text.replace('第12页静态画面和频谱不等于实际听音。原创练习将三次图形接触与程序短音对应，再要求只改一个事件、保留背景；完整设计已明确输入视图、训练、恢复与独立文件评分，实际模型和声音质量仍按实施证据记录。','第12页静态画面和频谱不等于实际听音。[Lab153](/zh-cn/labs/beat-preservation)把三次图形触线与程序短音对应，并检查指定修改和背景保留。两组第6步模型的64条主要输出严格成功为0；恢复与文件协议通过，并没有被写成声音质量通过。')
    else:
        text=text.replace('P(\\text{只撤声学})=0.3\\times0.8=0.24,\n\\qquad P(\\text{无条件})=0.20.','P(\\text{只撤声学})=0.3\\times0.8=0.24.\n$$\n\n$$\nP(\\text{无条件})=0.20.')
        text=text.replace('不能只看到2和3不同就说引导强度改变。','例如同一分量c=3、u=1时，3+2×(3−1)=7，1+3×(3−1)也为7。这里c/u是同一状态与时刻下的条件/无条件预测，不是两段完整波形。不能只看到2和3不同就说引导强度改变。',1)
        text=text.replace('## 8. 六个练习','用下面的原创短音对照，把“指定部分达到目标”和“其他部分保留”分别观察。它使用Lab153规则文件和两个第6步小模型，不是AuK或MMAE测评；评分器读取实际WAV，全部适用条件共同决定严格成功。\n\n<AudioEditEvidenceLab />\n\n## 8. 六个练习',1)
    pages.append(text)
lab_text=(D/'lab-body.md').read_text(encoding='utf8')
design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):];design=re.sub(r'^## ','### ',design,flags=re.M)
design=design.replace('；正式实验页待集成。','。').replace('尚未接入正式345篇目录。其余家族、17方向、Datawhale逐篇阅读与全书公开验收继续。','')
lab_text+='\n<details id="full-design"><summary>展开完整实验设计：数据、训练、评分、恢复与CPU至八GPU</summary>\n\n'+design+'\n</details>\n';pages.append(lab_text)
for i,text in enumerate(pages):
    meta={'id':ids[i],'title':titles[i],'description':descriptions[i],'kind':['model','paper','paper','lab'][i],'part':'声音生成与选择性修改','order':[150,157,158,167][i],'sourceChecked':'2026-10-25','prerequisites':[{'id':'course-audio-inputs','title':'声音输入','link':'/zh-cn/course/16-multimodal/audio-inputs'},{'id':'course-flow-matching','title':'Flow Matching','link':'/zh-cn/course/16-multimodal/flow-matching'}],'related':[x for x in ids if x!=ids[i]]+['course-speech-generation-dialogue','course-video-time-evidence','model-hunyuan-video','lab-reference-voice'],'sources':sources}
    if i==0:meta.update(family='Hunyuan',versions=['HunyuanVideo-Foley','AuK','AuK-Flash'],navTitle='混元声音')
    if i in (1,2):meta.update(originalTitle='HunyuanVideo-Foley' if i==1 else 'AuK Technical Report',originalUrl=sources[0 if i==1 else 2]['url'])
    if i==3:meta.update(code='labs/153-beat-preservation/README.md',hardware='CPU短程流程已验证；完整学习与1至8GPU为设计',goals=['按秒对齐音画事件','同时检查修改与保留','恢复完整状态并读取实际文件'])
    write(R/'docs/zh-cn'/(slugs[i]+'.md'),'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text.rstrip()+'\n\n'+links+'\n')

theme=R/'docs/.vitepress/theme/index.js';raw=theme.read_bytes();nl=b'\r\n' if b'\r\n' in raw else b'\n'
for component in ('AudioClockLab','AudioEditEvidenceLab'):
    raw=b"import "+component.encode()+b" from './components/"+component.encode()+b".vue'"+nl+raw
    anchor=b"    app.component('OneParameterLab', OneParameterLab)";assert raw.count(anchor)==1
    raw=raw.replace(anchor,b"    app.component('"+component.encode()+b"', "+component.encode()+b")"+nl+anchor)
theme.write_bytes(raw)
related={
 'course/16-multimodal/audio-inputs.md':['model-hunyuan-audio','lab-beat-preservation'],
 'course/16-multimodal/speech-generation-dialogue.md':['paper-hunyuan-auk'],
 'course/16-multimodal/flow-matching.md':['paper-hunyuan-auk','lab-beat-preservation'],
 'course/16-multimodal/video-time-evidence.md':['paper-hunyuan-foley','lab-beat-preservation'],
 'course/16-multimodal/video-generation.md':['model-hunyuan-audio'],
 'models/hunyuan-video.md':['model-hunyuan-audio','paper-hunyuan-foley'],
 'labs/reference-voice.md':['lab-beat-preservation','paper-hunyuan-auk'],
 'resources/memory-ledger.md':['lab-beat-preservation']}
backlinks=[]
for name,additions in related.items():
    p=R/'docs/zh-cn'/name;before=p.read_bytes();s=before.decode('utf8');match=re.match(r'\A---\r?\n([\s\S]*?)\r?\n---',s);assert match,name
    meta=json.loads(match[1]);old=meta['related'];assert not set(old)&set(additions)
    old_array=re.search(r'"related"\s*:\s*(\[[\s\S]*?\])',match[1]);assert old_array
    new_array=json.dumps(old+additions,ensure_ascii=False,indent=2).replace('\n','\n  ');nl='\r\n' if '\r\n' in match[1] else '\n';new_array=new_array.replace('\n',nl)
    begin=match.start(1)+old_array.start(1);end=match.start(1)+old_array.end(1);after=(s[:begin]+new_array+s[end:]).encode('utf8');p.write_bytes(after)
    assert before[before.index(b'---',4)+3:]==after[after.index(b'---',4)+3:]
    backlinks.append({'path':p.relative_to(R).as_posix(),'before_sha256':sha(before),'after_sha256':sha(after),'related_added':additions,'old_prose_unchanged':True})
write(D/'integration.json',json.dumps({'pages':slugs,'components':['AudioClockLab','AudioEditEvidenceLab'],'backlinks':backlinks,'new_neural_calls':0,'Lab_source_or_results_changed':False},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'pages':4,'related_links_added':sum(map(len,related.values())),'old_prose_preserved':8}))
