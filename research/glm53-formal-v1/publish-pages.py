from pathlib import Path
import hashlib,json,re,shutil,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
source_code='https://github.com/huggingface/transformers/blob/360d22e2d1183af882ad437bfc74ce3337065f5d/src/transformers/models/glm5_next/modeling_glm5_next.py'
sources=[
 {'title':'GLM-5.3官方发布文章','url':'https://z.ai/blog/glm-5.3','version':'2026年8月快照，完整可见正文与指定图像'},
 {'title':'GLM-5.3-Flash官方发布文章','url':'https://z.ai/blog/glm-5.3-flash','version':'2026年8月快照，完整可见正文与指定图像'},
 {'title':'固定Transformers模型实现','url':source_code,'version':'360d22e2；模型文件累计全文、配置/处理器及选定框架代码；随机小模型检查'},
 {'title':'SAO原报告v1','url':'https://arxiv.org/abs/2607.07508v1','version':'14页全文和14页图像，CC BY 4.0'},
 {'title':'mHC原报告v2','url':'https://arxiv.org/abs/2512.24880v2','version':'19页文字、14页图像覆盖图表公式；arXiv非独占分发许可'}
]
specs=[
 ('research/glm53-primary-v1/model-candidate.md','models/glm53','model-glm53','GLM 5.3与Flash：任务训练与混合架构','model',127,'IndexPoolLab',5),
 ('research/sao-primary-v1/paper-candidate.md','papers/sao','paper-sao','带读SAO：少等一组，怎样把学习信号接稳','paper',139,'ActionCreditLab',6),
 ('research/mhc-primary-v1/paper-candidate.md','papers/mhc','paper-mhc','带读mHC：多路残差为什么要约束混合','paper',140,'MhcMixingLab',6),
 ('labs/133-index-pool/README.md','labs/index-pool','lab-index-pool','先选分组卡片，再回到原位置','lab',147,'IndexPoolLab',3),
 ('labs/134-sao-credit/README.md','labs/sao-credit','lab-sao-credit','观察不是动作：把优势沿正确的链传回去','lab',148,'ActionCreditLab',3),
 ('labs/135-mhc-mixing/README.md','labs/mhc-mixing','lab-mhc-mixing','多路混合保留了什么','lab',149,'MhcMixingLab',5)]
