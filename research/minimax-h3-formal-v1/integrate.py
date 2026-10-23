from pathlib import Path
import json,hashlib,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/141-av-layout';A=R/'docs/public/labs/141-av-layout'
assert not A.exists()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)
def write(p,s):
    assert not p.exists(),p
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf8',newline='\n')
A.mkdir(parents=True);mapping={};assets=[]
for rel in [x['path'] for x in json.loads((L/'MANIFEST.json').read_bytes())['files']]+['MANIFEST.json']:
    p=Path(rel)
    if len(p.parts)==1:name=p.name+'.txt' if p.suffix=='.py' else p.stem+'-v1.txt' if p.suffix=='.md' else 'MANIFEST-v1.json' if p.name=='MANIFEST.json' else p.name
    else:name='--'.join(p.parts)+('.txt' if p.suffix=='.jsonl' else '')
    assert name not in mapping.values();mapping[rel]=name;src=L/rel;dest=A/name;dest.write_bytes(src.read_bytes())
    assets.append({'path':dest.relative_to(R).as_posix(),'original':src.relative_to(R).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest)})
extras=[('research/av-layout-lab-v1/lab141-av-layout-v1.zip','av-layout-v1.zip'),('research/av-layout-lab-v1/upstream-check.json','upstream-check-v1.json'),('research/av-layout-lab-v1/checkpoint-alias-regression.json','checkpoint-alias-regression-v1.json'),('research/minimax-h3-formal-v1/arithmetic-reference.json','interactive-arithmetic-reference-v1.json'),('docs/.vitepress/theme/utils/av-layout.mjs','interactive-arithmetic.mjs.txt')]
for rel,name in extras:
    src=R/rel;dest=A/name;dest.write_bytes(src.read_bytes());assets.append({'path':dest.relative_to(R).as_posix(),'original':rel,'bytes':dest.stat().st_size,'sha256':sha(dest)})
