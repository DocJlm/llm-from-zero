"""Package the authored CPU companion without redistributing upstream assets."""
from pathlib import Path
import hashlib,json,zipfile

R=Path(__file__).resolve().parents[1]
O=R/'research/tinystories-formal-v1'
P=R/'docs/public/labs/125-tinystories-audit';P.mkdir(exist_ok=False)
L=R/'labs/125-tinystories-audit'
sha=lambda b:hashlib.sha256(b).hexdigest()
names={p.relative_to(R).as_posix() for p in L.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in {'.pyc','.pyo'}}
names.update(['LICENSE.md','THIRD_PARTY_NOTICES.md','docs/zh-cn/models/tinystories.md','docs/zh-cn/papers/tinystories.md','docs/zh-cn/labs/tinystories-audit.md',
              'research/manifests/tinystories-paper-v2.json','research/manifests/tinystories-model-metadata-v1.json','research/manifests/tinystories-implementation-v1.json',
              'research/reading/tinystories-paper-v2-pages.jsonl','research/reading/tinystories-model-metadata-v1.jsonl'])
payload={name:(R/name).read_bytes() for name in sorted(names)}
payload['START.txt']='''Lab125 TinyStories配置与测量口径练习

需要已有Python 3.10+，只使用标准库。从解压根目录执行：
python -B -X utf8 labs/125-tinystories-audit/audit.py --out labs/runs/my-tinystories-check

输出目录必须不存在。结果是配置和原创反例算术，不是模型成绩。
先读labs/125-tinystories-audit/README.md，再读RESEARCH-DESIGN-V1.md。
三份docs页面是配套文字，页面中的Vue标签需完整网站才能交互，/zh-cn与/labs网站路径也需要原网站。此包不是离线整站。
后续宽深研究只有完整设计；没有训练执行器、预训练权重或生成结果。12个提示的outputs为null。
SOURCES.txt给来源范围；MANIFEST.json核包内文件字节。SHA不是签名或再分发许可。
'''.encode('utf-8')
payload['SOURCES.txt']='''本书原创：CPU程序、教学数值、12个提示、配套讲解与研究协议，依仓库根LICENSE.md。
facts-v1.json是已核固定配置与发布者API元数据的事实字段摘录，不是上游文件副本。
原报告：https://arxiv.org/abs/2305.07759v2
固定1M配置：https://huggingface.co/roneneldan/TinyStories-1M/blob/77f1b168e219585646439073245fe87e56b3023e/config.json
另外13项的URL、revision与配置SHA在facts-v1.json及research/manifests中。
结构依据：Transformers 4.28.0/1的GPT-Neo指定构造、初始化及绑定范围；五份来源和选读行在tinystories-implementation-v1.json。
来源manifest中的.references路径属于制作缓存，缓存原件不在本包中。页面阅读记录不等于取得全部权重或训练代码。
声明权重SHA没有由本书下载文件验证。三份README可得、11份404；仅33M卡确认MIT文字，不自动扩给其他模型。
未分发：论文PDF、原始故事语料、上游源码、分词器、模型权重、依赖、字体、音频或个人凭据。
根THIRD_PARTY_NOTICES.md为整项目来源说明，原样保留；不代表其中提到的每一种资产都随此包分发。
'''.encode('utf-8')
manifest={'scope':'all archive members except this manifest itself','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())]}
payload['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
archive=P/'tinystories-audit-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,data in sorted(payload.items()):
        item=zipfile.ZipInfo(name,date_time=(2026,10,21,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o644<<16
        z.writestr(item,data)
with zipfile.ZipFile(archive) as z:
    assert z.namelist()==sorted(payload)
    for name,data in payload.items():assert z.read(name)==data
copies={'facts-v1.json':L/'facts-v1.json','examples-v1.json':L/'examples-v1.json',
        'cpu-report-v1.json':L/'results/cpu-v1/report.json','research-design-v1.txt':L/'RESEARCH-DESIGN-V1.md'}
for name,source in copies.items():(P/name).write_bytes(source.read_bytes())
assets=[{'site':'/labs/125-tinystories-audit/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir())]
(P/'SHA256SUMS.txt').write_text(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets),encoding='utf-8')
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/125-tinystories-audit/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
(O/'downloads.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(O/'package.json').write_text(json.dumps({'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,
   'sha256':sha(archive.read_bytes()),'unpacked_bytes':sum(map(len,payload.values())),'includes_upstream_snapshots':False},indent=2)+'\n',encoding='utf-8')
print(json.dumps({'members':len(payload),'zip_bytes':archive.stat().st_size,'download_assets':len(assets)}))