labdirs=['133-index-pool','134-sao-credit','135-mhc-mixing']
stems={'133-index-pool':'indexpool','134-sao-credit':'sao-credit','135-mhc-mixing':'mhc-mixing'}
urls={str((R/src).resolve()):'/zh-cn/'+slug for src,slug,*_ in specs}
urls[str((R/'labs/131-glm5-async-credit/README.md').resolve())]='/zh-cn/labs/glm5-async-credit'
urls[str((R/'research/glm53-pipeline-v1/pipeline-study.md').resolve())]='/zh-cn/models/glm53#vision-pipeline'
assets=[]
for lab in labdirs:
 public=R/'docs/public/labs'/lab;public.mkdir(parents=True,exist_ok=False)
 mapping={'run.py':'run.py.txt','training-design.md':'training-design-v1.txt',
          'cpu-run-v1/results.json':'cpu-reference-v1.json','cpu-run-v1/provenance.json':'cpu-provenance-v1.json'}
 if lab=='133-index-pool':
  mapping.update({'train.py':'train.py.txt','training-run-v1/summary.json':'training-summary-v1.json',
                  'training-run-v1/dataset-manifest.json':'dataset-manifest-v1.json',
                  'figures/gate-results.png':'gate-results.png','figures/gate-results.svg':'gate-results.svg'})
 for src,dest in mapping.items():
  p=R/'labs'/lab/src;b=p.read_bytes();(public/dest).write_bytes(b);urls[str(p.resolve())]=f'/labs/{lab}/{dest}'
 note=('《零基础入门大模型》原创实验；项目package.json声明CC-BY-NC-SA-4.0。\n'
       '本包没有包含上游论文、模型权重或第三方依赖。\n'
       '方法来源：\n'+''.join(x['title']+' '+x['url']+' '+x['version']+'\n' for x in sources)+
       '\n原始数据与执行范围见CPU/训练结果；没有GPU性能或云费用。\n')
 (public/'source-notes-v1.txt').write_bytes(note.encode())
 if lab=='133-index-pool':
  (public/'indexpool-v1.zip').write_bytes((R/'research/indexpool-lab-v1/lab133-indexpool-v1.zip').read_bytes())
 else:
  rows=[]
  with zipfile.ZipFile(public/(stems[lab]+'-v1.zip'),'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
   for p in sorted((R/'labs'/lab).rglob('*')):
    if not p.is_file():continue
    b=p.read_bytes();name=p.relative_to(R/'labs'/lab).as_posix();original=b
    if name=='README.md':
     t=b.decode()
     # Standalone package uses official background URLs for book-only crosslinks.
     t=re.sub(r'\]\((?:\.\./)+research/sao-primary-v1/paper-candidate\.md\)','](https://arxiv.org/abs/2607.07508v1)',t)
     t=re.sub(r'\]\((?:\.\./)+research/mhc-primary-v1/paper-candidate\.md\)','](https://arxiv.org/abs/2512.24880v2)',t)
     t=t.replace('../131-glm5-async-credit/README.md','https://github.com/DocJlm/llm-from-zero/blob/955e3567ea1852577f60bdb5862dd483672d32c3/labs/131-glm5-async-credit/README.md')
     if lab.startswith('135'):
      t=t[:t.index('维护资料另有')]+'相关[固定Flash混合层源码]('+source_code+'#L218)供进一步对照；本包只执行原创矩阵脚本。\n'
     t=t.replace('编号133留给前一批计划中的IndexPool实验，本实验使用134。','')
     if lab.startswith('134'):
      t=t.replace('在仓库根目录，用Python 3运行：','在解压后的lab134目录，用Python 3运行：')
      t=t.replace('python -B -X utf8 labs/134-sao-credit/run.py --out labs/runs/my-sao-credit','python -B -X utf8 run.py --out my-sao-credit')
     b=t.encode()
    info=zipfile.ZipInfo('lab'+lab[:3]+'/'+name,date_time=(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
    rows.append({'member':info.filename,'source':p.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(original).hexdigest(),
                 'member_sha256':hashlib.sha256(b).hexdigest(),'modified_standalone_readme':b!=original})
   for name,b in [('SOURCE-NOTES.txt',note.encode()),('MANIFEST.json',(json.dumps({'files':rows,'manifest_excludes_itself_and_source_notes':True},ensure_ascii=False,indent=2)+'\n').encode())]:
    info=zipfile.ZipInfo('lab'+lab[:3]+'/'+name,date_time=(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
 checks=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in sorted(public.iterdir()))
 (public/'SHA256SUMS.txt').write_bytes(checks.encode())
 for p in sorted(public.iterdir()):
  assets.append({'path':p.relative_to(R).as_posix(),'url':'/'+p.relative_to(R/'docs/public').as_posix(),
                 'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
def links(text,origin):
 def change(m):
  target=m[1]
  if re.match(r'^(https?:|#|/)',target):return m[0]
  base,_,fragment=target.partition('#');p=str((origin.parent/base).resolve())
  if p not in urls:raise ValueError('Unmapped reader link: '+target)
  dest=urls[p]
  if fragment:
   dest=dest.split('#')[0]+('#streams' if 'model-candidate' in base else '#'+fragment)
  return ']('+dest+')'
 return re.sub(r'\]\(([^)]+)\)',change,text)
descriptions=[
 '从任务验证、SAO、IndexPool与四路残差理解Flash混合架构，检查真实配置与多模态路径的适用边界。',
 '区分单rollout与batch、行为概率与当前概率，沿动作链计算GAE并核对DIS和critic的边界。',
 '从两路平均推导双随机混合，区分信息收缩、有限Sinkhorn误差与输入相关权重的Jacobian。',
 '验证因果池化与尾部选择，实际训练1152参数池化门，保留三种子未稳定改善的结果。',
 '用精确分数比较动作链GAE、错误loss mask、终止bootstrap及虚拟组等待。',
 '用精确矩阵、有限归一化与动态权重导数检验残差混合的理论边界。']
rows=[]
for idx,(src,slug,id,title,kind,order,component,before_section) in enumerate(specs):
 p=R/src;s=p.read_bytes().decode().replace('\r\n','\n')
 s=re.sub(r'^# .+', '# '+title,s,count=1)
 if kind=='model':
  s=re.sub(r'^> 制作候选稿；.*\n','本文按2026年8月发布资料及2026-10-22固定实现讨论这两条演进；先读[GLM 5.1到5.2](/zh-cn/models/glm51-glm52)。\n',s,flags=re.M)
  s=s.replace('## 5. 线性状态和四路残差怎样配合','## 5. 线性状态和四路残差怎样配合 {#streams}')
  s=s.replace('## 6. 看到媒体标记，不等于模型已经看见图像','## 6. 看到媒体标记，不等于模型已经看见图像 {#vision-pipeline}')
  s=s.replace('[配置、缓存与视觉链路伴读](../glm53-pipeline-v1/pipeline-study.md)给出了完整的例子与检查范围。','下面沿一个小输入把这条链路接起来。')
  extra='''一张112×112的RGB图，空间patch为14×14，得到8×8网格；每2×2空间块合并，成为16个语言侧视觉位置。静态图在时间维复制以匹配两帧卷积输入，这不表示提供了两张独立图片。

再输入三帧预解码视频，并明确给出2fps和原帧位置。为了两帧一组，末帧补一次，形成2×8×8网格，共32个视觉位置。处理器在每组片段后写时间戳；展开后的视觉位置使用image标记，外层视频起止区间把它们标为视频。这个例子的单束生成通过；多束复制却仍按已经消失的原video标记计数，得到空特征列表并报错。故障属于固定后端的复制路径，不能当成模型语义能力结论。

固定配置里还有一个容易误判的名字：deepseek_sparse_attention。模型自己的前向用indexed_attention作键，但通用配置基类会在初始化末尾迁移旧名。两份Flash发布配置、两种真实加载入口都得到34层线性与11层索引。只搜索子类而漏掉父类，会把已经接通的路径误判为缺失。[通用配置映射](https://github.com/huggingface/transformers/blob/360d22e2d1183af882ad437bfc74ce3337065f5d/src/transformers/configuration_utils.py#L93)

随机小模型检查还比较了整段输入与带缓存分段输入：长度65、66、129跨过64词计算块，有效位置最大logits差约1.05e−7。线性状态形状保持固定，索引层主潜变量及逐词索引状态随长度增长。它们证明这几个数据流检查通过，没有加载发布权重，也没有测GPU吞吐、真实媒体理解或任意解码策略。

'''
  s=s.replace('## 7. 比较之前，先对齐分母和版本',extra+'## 7. 比较之前，先对齐分母和版本')
 elif id=='paper-sao':s=s.replace('> 候选稿，未接正式网页。原文：','原文：')
 elif id=='paper-mhc':
  s=re.sub(r'^> 带读候选，.*\n','原文为[mHC，2512.24880v2](https://arxiv.org/abs/2512.24880v2)，19页。先读[残差与归一化](/zh-cn/course/06-transformer/residual-normalization-ffn)，再用[Lab135](/zh-cn/labs/mhc-mixing)把矩阵性质与输入相关导数分开检查。\n',s,flags=re.M)
 if kind=='lab':
  lab=labdirs[idx-3];base='/labs/'+lab;zipname=stems[lab]+'-v1.zip'
  para=f'下载[Lab{lab[:3]}完整练习包]({base}/{zipname})，解压后进入lab{lab[:3]}目录，再运行下面的命令。可单独查看[程序文本]({base}/run.py.txt)、[CPU结果]({base}/cpu-reference-v1.json)、[来源说明]({base}/source-notes-v1.txt)与[校验值]({base}/SHA256SUMS.txt)。\n\n'
  target='## 3. 从一个命令开始' if lab.startswith('133') else ('## 1. 运行与输出' if lab.startswith('134') else '## 1. 运行一个不需要模型的实验')
  s=s.replace(target+'\n\n',target+'\n\n'+para)
  s=s.replace('编号133留给前一批计划中的IndexPool实验，本实验使用134。','')
  if lab.startswith('134'):
   s=s.replace('在仓库根目录，用Python 3运行：','在解压后的lab134目录，用Python 3运行：')
   s=s.replace('python -B -X utf8 labs/134-sao-credit/run.py --out labs/runs/my-sao-credit','python -B -X utf8 run.py --out my-sao-credit')
  if lab.startswith('135'):
   s=s[:s.index('维护资料另有')]+'配套[GLM专题](/zh-cn/models/glm53#streams)解释四路残差在模型中的位置；本脚本的矩阵计算与框架小模型检查分别记账。\n'
 s=s.replace('SAO候选带读','SAO带读').replace('mHC带读候选','mHC带读').replace('GLM候选中的四路残差','GLM专题中的四路残差').replace('GLM候选讲解','GLM专题')
 s=links(s,p)
 needle=f'## {before_section}.'
 assert needle in s;s=s.replace(needle,f'<{component} />\n\n'+needle,1)
 prereq={'id':'course-causal-attention','title':'亲手算一次因果Attention','link':'/zh-cn/course/06-transformer/causal-attention'}
 if 'sao' in id:prereq={'id':'course-ppo-clipping','title':'PPO究竟截断了什么','link':'/zh-cn/course/11-reinforcement/ppo-clipping'}
 if 'mhc' in id:prereq={'id':'course-residual-normalization-ffn','title':'残差、归一化与前馈网络','link':'/zh-cn/course/06-transformer/residual-normalization-ffn'}
 meta={'id':id,'title':title,'description':descriptions[idx],'kind':kind,
       'part':'开放权重模型的现代演进' if kind=='model' else '训练过程与实验方法' if kind=='paper' else '开放模型与研究实验',
       'order':order,'sourceChecked':'2026-10-23','prerequisites':[prereq],
       'related':[x[2] for x in specs if x[2]!=id],'sources':[sources[i] for i in [[0,1,2,3,4],[3],[4,2,1],[1,2],[3],[4,2]][idx]]}
 if kind=='model':meta.update(family='GLM',versions=['GLM-5.3','GLM-5.3-Flash'],navTitle='GLM 5.3与Flash')
 if kind=='paper':
  meta['originalUrl']='https://arxiv.org/abs/'+('2607.07508v1' if id=='paper-sao' else '2512.24880v2')
  meta['originalTitle']='Single-Rollout Asynchronous Optimization for Agentic Reinforcement Learning' if id=='paper-sao' else 'mHC: Manifold-Constrained Hyper-Connections'
 if kind=='lab':meta.update(code=src,hardware='CPU；单GPU与多GPU扩展方案另列',goals=[descriptions[idx]])
 target=R/'docs/zh-cn'/(slug+'.md');assert not target.exists()
 target.write_bytes(('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+s).encode())
 rows.append({'path':target.relative_to(R).as_posix(),'id':id,'sections':len(re.findall(r'^## ',s,re.M)),'answers':s.count('<details>'),'component':component})
p=R/'docs/.vitepress/theme/index.js';old=p.read_bytes();s=old.decode();nl='\r\n' if '\r\n' in s else '\n'
s=s.replace("import './style.css'","import './style.css'"+nl+"import './branch-labs.css'")
for component in ['IndexPoolLab','ActionCreditLab','MhcMixingLab']:
 s=s.replace("import Layout from './Layout.vue'",f"import {component} from './components/{component}.vue'"+nl+"import Layout from './Layout.vue'")
 s=s.replace("    app.component('ChapterIntroduction', ChapterIntroduction)",f"    app.component('{component}', {component})"+nl+"    app.component('ChapterIntroduction', ChapterIntroduction)")
p.write_bytes(s.encode())
p=R/'docs/zh-cn/models/glm51-glm52.md';s=p.read_bytes().decode()
s=s.replace('后续5.3等分支另行研究。','后续的任务训练与混合架构见[GLM 5.3与Flash](/zh-cn/models/glm53)。')
p.write_bytes(s.encode())
(D/'pages.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode())
(D/'public-assets.json').write_bytes((json.dumps(assets,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'formal_pages':rows,'public_assets':len(assets)},ensure_ascii=False))