write(A/'SHA256SUMS.txt',''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in assets))
assets.append({'path':(A/'SHA256SUMS.txt').relative_to(R).as_posix(),'original':'generated checksums','bytes':(A/'SHA256SUMS.txt').stat().st_size,'sha256':sha(A/'SHA256SUMS.txt')})
write(D/'published-assets.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n');write(D/'asset-mapping.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
prefix='/labs/141-av-layout/'
sources=[{'title':'Hailuo02原文','url':'https://www.minimax.io/news/minimax-hailuo-02','version':'NCR历史机制；作者效率数字按其比较条件解释'},
 {'title':'H3发布原文','url':'https://www.minimax.io/blog/minimax-h3','version':'Context-IR、Base与Regenerate-2K分开'},
 {'title':'H3固定模型卡与配置','url':'https://huggingface.co/MiniMaxAI/MiniMax-H3/tree/42ed227ee7df40d41602854ae760620d6eb651fe','version':'FL2VA/Ref2VA与开放Base边界；语义、视频和音频编码配置'},
 {'title':'Diffusers0.40.0固定实现','url':'https://github.com/huggingface/diffusers/tree/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_h3','version':'采用几何、预处理、Ref2VA、编码与时间行段；不声称整库通读'},
 {'title':'固定双模态调度器','url':'https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/schedulers/scheduling_minimax_h3.py','version':'干净端t=1、shift12/3与网格点/主干调用计数'}]
pre=[{'id':'course-video-generation','title':'怎样让生成的画面连续发生','link':'/zh-cn/course/16-multimodal/video-generation'},{'id':'course-audio-inputs','title':'声音怎样变成模型输入','link':'/zh-cn/course/16-multimodal/audio-inputs'},{'id':'course-flow-matching','title':'从噪声走向数据，速度该怎样学习','link':'/zh-cn/course/16-multimodal/flow-matching'}]
for kind,slug,identity,title,order in [('model','models/minimax-h3','model-minimax-h3','MiniMax H3：画面和声音怎样共用一条生成序列',133),('lab','labs/av-layout','lab-av-layout','Lab141：图、动作和声音排在一起以后',155)]:
    meta={'id':identity,'title':title,'description':'分开参考角色、潜在几何与双模态时钟，用固定源码和原创实验核对每一条路径。','kind':kind,'part':'多模态生成模型' if kind=='model' else '开放模型与研究实验','order':order,'sourceChecked':'2026-10-23','prerequisites':pre if kind=='model' else [{'id':'model-minimax-h3','title':'MiniMax H3：音画联合生成','link':'/zh-cn/models/minimax-h3'}],'related':['lab-av-layout'] if kind=='model' else ['model-minimax-h3'],'sources':sources}
    if kind=='model':
        meta.update(family='MiniMax',versions=['Hailuo02','Hailuo2.3','MiniMax-H3'],navTitle='MiniMax H3音画生成')
        text=(R/'research/av-layout-lab-v1/model-candidate.md').read_text(encoding='utf8')
        text=text.replace('先修可回到主线的视频表示、音频表示、扩散与Flow Matching章节。','先修可回到[视频生成](/zh-cn/course/16-multimodal/video-generation)、[音频表示](/zh-cn/course/16-multimodal/audio-inputs)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。')
        text=text.replace('](../../labs/141-av-layout/README.md)','](/zh-cn/labs/av-layout)')
        text=once(text,'## 5. 十秒视频为什么不一定直接对应240帧','## 5. 十秒视频为什么不一定直接对应240帧 {#frame-alignment}')
        text=once(text,'## 6. 排在一条序列里，不表示按一个时钟变化','<AvClockLab />\n\n## 6. 排在一条序列里，不表示按一个时钟变化 {#reference-order}')
        text=once(text,'还要分清**视频中的时间**和**去噪进度**。','<AvReferenceLab />\n\n还要分清**视频中的时间**和**去噪进度**。')
        text=once(text,'## 8. 用六个问题检查自己是否区分了这些层次','[独立算术参考]('+prefix+'interactive-arithmetic-reference-v1.json)和[交互计算源码]('+prefix+'interactive-arithmetic.mjs.txt)可核对；接着做[Lab141](/zh-cn/labs/av-layout)，从原创小车条件检查数据、梯度与恢复。\n\n## 8. 用六个问题检查自己是否区分了这些层次')
    else:
        meta.update(code='labs/141-av-layout/README.md',hardware='标准库CPU；可选PyTorch/Pillow；完整CPU至8GPU设计',goals=['核对参考顺序、编号与潜在行','区分播放时间和去噪进度','验证两模态梯度与检查点恢复'])
        text=(L/'README.md').read_text(encoding='utf8')
        text=once(text,'## 1. 先给小车安排一次有声音的经过','先读[H3专题](/zh-cn/models/minimax-h3)，再把参考角色、序列行和时间变成可运行检查。\n\n## 1. 先给小车安排一次有声音的经过')
        text=once(text,'在解压后的实验目录执行，每次使用新的输出目录：','下载[Lab141完整练习包]('+prefix+'av-layout-v1.zip)，用[SHA256清单]('+prefix+'SHA256SUMS.txt)核对。可先看[独立说明]('+prefix+mapping['README.md']+')和[来源与许可]('+prefix+mapping['SOURCES.md']+')。在解压后的实验目录执行，每次使用新的输出目录：')
        text=once(text,'## 4. 一个视频声轨会改变后面的音频编号','## 4. 一个视频声轨会改变后面的音频编号 {#reference-order}')
        text=once(text,'## 5. 小模型检查的是梯度与恢复','<AvReferenceLab />\n\n可下载[布局行表]('+prefix+mapping['reference-v1/example-layout.json']+')、[时间行表]('+prefix+mapping['reference-v1/example-timesteps.json']+')和[数学参考源码]('+prefix+mapping['reference.py']+')。\n\n## 5. 小模型检查的是梯度与恢复 {#gradient-restore}')
        text=once(text,'## 6. 看看输入材料，核对它的时间','[最终诊断结果]('+prefix+mapping['model-check-v2/results.json']+')和[共享状态修复对照]('+prefix+'checkpoint-alias-regression-v1.json)保留实际数值。\n\n## 6. 看看输入材料，核对它的时间')
        text=text.replace('](material-v1/contact-sheet.png)',']('+prefix+mapping['material-v1/contact-sheet.png']+')')
        text=once(text,'## 7. 从接口小检查走向完整实验','可下载[首帧]('+prefix+mapping['material-v1/first.png']+')、[外观图]('+prefix+mapping['material-v1/appearance.png']+')与[原创参考WAV]('+prefix+mapping['material-v1/sound.wav']+')；完整124帧保存在练习包中。\n\n<AvClockLab />\n\n## 7. 从接口小检查走向完整实验 {#full-design}')
        text=text.replace('[training-design.md](training-design.md)','[独立八节设计]('+prefix+mapping['training-design.md']+')')
        design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):].replace('## ','### ')
        a=design.index('### 8. 交付与验收')
        design=design[:a]+'''### 8. 运行前后怎样逐项核对

运行前锁定来源、数据划分、世界与请求身份、参数和计算预算；新结果写入新目录，保留失败。完成后分别报告算术、材料校验、有限梯度恢复、完整训练、真实H3推理、GPU并行和听辨状态。三步恢复成功不能代替训练完成，波形有能量不能代替真实听辨。

便携包包含原创生成器、校验器、数学参考、微型训练/采样入口、资源估算和实际小结果。包内没有上游快照、模型权重、依赖或凭据。先完成零依赖部分，再按实验路线准备PyTorch或媒体处理环境；已有输出拒绝覆盖。3000步三seed、H3生成与GPU路线按各自配置执行，结果表只填写实际产生的观察。
'''
        text=once(text,'## 8. 六个自查问题',design+'\n## 8. 六个自查问题')
    write(R/'docs/zh-cn'/Path(slug+'.md'),'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text)
p=R/'docs/.vitepress/theme/index.js';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
s=once(s,"import ProbabilityMergeLab from './components/ProbabilityMergeLab.vue'","import ProbabilityMergeLab from './components/ProbabilityMergeLab.vue'"+nl+"import AvReferenceLab from './components/AvReferenceLab.vue'"+nl+"import AvClockLab from './components/AvClockLab.vue'")
s=once(s,"    app.component('ProbabilityMergeLab', ProbabilityMergeLab)","    app.component('ProbabilityMergeLab', ProbabilityMergeLab)"+nl+"    app.component('AvReferenceLab', AvReferenceLab)"+nl+"    app.component('AvClockLab', AvClockLab)");p.write_bytes(s.encode())
notes={'models/index.md':'[MiniMax H3](./minimax-h3)把参考图片、视频和声音放进同一条序列，核对开放Base、潜在几何与双模态去噪。','labs/index.md':'[Lab141：音画条件与布局](./av-layout)用原创小车世界检查素材顺序、时钟、两模态梯度与恢复。','models/minimax-m3.md':'接着读[H3音画生成](/zh-cn/models/minimax-h3)，区分理解多模态输入与联合生成视频、声音的不同路径。','course/16-multimodal/video-generation.md':'[H3专题](/zh-cn/models/minimax-h3#frame-alignment)展示实际分块帧数边界；[Lab141](/zh-cn/labs/av-layout)把音画条件与位置时钟逐行核对。','course/16-multimodal/audio-inputs.md':'在[H3音画生成](/zh-cn/models/minimax-h3#reference-order)中，左右声道共享编码器参数但仍保留各自的序列行；[Lab141](/zh-cn/labs/av-layout)用原创提示音检查它们的身份与时间。','course/16-multimodal/flow-matching.md':'[H3专题](/zh-cn/models/minimax-h3)用一次主干同时预测两模态速度；[Lab141](/zh-cn/labs/av-layout#full-design)给出分模态损失分母、调度网格和完整实验路线。'}
for rel,note in notes.items():
    p=R/'docs/zh-cn'/rel;raw=p.read_bytes();s=raw.decode();nl='\r\n' if '\r\n' in s else '\n'
    marker=nl+'<ContentDirectory' if rel.endswith('/index.md') else nl+'## 8.'
    if marker not in s:
        matches=list(re.finditer(r'\n## .*',s));assert matches,rel;pos=matches[-1].start();pos=pos-1 if s[pos-1:pos]=='\r' else pos
    else:pos=s.index(marker)
    p.write_bytes((s[:pos]+nl+note+nl+s[pos:]).encode())
print(json.dumps({'new_pages':2,'widgets':2,'assets':len(assets),'checksums':len(assets)-1}))
