from pathlib import Path
import json,re,hashlib,zipfile,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/151-preserve-edits';L=R/'labs/151-preserve-edits'
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def write(p,s):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf8',newline='\n')
assert not A.exists();A.mkdir(parents=True)
old=(L/'README.md').read_bytes();before=D/'before/labs/151-preserve-edits/README.md';before.parent.mkdir(parents=True,exist_ok=True);before.write_bytes(old)
s=old.decode('utf8');needle='三组各4条单步、2条正确中间图第二步、4条真实链式步骤，共18条主要请求；';assert needle in s
s=s.replace(needle,'三组各4条单步，共12条；另有clean组2条正确中间图第二步和4条真实链式步骤，合计18条主要请求；')
s=s.replace('完整学习和正式站点集成继续按设计推进。','完整学习继续按设计推进。')
s=s.replace('正式课程页与交互将在完整CPU流程和包外验收后接入，不把此目录自动计入已验收正式内容。','配套正式阅读页为docs/zh-cn/labs/preserve-edits.md；完整学习矩阵与多GPU仍是设计状态。')
(L/'README.md').write_bytes(s.encode('utf8'))
package=json.loads((R/'research/preserve-edits-recovery-v1/package-workflow-check.json').read_bytes());archive=R/package['archive']['path'];assert sha(archive.read_bytes())==package['archive']['sha256']
members={x['path']:x for x in package['archive_files']};assert len(members)==5223
zipout=A/'preserve-edits-complete-cpu-v1.zip';changes=[]
with zipfile.ZipFile(archive) as zin,zipfile.ZipFile(zipout,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zout:
    assert set(zin.namelist())==set(members)
    for name,rec in members.items():
        raw=zin.read(name);assert sha(raw)==rec['sha256'] and len(raw)==rec['bytes'];current=(L/name).read_bytes()
        if current!=raw:
            assert name=='README.md';changes.append({'path':name,'before_sha256':sha(raw),'after_sha256':sha(current),'reason':'Clarify 12 single outputs plus clean-only 2 oracle-second and 4 rollout steps; link integrated page'})
        info=zipfile.ZipInfo(name,(2026,10,24,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;zout.writestr(info,current)
assert len(changes)==1
mapping=[]
selected=[p for p in L.iterdir() if p.is_file() and p.suffix in ['.py','.md','.json']]
selected += [L/'data-v1/visuals'/n for n in ['samples.png','glyphs.png']]
selected += list((L/'results/gallery-v1').glob('*'))
selected += [L/'results'/n/'result.json' for n in ['data-check-v2','protocol-v2','model-check-v1','score-check-v1','view-check-v1','generation-check-v2','evaluation-check-v2'] if (L/'results'/n/'result.json').exists()]
selected += list((L/'results/evaluation-check-v2').glob('*/result.json'))
selected += list((L/'results/training-check-v1').glob('*/summary.json'))
for src in sorted(set(selected)):
    name=src.relative_to(L).as_posix();dest=name+('.txt' if src.suffix in ['.py','.md','.jsonl','.log'] else '');target=A/dest;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(src.read_bytes());mapping.append({'source':src.relative_to(R).as_posix(),'asset':dest,'bytes':target.stat().st_size,'sha256':sha(target.read_bytes())})
shutil.copyfile(D/'interactive-reference.json',A/'interactive-reference.json');shutil.copyfile(R/'docs/.vitepress/theme/utils/image-generation.mjs',A/'image-generation.mjs.txt');shutil.copyfile(R/'LICENSE',A/'BOOK-LICENSE.txt')
dump(A/'asset-map.json',mapping)
manifest=[]
for p in sorted(A.rglob('*')):
    if p.is_file():manifest.append({'path':p.relative_to(A).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
write(A/'SHA256SUMS.txt',''.join(f"{x['sha256']}  {x['path']}\n" for x in manifest));dump(D/'assets.json',{'archive':{'path':zipout.relative_to(R).as_posix(),'sha256':sha(zipout.read_bytes()),'bytes':zipout.stat().st_size},'members':5223,'changed_from_accepted_package':changes,'assets':manifest,'runtime_source_changed':False,'no_tensors':True})
ids=['model-hunyuan-image','paper-hunyuan-dit','paper-hunyuan-image30','lab-preserve-edits'];paths=['models/hunyuan-image.md','papers/hunyuan-dit.md','papers/hunyuan-image30.md','labs/preserve-edits.md']
sources=[{'title':'HunyuanDiT报告v1','url':'https://arxiv.org/abs/2405.08748v1','version':'2024年25页报告；与仓库v1.2分开'}, {'title':'HunyuanDiT固定源码','url':'https://github.com/Tencent-Hunyuan/HunyuanDiT/tree/bf37693476a86e281006173ddd364debbb3c3624','version':'按采用范围核文本、注意力、位置与预测目标'}, {'title':'HunyuanImage 2.1固定源码','url':'https://github.com/Tencent-Hunyuan/HunyuanImage-2.1/tree/307df8801d176740dafb67b2872c831cb9362cf9','version':'基础与细化VAE、输入重排、文字及采样'}, {'title':'HunyuanImage 3.0报告v3','url':'https://arxiv.org/abs/2509.23951v3','version':'2026-06-26修订，17页'}, {'title':'HunyuanImage 3.0固定源码','url':'https://github.com/Tencent-Hunyuan/HunyuanImage-3.0/tree/6e9113a692a27a0751d82aba3b2015a876646c03','version':'主干、位置、打包、采样；可选Taylor缓存未采用'}]
titles=['混元图像生成：一句要求经过了哪些模型','读HunyuanDiT：长提示怎样进入图像，评价怎样回到数据','读HunyuanImage 3.0：文字与图像共用主干后，哪些规则仍不同','改一格，留住其他格']
descs=['沿HunyuanDiT、Image2.1与3.0检查文字、潜空间、采样和评分。','从双编码、长跳连和位置网格读到数据反馈与评价分母。','逐项分开连续图像目标、文字预测、多图掩码、二维位置和缓存。','用原创四格图比较条件、恢复与保留质量，附完整CPU至八GPU设计。']
links='继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。'
for i,name in enumerate(['model-hunyuan-image.md','paper-hunyuan-dit.md','paper-hunyuan-image30.md','lab-preserve-edits.md']):
    text=(D/name).read_text(encoding='utf8')
    if i<3:
        text=re.sub(r'\n维护状态：[^\n]+\n','\n',text,count=1)
        first,last=text.rsplit('\n## 8.',1);last=last.split('\n\n');questionblock=next(x for x in last if x.startswith('1. '));answers=[]
        for line in questionblock.splitlines():
            m=re.match(r'(\d)\. (.*?？)(.*)',line);assert m,line
            answers.append(f'<details class="check-question"><summary>{m[1]}. {m[2]}</summary>\n\n{m[3]}\n\n</details>')
        text=first+'\n## 8. 六个检查问题\n\n'+'\n\n'.join(answers)+'\n\n'+links+'\n'
    if i==0:text=text.replace('\n## 5.', '\n<ImageLatentPathLab />\n\n## 5.',1)
    if i==1:
        text=text.replace('\n## 4.','\n<ImageLatentPathLab initial-route="dit" />\n\n$$\nx_t=a_tx_0+\\sigma_t\\epsilon,\\quad v_t=a_t\\epsilon-\\sigma_tx_0,\\quad x_0=a_tx_t-\\sigma_tv_t.\n$$\n\n## 4.',1)
        text=text.replace('\n## 5.','\n$$\nu(i)=\\frac S2+\\frac Sh\\left(i-\\frac h2\\right),\\quad v(j)=\\frac S2+\\frac Sh\\left(j-\\frac w2\\right).\n$$\n\n## 5.',1)
    if i==2:text=text.replace('\n## 4.','\n<ImageConditionMaskLab initial-mode="published" />\n\n## 4.',1)
    prereq={'id':'course-unified-multimodal','title':'理解和生成，究竟共享了什么','link':'/zh-cn/course/16-multimodal/unified-multimodal'}
    meta={'id':ids[i],'title':titles[i],'description':descs[i],'kind':['model','paper','paper','lab'][i],'part':'图像生成与条件编辑','order':[148,153,154,165][i],'sourceChecked':'2026-10-24','prerequisites':[prereq],'related':[x for x in ids if x!=ids[i]]+['course-image-diffusion','course-latent-image-generation','course-diffusion-transformer','course-flow-matching'],'sources':sources}
    if i==0:meta.update(family='Hunyuan',versions=['HunyuanDiT','Image 2.1','Image 3.0'],navTitle='混元图像生成')
    if i in [1,2]:meta.update(originalTitle=['','Hunyuan-DiT: A Powerful Multi-Resolution Diffusion Transformer with Fine-Grained Chinese Understanding','HunyuanImage 3.0'][i],originalUrl=sources[0 if i==1 else 3]['url'])
    if i==3:meta.update(code='labs/151-preserve-edits/README.md',hardware='CPU短程诊断已运行；完整学习与1至8GPU为实验设计',goals=['区分目标编辑与保持','验证完整恢复与合法信息路径','按冻结分母评价失败'])
    write(R/'docs/zh-cn'/paths[i],'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text)
theme=R/'docs/.vitepress/theme/index.js';raw=theme.read_bytes();nl=b'\r\n' if b'\r\n' in raw else b'\n'
for component in ['ImageLatentPathLab','ImageConditionMaskLab']:
    raw=b"import "+component.encode()+b" from './components/"+component.encode()+b".vue'"+nl+raw
    anchor=b"    app.component('OneParameterLab', OneParameterLab)";assert anchor in raw;raw=raw.replace(anchor,b"    app.component('"+component.encode()+b"', "+component.encode()+b")"+nl+anchor,1)
theme.write_bytes(raw)
backlinks=[]
for name in json.loads((D/'start.json').read_bytes())['backlink_files']:
    p=R/'docs/zh-cn'/name;old=p.read_bytes();nl='\r\n' if b'\r\n' in old else '\n';s=old.decode('utf8');addition=nl+links+nl+nl
    pos=s.index('<ContentDirectory') if '<ContentDirectory' in s else s.rfind('\n## ')+1
    assert pos>0;p.write_bytes((s[:pos]+addition+s[pos:]).encode('utf8'));backlinks.append({'path':p.relative_to(R).as_posix(),'before_sha256':sha(old),'after_sha256':sha(p.read_bytes()),'insert_character':pos,'addition':addition})
dump(D/'integration.json',{'pages':paths,'backlinks':backlinks,'new_components':['ImageLatentPathLab','ImageConditionMaskLab'],'new_neural_calls':0});print({'pages':4,'assets':len(manifest)+1,'zip_members':5223,'backlinks':len(backlinks)})
