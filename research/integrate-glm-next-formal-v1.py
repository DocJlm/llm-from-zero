from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[1];D=R/'research/glm-next-formal-v1';S=R/'research/glm-next-primary-v1'
def new(name,text):
 p=R/name;assert not p.exists();p.write_bytes(text.encode())
def edit(name,fn):
 p=R/name;old=p.read_bytes();backup=D/'before'/name
 if not backup.exists():backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(old)
 text=old.decode();changed=fn(text);assert changed!=text,name;p.write_bytes(changed.encode())
ids={'model':'model-glm51-glm52','paper':'paper-bebop','lab':'lab-bebop-rejection'}
titles={'model':'GLM 5.1到5.2：多给时间之后，还要解决什么？','paper':'带读Bebop：把“多接受几个字”写成训练目标','lab':'草稿被拒绝之后，怎样保留正确的输出分布？'}
descriptions={'model':'区分长任务预算、跨层索引复用、百万上下文与MTP接受长度，核对实际配置和评测分母。','paper':'从分布重叠和残差校正推导接受率，检查条件前缀、TV梯度、熵假设与额外token位置。','lab':'精确枚举概率分布和条件树，再用解析梯度、自动求导与有限差分检查TV等目标。'}
sources=[
 ('GLM-5.1官方发布文章','https://z.ai/blog/glm-5.1','2026-04-07，完整可见正文与指定图态；视频未完整观看'),
 ('GLM-5.2官方发布文章','https://z.ai/blog/glm-5.2','2026-06-16，完整可见正文与六图'),
 ('Bebop原报告v1','https://arxiv.org/abs/2606.12370v1','30页全文，图表与算法核读'),
 ('IndexCache原报告v1','https://arxiv.org/abs/2603.12201v1','18页全文，13页图像覆盖图表与公式'),
 ('固定SGLang拒绝采样核函数','https://github.com/sgl-project/sglang/blob/bffef64776ad9003ef93415a76d016952c39a19a/python/sglang/srt/speculative/reject_sampling.py','核函数与选定调用区段静态读取')]
def quote(x):return json.dumps(x,ensure_ascii=False)
def metadata(kind):
 fields={'id':ids[kind],'title':titles[kind],'description':descriptions[kind],'kind':kind,'part':{'model':'开放权重模型的现代演进','paper':'训练过程与实验方法','lab':'开放模型与研究实验'}[kind],'order':{'model':126,'paper':138,'lab':146}[kind]}
 if kind=='model':fields.update(family='GLM',sourceChecked='2026-10-22')
 if kind=='paper':fields.update(originalTitle='Breaking Entropy Bounds: Accelerating RL Training via MTP with Rejection Sampling',originalUrl='https://arxiv.org/abs/2606.12370v1')
 if kind in ['paper','lab']:fields['code']='labs/132-bebop-rejection/README.md'
 if kind=='lab':fields['hardware']='CPU；单GPU与多GPU训练方案另列设计'
 lines=[k+': '+quote(v) for k,v in fields.items()]
 if kind=='model':lines+=['versions:','  - GLM-5.1','  - GLM-5.2']
 if kind=='lab':lines+=['goals:']+['  - '+x for x in ['验证拒绝后的残差校正保持目标分布','区分条件接受率、草稿数量和输出数量','检查熵论断、TV梯度与位置差一的边界','设计有数据划分和预算的CPU至多GPU训练']]
 lines+=['prerequisites:','  - id: course-inference-speculative-decoding','    title: 先让便宜模型猜几步，大模型怎样确认','    link: /zh-cn/course/13-inference-deployment/speculative-decoding','related:']
 lines+=['  - '+v for k,v in ids.items() if k!=kind]+['  - model-glm5','  - course-multi-token-prediction','sources:']
 for title,url,version in sources:lines+=['  - title: '+quote(title),'    url: '+url,'    version: '+quote(version)]
 return '---\n'+'\n'.join(lines)+'\n---\n\n'
