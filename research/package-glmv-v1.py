"""Package the unchanged original CPU calculation and readable source companions."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glmv-formal-v1';P=R/'docs/public/labs/130-glmv-curriculum-sampling';P.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
names=[p.relative_to(R).as_posix() for p in sorted((R/'labs/130-glmv-curriculum-sampling').rglob('*')) if p.is_file()]
names+=['docs/zh-cn/models/glmv.md','docs/zh-cn/papers/glmv.md','docs/zh-cn/labs/glmv-curriculum-sampling.md','LICENSE.md','THIRD_PARTY_NOTICES.md',
 'research/manifests/glmv-primary-v1.json','research/reading/glmv-primary-files-v1.jsonl','research/reading/glmv-v6-pages.jsonl',
 'research/glmv-primary-v1/paper-arithmetic-v1.json']
payload={name:(R/name).read_bytes() for name in names}
readme='labs/130-glmv-curriculum-sampling/README.md'
s=payload[readme].decode()
for a,b in [('(../../research/glmv-primary-v1/model-candidate.md)','(../../docs/zh-cn/models/glmv.md)'),
 ('(../../research/glmv-primary-v1/paper-candidate.md)','(../../docs/zh-cn/papers/glmv.md)'),
 ('(../../research/reading/glmv-primary-v1.md)','(../../SOURCE-NOTES.md)'),
 ('(../129-glm45-reward-gradients/README.md)','(/zh-cn/labs/glm45-reward-gradients)'),
 ('模型制作稿','模型专题'),('论文制作稿','论文带读')]:s=s.replace(a,b)
payload[readme]=s.encode()
notes='''# Lab130来源、许可与修改说明

CPU程序、构造输入、精确分数结果和实验设计为本书原创；没有使用模型生成答案。run.py、case-v1.json、results/reference-v1.json与RESEARCH-DESIGN-V1.md保持仓库原字节。包内README只把候选稿链接改为已包含的正式说明及本文件，旧Lab129为站点链接，未包含其程序。

原文为GLM-V报告2507.01006v6（2026-01-01）：https://arxiv.org/abs/2507.01006v6 。42页印刷文字、20图3表已实际阅读；23页PNG实看，视频未播放，附录缩略图对应的财报原件未读。原报告CC-BY4.0，PDF和图片不在包内。

固定GLM-V仓库：https://github.com/zai-org/GLM-V/tree/933a49c79979de86cb09bf558d9beb1f10e35b76 ，根README、LICENSE、requirements和6份奖励配套读完，未运行上游代码；当前LICENSE为Apache-2.0，2026 Z.AI。

五型号HF固定revision及每个文件SHA见research/manifests/glmv-primary-v1.json。47文件台账为28完整文字、3份已读锚点加完整diff、8字节重复映射、8选择元数据；不是47篇独立全文。五模型卡标MIT，清单没有独立LICENSE；未获取权重或tokenizer payload。许可按资产分别保留，不把仓库许可强加到全部权重。

外链README/模型卡媒体、完整框架processor/模型代码、其他verifier、GUI/demo、4.6博客未读。原来的3篇Datawhale只做元数据对账，本批不重复授全文信用。当前报告与文件范围不代表GLM家族全部完成。

CPU参考每次枚举20组参数、1390个二元结果；原制作批两次结果一致。网页新增80个预算状态及24个课程状态与Fraction核。全部是教学概率运算，没有模型前向、反向、分词、rollout、GPU或云费用。EMA系数.5/初始2/原始上限8是本书选择，不是作者公开超参。

表2转录42行严格胜28对正文29的差异保留；图6混合最佳3/5列。这里是原表算术核查，不是本书新评测。参数配置之间的停止ID/上下文字段不一致只作静态观察，不声称已触发运行故障。

后续视觉训练设计512张拟制图片、3臂×3种子、119808主生成序列上限；数据/GPU训练器尚未实现，不是训练记录。程序只需Python标准库。输出文件由--out指定；已有同名文件会覆盖，请为自己的新运行使用新文件名。

LICENSE.md和THIRD_PARTY_NOTICES.md保留整书原许可和来源说明。/zh-cn/与/labs/链接和Vue交互依赖完整网站；本包是实验与可读说明，不是离线整站。.references路径只是制作缓存定位，未包含缓存、依赖、凭据或权重。
'''
payload['SOURCE-NOTES.md']=notes.encode()
payload['START.txt']='''Lab130：组内差异、扩采样预算与领域覆盖

解压后保留目录结构，需要Python3.10或更新，无需安装依赖。
从包根目录运行：
python -B -X utf8 labs/130-glmv-curriculum-sampling/run.py --out labs/runs/my-run.json

先读labs/130-glmv-curriculum-sampling/README.md。
run.py不联网、不加载权重、不运行上游代码。结果为精确分数算术；不是模型训练日志。
程序会覆盖指定的同名输出文件，建议每次用新的文件名；切勿把--out设成包内源码或参考结果。
results/reference-v1.json是原始CPU参考，正常输出应逐字节相同。
RESEARCH-DESIGN-V1.md为视觉模型研究设计，未实施GPU训练，不产生默认费用。
SOURCE-NOTES.md记录实际阅读、未知与许可。MANIFEST.json列除自身外全部文件SHA。
三篇Markdown说明在docs/zh-cn；网站链接和交互需要整站，包内不含站点依赖。
'''.encode()
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())]},ensure_ascii=False,indent=2)+'\n').encode()
archive=P/'glmv-curriculum-sampling-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,b in sorted(payload.items()):
  info=zipfile.ZipInfo(name,(2026,10,22,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,b)
with zipfile.ZipFile(archive) as z:
 for name,b in payload.items():assert z.read(name)==b
lab=R/'labs/130-glmv-curriculum-sampling'
for dest,src in [('run.py.txt','run.py'),('case-v1.json','case-v1.json'),('cpu-reference-v1.json','results/reference-v1.json'),('research-design-v1.txt','RESEARCH-DESIGN-V1.md')]:
 (P/dest).write_bytes((lab/src).read_bytes())
(P/'source-notes-v1.txt').write_bytes(notes.encode())
(P/'source-manifest-v1.json').write_bytes((R/'research/manifests/glmv-primary-v1.json').read_bytes())
(P/'paper-arithmetic-v1.json').write_bytes((R/'research/glmv-primary-v1/paper-arithmetic-v1.json').read_bytes())
assets=[{'site':'/labs/130-glmv-curriculum-sampling/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir())]
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode())
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/130-glmv-curriculum-sampling/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
report={'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'changed_in_package_only':[readme]}
for name,v in [('package-v1.json',report),('downloads-v1.json',assets)]:
 (O/name).write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report))
