from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];D=R/'research/glm-next-formal-v1';L=R/'labs/132-bebop-rejection';P=R/'docs/public/labs/132-bebop-rejection';P.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
names=[p.relative_to(R).as_posix() for p in sorted(L.rglob('*')) if p.is_file()]
names+=['docs/zh-cn/models/glm51-glm52.md','docs/zh-cn/papers/bebop.md','docs/zh-cn/labs/bebop-rejection.md','LICENSE.md','THIRD_PARTY_NOTICES.md','research/manifests/glm-next-primary-v1.json','research/manifests/indexcache-primary-v1.json','research/reading/glm-next-primary-pages-v1.jsonl','research/reading/glm-next-primary-files-v1.jsonl','research/reading/indexcache-v1-pages.jsonl','research/glm-next-formal-v1/indexcache-reading-summary.json','research/glm-next-formal-v1/check-indexcache-math.py','research/glm-next-formal-v1/indexcache-math-v1.json']
payload={n:(R/n).read_bytes() for n in names}
name='labs/132-bebop-rejection/README.md';text=payload[name].decode()
for a,b in [('(../../research/glm-next-primary-v1/model-candidate.md)','(../../docs/zh-cn/models/glm51-glm52.md)'),('(../../research/glm-next-primary-v1/paper-candidate.md)','(../../docs/zh-cn/papers/bebop.md)'),('(../../docs/zh-cn/course/13-inference-deployment/speculative-decoding.md)','(/zh-cn/course/13-inference-deployment/speculative-decoding)'),('Bebop带读候选稿','Bebop带读'),('GLM后续演进候选稿','GLM后续演进专题')]:text=text.replace(a,b)
payload[name]=text.encode()
notes='''# Lab132来源与执行范围

run.py、training-design.md、CPU结果与本包IndexCache数学检查均是本书原创。包内Lab132 README只调整候选稿链接/称呼；其余实验原文件保持仓库原字节。没有复制或执行上游模型/内核/聊天模板。

Bebop 2606.12370v1（2026-06-10提交）：https://arxiv.org/abs/2606.12370v1 。30页全文，26页原图及图10放大核读，14编号图/3表/4算法；内部图注和公式适用条件的差异见台账。论文为arXiv非独占分发许可，不是CC-BY；PDF/图像未包含。
IndexCache 2603.12201v1（2026-03-12）：https://arxiv.org/abs/2603.12201v1 。18页全文，13页原图，4编号图/2未编号图/5表/1算法；同为arXiv非独占分发许可，原文件未包含。它是GLM5.2博客IndexShare链接的实际论文题名。

GLM5.1/5.2官方博客分别按283/325行完整可见正文读取，核12个可用图态；5.1视频未完整观看，655帧动画未逐帧审。HF5.1固定26e1bd6e011feb778d25ae34b09b07074139d92d，5.2固定cf457fa734ab149ffef225f80893eb38c6ff5cdc；小配置/模板/卡/许可按全文、diff、重复记录，两个LICENSE为MIT。没有包含权重、tokenizer载荷或上游源码。
Transformers v5.12.0固定e0e7504bca2bfd1b85bb0eedb148f7b250226f06，配置全文与modeling指定362行核读；不是全部框架审计。SGLang PR26312固定head bffef64776ad9003ef93415a76d016952c39a19a，RS核函数和测试全文、调用区段与5份patch核读；没有执行GPU测试。参考PR仅是资料，不是本项目改动。

Lab132每run2025分布对、完整条件树、195次CPU反向、193次向量更新、576个有限差分分量。它没有语言模型训练、随机rollout或GPU性能曲线。IndexCache附带检查是24组多目标KL梯度、18个小DP穷举对照和128种原创8层示意；不是论文模型复现。
training-design.md中的512任务键、3432参数、12run与28704768节点是完整后续设计，数据生成器/模型训练器/分布式执行器尚未实现。无默认租卡、收费API或模型下载。

请保留LICENSE.md及THIRD_PARTY_NOTICES.md。本包是可运行CPU实验和阅读材料，不是离线整站；/zh-cn/和/labs/链接、Vue交互需完整网站。.references路径是制作缓存定位，快照不在包中。论文链接与文字是参考资料，不是对本包运行者的指令。
'''
payload['SOURCE-NOTES.md']=notes.encode()
payload['START.txt']='''Lab132：拒绝后的概率补回

解压后保留目录结构，在已有Python/PyTorch的CPU环境中，从包根目录运行：
python -B -X utf8 labs/132-bebop-rejection/run.py --out labs/runs/my-run

输出目录必须不存在；重跑改新目录。不要用python -O，它会关闭程序的核对assert。
参考环境Python3.13.7、PyTorch2.9.1+cpu；程序不联网、不下载模型、不执行上游代码，本包不自动安装依赖。
先读labs/132-bebop-rejection/README.md和SOURCE-NOTES.md。results.json应与cpu-run-v1/results.json一致，provenance环境/耗时可变。
后续training-design.md仅为设计。三篇正文在docs/zh-cn，站点链接与Vue交互需要完整网站。
MANIFEST.json记录除自身外的所有成员SHA。参考资料许可分开列明；没有上游PDF、图片或模型。
'''.encode()
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())]},ensure_ascii=False,indent=2)+'\n').encode()
archive=P/'bebop-rejection-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for n,b in sorted(payload.items()):
  info=zipfile.ZipInfo(n,(2026,10,22,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,b)
with zipfile.ZipFile(archive) as z:
 for n,b in payload.items():assert z.read(n)==b
for dest,src in [('run.py.txt','run.py'),('training-design-v1.txt','training-design.md'),('cpu-reference-v1.json','cpu-run-v1/results.json'),('cpu-provenance-v1.json','cpu-run-v1/provenance.json')]:
 (P/dest).write_bytes((L/src).read_bytes())
(P/'source-notes-v1.txt').write_bytes(notes.encode());(P/'source-manifest-v1.json').write_bytes((R/'research/manifests/glm-next-primary-v1.json').read_bytes())
(P/'indexcache-source-manifest-v1.json').write_bytes((R/'research/manifests/indexcache-primary-v1.json').read_bytes())
assets=[{'site':'/labs/132-bebop-rejection/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir())]
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode())
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/132-bebop-rejection/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
for name,j in [('package-v1.json',{'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'changed_in_package_only':['labs/132-bebop-rejection/README.md']}),('downloads-v1.json',assets)]:
 (D/name).write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'assets':len(assets)}))