def links(text):
 text=re.sub(r'\(../../docs/zh-cn/([^)]*)\.md\)',r'(/zh-cn/\1)',text)
 for a,b in [('(model-candidate.md)','(/zh-cn/models/glm51-glm52)'),('(paper-candidate.md)','(/zh-cn/papers/bebop)'),('(../../research/glm-next-primary-v1/model-candidate.md)','(/zh-cn/models/glm51-glm52)'),('(../../research/glm-next-primary-v1/paper-candidate.md)','(/zh-cn/papers/bebop)'),('(../../labs/132-bebop-rejection/README.md)','(/zh-cn/labs/bebop-rejection)'),('(training-design.md)','(/labs/132-bebop-rejection/training-design-v1.txt)')]:text=text.replace(a,b)
 return text.replace('候选稿','专题').replace('Bebop带读专题','Bebop带读')
model=(S/'model-candidate.md').read_bytes().decode().split('---',2)[2].lstrip().replace('制作状态：候选稿，未接正式导航或做网页验收。','',1)
old='博客链接的三月论文正式题名是[IndexCache](https://arxiv.org/abs/2603.12201v1)，不是IndexShare；这里保留博客命名与论文命名的区别，不把论文摘要当成已读完整报告。'
assert old in model
model=model.replace(old,'''博客链接的三月论文正式题名是[IndexCache](https://arxiv.org/abs/2603.12201v1)，博客使用IndexShare这个名称。论文的第一条方法不更新权重：固定一份校准数据，从所有层都计算索引开始，每次试着去掉一层索引器，选语言建模损失最小的候选，然后在新结构上继续搜索。固定相同数据有助比较，但贪心搜索没有全局最优保证。

第二条方法允许训练。假如F层要替后面几层选位置，它就不只模仿自己的注意力分布，还同时模仿所服务各层的分布。各目标停止求导、权重固定时，平均多个forward KL与先平均目标再算KL，对索引器的梯度相同；loss值一般不相等。

用两个三位置目标p₁=(.8,.1,.1)、p₂=(.1,.8,.1)举例，平均目标是(.45,.45,.1)。若索引器q=(.6,.2,.2)，对logit的梯度就是q减平均目标，即(.15,−.25,.1)。下降一步会降低第一、第三项logit，提高第二项；它是在为几层寻找共同有用的位置，不是把每层输出强行变成一样。

论文在30B-A3B、47层的底座上比较了固定均匀布局、校准搜索和跨层训练。不能直接把附录“保留1/4”理解成精确25%：印刷布局的30B是12/47，GLM-5是22/78；六月5.2公开配置则是21/78，属于另一个版本。附录还报告了失败方案：局部注意力输出余弦相似度的最优布局，并未带来最佳任务分数。丢掉少数关键位置的影响可能传到后续层。

<IndexReuseLab />''')
marker='## 5. 多预测几个字，怎样少做重复劳动？'
model=model.replace(marker,'''IndexCache论文自己的性能表采用H100节点、SGLang的8路attention数据并行。200K上下文时，30B模型预填充19.5→10.7秒，约1.82倍；每GPU单请求解码58→86 token/s，约1.48倍；满KV时每GPU总解码197→297 token/s，约1.51倍。三种测量不互换，也不能把一张卡口径再当全节点总量。其任务评测为200K总窗、留32K输出：MRCR/GraphWalks排除过长输入，另外几项中间截断，不能称所有原始长文都被完整保留。

'''+marker,1)
model=model.replace('IndexCache全文、5.3分支和真实服务性能仍是独立后续范围。','IndexCache的两类方法按本页范围核读；5.3分支、各部署后端与真实服务性能仍需独立证据。')
new('docs/zh-cn/models/glm51-glm52.md',metadata('model')+links(model))
paper=(S/'paper-candidate.md').read_bytes().decode().split('---',2)[2].lstrip().replace('制作状态：候选稿，尚未进入正式导航或网页验收。','',1)
paper=paper.replace('## 3. 连续几步，不能直接乘三个平均数','<RejectionSamplingLab mode="distribution" />\n\n## 3. 连续几步，不能直接乘三个平均数',1)
paper=paper.replace('## 4. TV损失直接对准了什么？','<RejectionSamplingLab mode="chain" />\n\n## 4. TV损失直接对准了什么？',1)
new('docs/zh-cn/papers/bebop.md',metadata('paper')+links(paper))
lab=(R/'labs/132-bebop-rejection/README.md').read_bytes().decode().replace('# Lab132：','# ',1)
lab=lab.replace('已有Python与PyTorch的CPU环境即可，无网络请求和模型文件下载：','下载[Lab132完整练习包](/labs/132-bebop-rejection/bebop-rejection-v1.zip)，解压后保留目录结构。在已有Python与PyTorch的CPU环境中，从包根目录运行；程序无网络请求和模型文件下载：',1)
lab=lab.replace('python -B run.py --out my-run','python -B -X utf8 labs/132-bebop-rejection/run.py --out labs/runs/my-run',1)
lab=lab.replace('输出目录必须不存在。','可单独查看[程序文本](/labs/132-bebop-rejection/run.py.txt)、[CPU结果](/labs/132-bebop-rejection/cpu-reference-v1.json)、[运行环境](/labs/132-bebop-rejection/cpu-provenance-v1.json)、[来源说明](/labs/132-bebop-rejection/source-notes-v1.txt)和[下载校验值](/labs/132-bebop-rejection/SHA256SUMS.txt)。\n\n输出目录必须不存在。',1)
lab=lab.replace('## 2. 从任意目录运行','<RejectionSamplingLab mode="distribution" />\n\n## 2. 从任意目录运行',1).replace('## 4. 熵和接受率之间有哪些反例？','<RejectionSamplingLab mode="chain" />\n\n## 4. 熵和接受率之间有哪些反例？',1)
new('docs/zh-cn/labs/bebop-rejection.md',metadata('lab')+links(lab))
edit('docs/.vitepress/theme/index.js',lambda s:s.replace("import Glm5AsyncLab from", "import RejectionSamplingLab from './components/RejectionSamplingLab.vue'\nimport IndexReuseLab from './components/IndexReuseLab.vue'\nimport Glm5AsyncLab from",1).replace("    app.component('Glm5AsyncLab', Glm5AsyncLab)","    app.component('RejectionSamplingLab', RejectionSamplingLab)\n    app.component('IndexReuseLab', IndexReuseLab)\n    app.component('Glm5AsyncLab', Glm5AsyncLab)",1))
for folder,kind,text in [('models','model','[GLM 5.1到5.2](./glm51-glm52)把长任务预算、跨层索引和MTP加速接在一起。'),('papers','paper','[Bebop带读](./bebop)从残差校正检查接受率目标、条件前缀与熵的适用边界。'),('labs','lab','[Lab132：草稿被拒绝之后](./bebop-rejection)精确枚举输出分布，核对梯度与额外token的位置。')]:
 def add(s):
  nl='\r\n' if '\r\n' in s else '\n';marker=f'<ContentDirectory kind="{kind}" />';assert s.count(marker)==1
  return s.replace(marker,text+nl+nl+marker,1)
 edit(f'docs/zh-cn/{folder}/index.md',add)
