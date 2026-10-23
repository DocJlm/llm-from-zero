from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/142-music-hierarchy';A=R/'docs/public/labs/142-music-hierarchy';assert not A.exists();A.mkdir(parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):assert not p.exists();p.write_text(s,encoding='utf8',newline='\n')
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
mapping={};assets=[]
for rel in [x['path'] for x in json.loads((L/'MANIFEST.json').read_bytes())['files']]+['MANIFEST.json']:
 p=Path(rel)
 if len(p.parts)==1:name=p.name+'.txt' if p.suffix=='.py' else p.stem+'-v1.txt' if p.suffix=='.md' else 'MANIFEST-v1.json' if p.name=='MANIFEST.json' else p.name
 else:name='--'.join(p.parts)+('.txt' if p.suffix=='.jsonl' else '')
 assert name not in mapping.values();mapping[rel]=name;src=L/rel;dest=A/name;dest.write_bytes(src.read_bytes());assets.append({'path':dest.relative_to(R).as_posix(),'original':src.relative_to(R).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest)})
extra=[('research/music-hierarchy-lab-v1/lab142-music-hierarchy-v1.zip','music-hierarchy-v1.zip'),('research/minimax-music3-primary-v1/contract-checks-v2.json','primary-contract-checks-v2.json'),('research/music-hierarchy-lab-v1/cli-resume-check.json','cli-resume-check-v1.json'),('research/music-hierarchy-lab-v1/causality-diagnostic.json','causality-diagnostic-v1.json'),('research/minimax-music3-formal-v1/arithmetic-reference.json','interactive-arithmetic-reference-v1.json'),('docs/.vitepress/theme/utils/music-hierarchy.mjs','interactive-arithmetic.mjs.txt')]
for rel,name in extra:
 src=R/rel;dest=A/name;dest.write_bytes(src.read_bytes());assets.append({'path':dest.relative_to(R).as_posix(),'original':rel,'bytes':dest.stat().st_size,'sha256':sha(dest)})
write(A/'SHA256SUMS.txt',''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in assets));assets.append({'path':(A/'SHA256SUMS.txt').relative_to(R).as_posix(),'original':'generated checksums','bytes':(A/'SHA256SUMS.txt').stat().st_size,'sha256':sha(A/'SHA256SUMS.txt')})
write(D/'published-assets.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n');write(D/'asset-mapping.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n');prefix='/labs/142-music-hierarchy/'
sources=[{'title':'Music3固定模型卡与配置','url':'https://huggingface.co/MiniMaxAI/MiniMax-Music3/tree/fbdf52fbaaca799592917417eb05f1899f1255ec','version':'HF卡235行、配置与许可已读；能力说明/程序预算/输出格式分开'},
 {'title':'Music3发布稿','url':'https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model','version':'技术段落与所列案例行段选读；Qwen3.5与模型卡Qwen3差异保留；音频未作听评'},
 {'title':'固定Diffusers实现','url':'https://github.com/huggingface/diffusers/tree/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_music3','version':'七个Music3模块全读；574隔离检查明确替身，不称完整模型运行'},
 {'title':'固定端口文档','url':'https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/docs/source/en/api/pipelines/minimax_music3.md','version':'原生44.1kHz与服务32kHz重采样、实际部署方式和步数合同'},
 {'title':'Music3代码仓库固定说明','url':'https://github.com/MiniMax-AI/MiniMax-Music3/tree/945655064d59b98004dd70002e7eb5c8c6e11373','version':'GitREADME与HF逐段映射去重及差异阅读；两卡参考拓扑不等同所有后端'}]
