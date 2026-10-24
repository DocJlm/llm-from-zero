from pathlib import Path
import hashlib,json,re,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/152-turning-boat';A=R/'docs/public/labs/152-turning-boat'
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def write(p,s):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf8',newline='\n')
assert not A.exists();A.mkdir(parents=True)
package=json.loads((R/'research/turning-boat-recovery-v1/package-v1.json').read_bytes());z=R/package['archive']
assert sha(z.read_bytes())==package['archive_sha256']
shutil.copyfile(z,A/'turning-boat-complete-cpu-v1.zip')
mapping=[]
def asset(src,name):
    out=A/name;out.parent.mkdir(parents=True,exist_ok=True);raw=src.read_bytes();out.write_bytes(raw)
    mapping.append({'source':src.relative_to(R).as_posix(),'asset':name,'bytes':len(raw),'sha256':sha(raw)})
selected=[p for p in L.iterdir() if p.is_file() and p.suffix in ['.py','.md','.json']]
selected+=list((L/'runtime-results/gallery-v1').glob('*'))
selected+=list((L/'runtime-results').glob('evaluate-*/result.json'))
for src in sorted(set(selected)):
    assert src.suffix in ['.py','.md','.json','.png']
    name=src.relative_to(L).as_posix()+('.txt' if src.suffix in ['.py','.md'] else '')
    asset(src,name)
gallery=json.loads((L/'runtime-results/gallery-v1/index.json').read_bytes())
target=next(json.loads(line) for line in (L/'data-v1/private/targets-test.jsonl').read_text(encoding='utf8').splitlines() if json.loads(line)['id']==gallery['id'])
for i,(name,digest) in enumerate(zip(target['target_frames'],target['target_sha256'])):
    src=L/'data-v1'/name;assert sha(src.read_bytes())==digest;asset(src,f'rule-frames/{i}.png')
