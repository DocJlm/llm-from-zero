"""Package the original scalar exercise, documentation and provenance, no upstream assets."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-formal-v1';P=R/'docs/public/labs/127-glm130b-gradient-shrink'
P.mkdir(exist_ok=False);sha=lambda b:hashlib.sha256(b).hexdigest()
names=[p.relative_to(R).as_posix() for p in sorted((R/'labs/127-glm130b-gradient-shrink').rglob('*')) if p.is_file()]
names+=['docs/zh-cn/papers/glm130b.md','docs/zh-cn/labs/glm130b-gradient-shrink.md','docs/zh-cn/course/04-neural-networks/autograd.md','LICENSE.md','THIRD_PARTY_NOTICES.md',
 'research/manifests/glm130b-primary-v1.json','research/reading/glm130b-primary-files-v1.jsonl','research/reading/glm130b-v2-pages.jsonl']
assert len(names)==18 and len(set(names))==18
payload={n:(R/n).read_bytes() for n in names}
payload['START.txt']='''Lab127：前向、梯度与参数更新

解压后保留目录。从本包根目录运行：
python -B -X utf8 labs/127-glm130b-gradient-shrink/inspect_gradient.py --out labs/runs/my-gradient-check

需要Python与兼容的PyTorch；已有记录为Python3.13.7 / PyTorch2.9.1+cpu。
程序强制使用CPU，无模型权重、GPU或服务调用。依赖不包含在包内。
输出目录必须不存在。程序保存输入、运行源码和SHA。不要覆盖原结果。

复制labs/127-glm130b-gradient-shrink/case-v1.json至本包根目录，改名case-alpha-zero.json，
只把alpha改为0，再运行：
python -B -X utf8 labs/127-glm130b-gradient-shrink/inspect_gradient.py --case case-alpha-zero.json --out labs/runs/my-alpha-zero

先读labs/127-glm130b-gradient-shrink/README.md。
results/cpu-v1和cpu-v2是历史实跑原件，v2增加输入保护，默认数值相同。
RESEARCH-DESIGN-V1.md是完整模型研究设计，9个主轨和9个可选轨运行均未执行。
SOURCE-NOTES.md说明来源、许可和阅读边界。MANIFEST.json列除自身外的全部成员SHA。

配套Markdown中/zh-cn/及/labs/开头链接、Vue交互需完整网站；本包不是离线整站。
上游PDF、源码、语料、模型、分词器、Python依赖均未包含。
'''.encode('utf-8')
payload['SOURCE-NOTES.md']='''# Lab127来源与使用范围

本包标量程序、输入、网页算式与研究设计是本书原创。默认e=2、w=3、目标1只用于解释机制，不代表真实模型张量。实际CPU记录包含24次反向及13次标量优化器更新，不能称语言模型训练。完整模型研究尚为设计。

- GLM-130B论文：https://arxiv.org/abs/2210.02414v2 ，2023-10-25修订。56页文字和21图21表已读，31不同页32PNG实际查看；论文CC-BY4.0，PDF未再分发。
- 官方仓库：https://github.com/zai-org/GLM-130B/tree/212215c54f8a9da2deed51455868305235664370 。15文件完整文字，另generate.py与evaluation/model.py指定区段；15外链图及TensorBoard原事件未读，未执行上游代码。代码Apache-2.0，权重另有非商业研究许可，不能互换。
- PyTorch2.9的detach和AdamW官方API选段用于语义与算法核查，非全部手册通读。配套程序依赖需单独准备，包内不重发依赖。

research/manifests与research/reading中的JSON/JSONL保存来源身份、具体阅读观察与范围，引用的.references缓存不包含在本包。中英日志是同一训练历史的两份文字，不算独立实验。旧表和代码存在的冲突保留，未下载模型验证。

研究协议沿用Lab121既有TinyStories子集，固定数据revision f54c09fd23315a6f9c86f9dc80f725de7d8f9c64；数据声明cdla-sharing-1.0，上游正文及派生数据不随包分发。主9与可选9训练均未执行，没有语言模型分数、GPU峰值或费用报告。

本书内容与代码的许可见根LICENSE.md，其他资产说明见THIRD_PARTY_NOTICES.md。上述一手资料许可各自适用，不因本书许可改变。
'''.encode('utf-8')
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())]},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
archive=P/'glm130b-gradient-shrink-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,data in sorted(payload.items()):
        item=zipfile.ZipInfo(name,(2026,10,21,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o644<<16;z.writestr(item,data)
with zipfile.ZipFile(archive) as z:
    for name,data in payload.items():assert z.read(name)==data
for dest,src in [('case-v1.json','case-v1.json'),('cpu-report-v2.json','results/cpu-v2/report.json'),('inspect_gradient.py.txt','inspect_gradient.py'),('research-design-v1.txt','RESEARCH-DESIGN-V1.md')]:
    (P/dest).write_bytes((R/'labs/127-glm130b-gradient-shrink'/src).read_bytes())
assets=[{'site':'/labs/127-glm130b-gradient-shrink/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir())]
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode())
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/127-glm130b-gradient-shrink/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
report={'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes())}
for name,value in [('downloads-v1.json',assets),('package-v1.json',report)]: (O/name).write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report))