for kind,slug,identity,title,order in [('model','models/minimax-music3','model-minimax-music3','MiniMax Music3：先决定下一帧，再补齐这一帧',134),('lab','labs/music-hierarchy','lab-music-hierarchy','Lab142：一拍八层，怎样接成一段声音',156)]:
 pre=[{'id':'course-audio-inputs','title':'声音怎样变成模型输入','link':'/zh-cn/course/16-multimodal/audio-inputs'},{'id':'course-flow-matching','title':'从噪声走向数据，速度该怎样学习','link':'/zh-cn/course/16-multimodal/flow-matching'}] if kind=='model' else [{'id':'model-minimax-music3','title':'MiniMax Music3：层次音乐生成','link':'/zh-cn/models/minimax-music3'}]
 meta={'id':identity,'title':title,'description':'把时间帧、码本深度、连续隐藏态与分窗拼接分别算清，再用原创材料检查。','kind':kind,'part':'多模态生成模型' if kind=='model' else '开放模型与研究实验','order':order,'sourceChecked':'2026-10-23','prerequisites':pre,'related':['lab-music-hierarchy'] if kind=='model' else ['model-minimax-music3'],'sources':sources}
 if kind=='model':
  meta.update(family='MiniMax',versions=['MiniMax-Music3'],navTitle='MiniMax Music3音乐生成');text=(R/'research/music-hierarchy-lab-v1/model-candidate.md').read_text(encoding='utf8')
  text=text.replace('](../../labs/142-music-hierarchy/training-design.md)','](/zh-cn/labs/music-hierarchy#full-design)').replace('](../../labs/142-music-hierarchy/README.md)','](/zh-cn/labs/music-hierarchy)')
  text=once(text,'## 1. 写出歌词，还没有写出演奏方法','先读[音频输入](/zh-cn/course/16-multimodal/audio-inputs)与[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)，再沿下面的完整生成路径核对。\n\n## 1. 写出歌词，还没有写出演奏方法')
  text=once(text,'## 3. 时间向前走，码本向深处补','## 3. 时间向前走，码本向深处补 {#time-and-depth}')
  text=once(text,'## 4. 合成器拿到的并不只是八个整数','<MusicHierarchyLab />\n\n## 4. 合成器拿到的并不只是八个整数')
  text=once(text,'## 5. 长歌分块以后，交界处不能随手拼接','## 5. 长歌分块以后，交界处不能随手拼接 {#overlap-crops}')
  text=once(text,'## 6. 三十步，为什么可能需要六十次预测','<MusicWindowLab />\n\n## 6. 三十步，为什么可能需要六十次预测')
  text=once(text,'## 8. 六个自查问题','交互的[独立算术参考]('+prefix+'interactive-arithmetic-reference-v1.json)与[计算源码]('+prefix+'interactive-arithmetic.mjs.txt)可逐项核对。\n\n## 8. 六个自查问题')
 else:
  meta.update(code='labs/142-music-hierarchy/README.md',hardware='标准库CPU；可选NumPy/PyTorch/Pillow；完整CPU至8GPU设计',goals=['区分时间和码本深度的因果性','检查训练集码本拟合与数据划分','核对跨窗裁切、梯度和恢复'])
  text=(L/'README.md').read_text(encoding='utf8');text=once(text,'## 1. 先把同一个短动机换一种演奏方式','先读[Music3专题](/zh-cn/models/minimax-music3)，再用原创数据把每一步展开。\n\n## 1. 先把同一个短动机换一种演奏方式')
  text=once(text,'## 2. 世界整体分组，两份描述不会变成两个独立样本','下载[Lab142完整练习包]('+prefix+'music-hierarchy-v1.zip)，用[SHA256清单]('+prefix+'SHA256SUMS.txt)核对；也可查看[独立说明]('+prefix+mapping['README.md']+')及[来源与许可]('+prefix+mapping['SOURCES.md']+')。以下命令在解压后的目录执行。\n\n## 2. 世界整体分组，两份描述不会变成两个独立样本')
  text=once(text,'## 4. 时间向前走，深度也要遵守先后','可查看[实际拟合码本与80轮记录]('+prefix+mapping['codebooks-v1/codebooks.json']+')、[逐世界量化误差]('+prefix+mapping['codebooks-v1/quantization.json']+')和[独立校验结果]('+prefix+mapping['codebook-check-v1/results.json']+')。\n\n## 4. 时间向前走，深度也要遵守先后 {#causal-prefix}')
  text=once(text,'## 5. 一个交界处有四种不同操作','<MusicHierarchyLab />\n\n[模型诊断结果]('+prefix+mapping['model-check-v2/results.json']+')、[浮点差异复现]('+prefix+'causality-diagnostic-v1.json)和[CLI恢复对照]('+prefix+'cli-resume-check-v1.json)分别保留各自范围。\n\n## 5. 一个交界处有四种不同操作 {#overlap-crops}')
  text=once(text,'## 6. 先核对程序信号，再安排听评','<MusicWindowLab />\n\n[窗口逐项结果]('+prefix+mapping['reference-v1/window-examples.json']+')和[参考程序]('+prefix+mapping['reference.py']+')可离线核对。\n\n## 6. 先核对程序信号，再安排听评')
  text=text.replace('](material-v1/waveform.png)',']('+prefix+mapping['material-v1/waveform.png']+')')
  text=once(text,'示例W0000为90BPM','<audio controls preload="none" :src="withBase(\''+prefix+mapping['material-v1/motif.wav']+'\')" aria-label="Lab142原创程序信号，非神经模型生成" style="width:100%;max-width:100%"></audio>\n\n可直接下载[原创WAV]('+prefix+mapping['material-v1/motif.wav']+')与[完整解码数值检查]('+prefix+mapping['material-check-v1/results.json']+')。\n\n示例W0000为90BPM')
  text=once(text,'## 7. 完整训练入口与实际小结果分开','## 7. 完整训练入口与实际小结果分开 {#full-design}')
  text=text.replace('[training-design.md](training-design.md)','[独立八节设计]('+prefix+mapping['training-design.md']+')')
  design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):].replace('## ','### ')
  design=design.replace('正式页交互/下载/浏览器验收后续完成；','').replace('完整训练和GPU是资源具备后的可选执行，不能因为提供了设计就假称跑完，也不新增为本书的强制发布门槛。','完整训练和GPU路线应在资源与记录条件具备后执行，并分别保存结果；不能用短诊断代替完整训练。').replace('旧音频确认不充作本实验试听证据。','不同材料的试听记录不能相互替代。')
  text=once(text,'## 8. 六个自查问题',design+'\n## 8. 六个自查问题')
  text="<script setup>\nimport { withBase } from 'vitepress'\n</script>\n\n"+text
 write(R/'docs/zh-cn'/Path(slug+'.md'),'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text)
p=R/'docs/.vitepress/theme/index.js';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
s=once(s,"import AvClockLab from './components/AvClockLab.vue'","import AvClockLab from './components/AvClockLab.vue'"+nl+"import MusicHierarchyLab from './components/MusicHierarchyLab.vue'"+nl+"import MusicWindowLab from './components/MusicWindowLab.vue'")
s=once(s,"    app.component('AvClockLab', AvClockLab)","    app.component('AvClockLab', AvClockLab)"+nl+"    app.component('MusicHierarchyLab', MusicHierarchyLab)"+nl+"    app.component('MusicWindowLab', MusicWindowLab)");p.write_bytes(s.encode())
notes={'models/index.md':'[MiniMax Music3](./minimax-music3)把时间帧和码本深度分开，再用连续隐藏状态与分窗Flow合成声音。','labs/index.md':'[Lab142：层次音乐实验](./music-hierarchy)用原创动机、训练集RVQ与小模型检查深度因果性和跨窗裁切。','models/minimax-h3.md':'继续看[Music3](/zh-cn/models/minimax-music3)：联合音画与层次音乐生成采用不同序列组织，去噪步数和调用次数也要分别核对。','course/16-multimodal/audio-inputs.md':'在[Music3专题](/zh-cn/models/minimax-music3#time-and-depth)与[Lab142](/zh-cn/labs/music-hierarchy)里，同一时间帧可以有八码本层；位深、采样率、语义帧率和潜在帧率是不同量。','course/16-multimodal/flow-matching.md':'[Music3专题](/zh-cn/models/minimax-music3#overlap-crops)把Flow用于重叠音乐窗口；[Lab142](/zh-cn/labs/music-hierarchy#full-design)核对跨窗状态、全局损失分母和完整实验路线。'}
for rel,note in notes.items():
 p=R/'docs/zh-cn'/rel;s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';marker=nl+'<ContentDirectory' if rel.endswith('/index.md') else nl+'## 8.';assert marker in s,rel;s=s.replace(marker,nl+note+nl+marker,1);p.write_bytes(s.encode())
print(json.dumps({'new_pages':2,'widgets':2,'assets':len(assets),'checksums':len(assets)-1}))