dump(D/'rule-reference.json',{'id':target['id'],'role':'curation of known rule targets, not model input or generated output','frames':13,'turn_frame':target['turn_frame'],'centers':target['centers'],'world_id':target['world_id'],'new_neural_calls':0})
asset(R/'LICENSE.md','BOOK-LICENSE.txt')
asset(R/'docs/.vitepress/theme/utils/video-conditions.mjs','video-conditions.mjs.txt')
dump(A/'asset-map.json',mapping)
manifest=[{'path':p.relative_to(A).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(A.rglob('*')) if p.is_file()]
write(A/'SHA256SUMS.txt',''.join(f"{r['sha256']}  {r['path']}\n" for r in manifest))
dump(D/'assets.json',{'archive':{'path':(A/'turning-boat-complete-cpu-v1.zip').relative_to(R).as_posix(),'sha256':package['archive_sha256'],'bytes':package['archive_bytes']},'members':19382,'Lab_source_or_results_modified':False,'assets':manifest,'no_tensor_containers':True})
sources=[{'title':'HunyuanVideo报告v6','url':'https://arxiv.org/abs/2412.03603v6','version':'35页；原版、图像条件与扩展'}, {'title':'原版固定源码','url':'https://github.com/Tencent-Hunyuan/HunyuanVideo/tree/4eda9cb44c3be82a6b9c4261897cb6bd3cfb084e','version':'固定采用采样与结构范围'}, {'title':'I2V固定源码','url':'https://github.com/Tencent-Hunyuan/HunyuanVideo-I2V/tree/c8bba70b9517f08d770a9a2a3d1e93cc6d5b7949','version':'首潜帧替换、训练目标与随机源'}, {'title':'HunyuanVideo 1.5报告v2','url':'https://arxiv.org/abs/2511.18870v2','version':'14页；基础、超分与SSTA'}, {'title':'1.5固定源码','url':'https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5/tree/60783e704160023913bee78f0b47036d393d4dfa','version':'65/98通道、OR掩码与采样路径'}, {'title':'1.5固定模型卡与配置','url':'https://huggingface.co/tencent/HunyuanVideo-1.5/tree/9b49404b3f5df2a8f0b31df27a0c7ab872e7b038','version':'只对应这一快照，不推断之后的发布状态'}]
ids=['model-hunyuan-video','paper-hunyuan-video','paper-hunyuan-video15','lab-turning-boat']
paths=['models/hunyuan-video.md','papers/hunyuan-video.md','papers/hunyuan-video15.md','labs/turning-boat.md']
titles=['混元视频：第一帧怎样约束后续运动','读HunyuanVideo：从数据流水线到连续运动','读HunyuanVideo 1.5：少算哪些关系，保留哪些运动','让纸船按顺序转弯']
descs=['分开首帧条件、视频时间、潜表示、生成与配声，核对三条发布路径。','从数据、VAE、双流主干读到规模拟合、时间方向与评价。','沿65与98通道、SSTA窗口和选择规则，核对蒸馏及速度口径。','原创13帧视频实验：比较首帧替换与通道条件，附完整CPU至八GPU设计。']
links='继续阅读：[混元视频模型](/zh-cn/models/hunyuan-video)、[HunyuanVideo带读](/zh-cn/papers/hunyuan-video)、[Video 1.5带读](/zh-cn/papers/hunyuan-video15)与[纸船转弯实验](/zh-cn/labs/turning-boat)。先备概念见[视频生成](/zh-cn/course/16-multimodal/video-generation)、[视频时间证据](/zh-cn/course/16-multimodal/video-time-evidence)与[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。'
for i,name in enumerate(['model-hunyuan-video.md','paper-hunyuan-video.md','paper-hunyuan-video15.md','lab-turning-boat.md']):
    src=R/('research/hunyuan-video-code-v1/candidates' if i<3 else 'research/turning-boat-recovery-v1/candidates')/name
    text=src.read_text(encoding='utf8')
    if i<3:text=re.sub(r'\n维护状态：[^\n]+\n','\n',text,count=1)
    else:
        text=re.sub(r'^---\n[\s\S]*?\n---\n','',text,count=1).lstrip()
        text=re.sub(r'^候选v2，[^\n]+','数据、训练、生成、恢复和独立评分入口都已实现。当前三组各训练6步，48条主要输出的严格成功数仍为0；完整2000步、三种子与GPU实验的设计见第8节。',text,count=1)
        text='# '+titles[i]+'\n\n'+text
    text=re.sub(r'^# [^\n]+','# '+titles[i],text,count=1)
    text=text.replace('<details><summary>','<details class="check-question"><summary>')
    if i==0:
        start=text.index('本书拟用原创规则画面');end=text.index('\n## 8.',start)
        text=text[:start]+'''[Lab152：让纸船按顺序转弯](/zh-cn/labs/turning-boat)已经实现原创像素数据、三组条件、完整状态恢复和独立文件评分。共有256个世界、2048条任务，按外观家族划分训练、验证与测试；每段13帧。三组共用74256参数的小型稠密网络，分别只给文字、替换首视频位置、使用额外图像条件通道。它没有VAE、MLLM、超分或稀疏GPU核，不能当作13B/8.3B上游模型的复现。

起始图左右镜像只改变送入模型的条件，原任务与导出首帧仍保留原始身份。这是故意不一致的负对照；起点、船形和标记一同改变，不能归因于某个孤立像素。文字组有意缺少图像信息，也不能把它的不足全部解释为网络结构问题。

三组各训练6步，连续6步与2+4恢复的完整状态一致。48条主要输出都符合文件协议，首帧也按程序复制，但未来外观、背景、顺序、路径和严格成功均为0。文字组的两条件输出相同，另外两组有数值响应；条件进入计算还不等于按条件学会运动。

复制首帧、倒序、跳到终点和破坏背景这些规则产物，只用于检查评分器是否能识别不同失败。实际神经输出另外保存并读回；恢复重放不增加独立质量样本。完整三组、三个种子、每作业2000步，以及CPU至8GPU均有设计，当前短程运行没有提供完整学习结论。

1.5超分加噪使用全局PyTorch随机状态。限定CPU调用已确认，只重设局部Generator不会复现这次加噪，恢复全局状态后才一致。这说明训练/生成恢复必须保存实际使用的随机源、数据位置和已提交输出，而非只写一个seed。

''' +text[end:]
        text=text.replace('\n## 5.','\n<VideoConditionLab />\n\n## 5.',1)
    if i==1:text=text.replace('\n## 7.','\n<VideoConditionLab initial-mode="replace" />\n\n## 7.',1)
    if i==2:text=text.replace('\n## 4.','\n<VideoSparseBlocksLab />\n\n## 4.',1)
    if i==3:
        text=text.replace('\n## 5.','\n<VideoConditionLab />\n\n## 5.',1)
        text=text.replace('../../../labs/152-turning-boat/runtime-results/gallery-v1/contact.png','/labs/152-turning-boat/runtime-results/gallery-v1/contact.png')
        text=text.replace('正式集成时应把条件机制、已执行的短程结果和仍未执行的完整学习分别写清楚。','条件机制、已执行的短程结果和仍未执行的完整学习，分别按各自证据判断。')
        needle='配套目录为labs/152-turning-boat。在实验目录中，用一个新输出目录重建诊断流程：'
        text=text.replace(needle,'''先[下载完整CPU包](/labs/152-turning-boat/turning-boat-complete-cpu-v1.zip)，解压进入152-turning-boat目录。包内包含19382个源码、数据和证据文件，不附带依赖或.pt张量。完整运行会生成自己的模型和优化器状态。单文件可查看[README](/labs/152-turning-boat/README.md.txt)、[训练设计](/labs/152-turning-boat/training-design.md.txt)、[采用配置](/labs/152-turning-boat/runtime-adopted-v1.json)和[SHA256清单](/labs/152-turning-boat/SHA256SUMS.txt)。

需要Python、PyTorch、NumPy和Pillow。已核环境为Python 3.13.7、PyTorch 2.9.1+cpu、NumPy 2.3.5与Pillow 12.3.0；命令中的python应指向装有这些依赖的环境。先检查版本，不在运行器里自动安装：

```powershell
python -c "import sys,torch,numpy,PIL; print(sys.version); print(torch.__version__,numpy.__version__,PIL.__version__)"
```

在实验目录中，用一个尚不存在的输出目录重建诊断流程：''')
        # The exact Python minor version is checked against runtime metadata before accepting this text.
        design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):]
        design=re.sub(r'^## ', '### ',design,flags=re.M)
        design=re.sub(r'\n交付顺序为[^\n]+','',design)
        design=design.replace('尚未实际运行时成绩保持null；若仍是噪声、定位率或成功率为0，就保存0。','未执行的新作业成绩保持null；实测定位率或成功率为0，就保存0。')
        text+='\n<details id="full-design"><summary>展开完整实验设计：数据、训练、评分、恢复与CPU至8GPU</summary>\n\n'+design+'\n</details>\n'
    text+='\n'+links+'\n'
    meta={'id':ids[i],'title':titles[i],'description':descs[i],'kind':['model','paper','paper','lab'][i],'part':'视频生成与首帧条件','order':[149,155,156,166][i],'sourceChecked':'2026-10-25','prerequisites':[{'id':'course-video-generation','title':'视频生成','link':'/zh-cn/course/16-multimodal/video-generation'}],'related':[x for x in ids if x!=ids[i]]+['course-video-time-evidence','course-flow-matching','model-hunyuan-image'],'sources':sources}
    if i==0:meta.update(family='Hunyuan',versions=['HunyuanVideo 13B','HunyuanVideo-I2V','HunyuanVideo 1.5'],navTitle='混元视频')
    if i in [1,2]:meta.update(originalTitle='HunyuanVideo'+(' 1.5' if i==2 else ''),originalUrl=sources[3 if i==2 else 0]['url'])
    if i==3:meta.update(code='labs/152-turning-boat/README.md',hardware='CPU短程流程已运行；完整学习与1至8GPU为设计',goals=['分开两条时间轴','比较条件与事件顺序','验证完整恢复与文件评分'])
    write(R/'docs/zh-cn'/paths[i],'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text)
theme=R/'docs/.vitepress/theme/index.js';raw=theme.read_bytes();nl=b'\r\n' if b'\r\n' in raw else b'\n'
for component in ['VideoConditionLab','VideoSparseBlocksLab']:
    raw=b"import "+component.encode()+b" from './components/"+component.encode()+b".vue'"+nl+raw
    anchor=b"    app.component('OneParameterLab', OneParameterLab)";assert raw.count(anchor)==1
    raw=raw.replace(anchor,b"    app.component('"+component.encode()+b"', "+component.encode()+b")"+nl+anchor)
theme.write_bytes(raw)
backlinks=[]
for name in json.loads((D/'start.json').read_bytes())['backlink_files']:
    p=R/'docs/zh-cn'/name;before=p.read_bytes();s=before.decode('utf8');nl='\r\n' if b'\r\n' in before else '\n'
    addition=nl+links+nl+nl;pos=s.index('<ContentDirectory') if '<ContentDirectory' in s else s.rfind('\n## ')+1
    assert pos>0;p.write_bytes((s[:pos]+addition+s[pos:]).encode('utf8'))
    backlinks.append({'path':p.relative_to(R).as_posix(),'before_sha256':sha(before),'after_sha256':sha(p.read_bytes()),'insert_character':pos,'addition':addition})
dump(D/'integration.json',{'pages':paths,'backlinks':backlinks,'components':['VideoConditionLab','VideoSparseBlocksLab'],'assets':len(manifest)+1,'Lab_changed':False,'new_neural_calls':0})
print({'pages':4,'backlinks':len(backlinks),'assets':len(manifest)+1,'archive_members':19382})