backlinks={
'docs/zh-cn/models/glm5.md':'沿着[GLM 5.1到5.2](/zh-cn/models/glm51-glm52)继续看长任务、IndexCache与MTP的后续变化。',
'docs/zh-cn/course/13-inference-deployment/speculative-decoding.md':'在[Bebop带读](/zh-cn/papers/bebop)中继续检查接受率训练目标，用[Lab132](/zh-cn/labs/bebop-rejection)验证完整条件树和额外token位置。',
'docs/zh-cn/course/09-modern-architectures/rotary-and-long-context.md':'[GLM 5.1到5.2](/zh-cn/models/glm51-glm52)用索引复用说明：上下文上限、计算成本和长任务质量需要分别核对。',
'docs/zh-cn/course/03-math-ml/logarithms-entropy-cross-entropy.md':'[Bebop带读](/zh-cn/papers/bebop)给出熵与最大概率同时增加的三分类反例，再用[Lab132](/zh-cn/labs/bebop-rejection)区分梯度界与训练效果。'}
for name,extra in backlinks.items():
 def back(s):
  nl='\r\n' if '\r\n' in s else '\n';key='related:'+nl;assert s.count(key)==1
  return s.replace(key,key+nl.join('  - '+i for i in ids.values())+nl,1)+nl+extra+nl
 edit(name,back)
edit('README.md',lambda s:s.replace('已集成 285 篇内容页','已集成 288 篇内容页',1))
protected=[{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((R/'labs/132-bebop-rejection').rglob('*')) if p.is_file()]
(D/'original-lab-lock.json').write_bytes((json.dumps(protected,ensure_ascii=False,indent=2)+'\n').encode())
print('three formal pages and five interaction instances written; original lab files unchanged')
