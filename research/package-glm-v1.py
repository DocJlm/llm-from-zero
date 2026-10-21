"""Package the authored symbolic exercise; no upstream snapshots or model files."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm-formal-v1'
P=R/'docs/public/labs/126-glm-blank-infilling';P.mkdir(exist_ok=False)
L=R/'labs/126-glm-blank-infilling';sha=lambda b:hashlib.sha256(b).hexdigest()
names={p.relative_to(R).as_posix() for p in L.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in {'.pyc','.pyo'}}
names.update(['LICENSE.md','THIRD_PARTY_NOTICES.md','docs/zh-cn/papers/glm.md','docs/zh-cn/labs/glm-blank-infilling.md',
 'research/manifests/glm-primary-intake-v1.json','research/reading/glm2021-v2-pages.jsonl',
 'research/reading/glm-primary-files-v1.jsonl','research/reading/glm-primary-intake-v1.md'])
payload={name:(R/name).read_bytes() for name in sorted(names)}
payload['START.txt']='''Lab126 原始GLM补空布局与信息路径

需要已有Python 3.10+，只使用标准库。从解压根目录执行：
python -B -X utf8 labs/126-glm-blank-infilling/inspect_layout.py --out labs/runs/my-glm-layout

输出目录必须尚不存在。先读labs/126-glm-blank-infilling/README.md，再读RESEARCH-DESIGN-V1.md。
程序执行原创符号和均值传播算术，没有模型前向或训练。研究协议完整，训练执行器和模型结果仍待制作。
两份docs Markdown是配套阅读；Vue标签、/zh-cn及/labs链接需要完整网站，此包不是离线整站。
SOURCES.txt说明来源与范围；MANIFEST.json可核包内字节。SHA不是签名或许可。
'''.encode('utf-8')
payload['SOURCES.txt']='''本书原创：六符号输入、CPU程序、信息路径反例、讲解与研究协议，依根LICENSE.md。
方法依据：原始GLM论文https://arxiv.org/abs/2103.10360v2，16页正文、参考、附录与图表实际阅读范围见reading记录。
原代码固定版本：https://github.com/THUDM/GLM/tree/4f61ed7237a3b0187f4d62062429348276a78c84
实际只选读补空拼接、位置、可见mask与loss指定行，以及配置与README；未执行上游程序。
附入阅读记录为接站前历史记录，含当时的待办措辞；完整后续制作与验收记录在项目仓库。
来源manifest也列出现代GLM-5入口；这些是历史研究范围，不代表本实验复现现代模型。
manifest中的.references缓存原件不在此包。未分发论文PDF、上游源码、语料、模型、分词器、依赖、字体、音频或凭据。
THIRD_PARTY_NOTICES.md是整项目原样来源说明，不表示其中每种资产随此包分发。
'''.encode('utf-8')
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())]},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
archive=P/'glm-blank-infilling-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,data in sorted(payload.items()):
        item=zipfile.ZipInfo(name,date_time=(2026,10,21,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o644<<16;z.writestr(item,data)
with zipfile.ZipFile(archive) as z:
    assert z.namelist()==sorted(payload)
    for name,data in payload.items():assert z.read(name)==data
for name,source in {'case-v1.json':L/'case-v1.json','inspect_layout.py':L/'inspect_layout.py','cpu-report-v2.json':L/'results/cpu-v2/report.json','research-design-v1.txt':L/'RESEARCH-DESIGN-V1.md'}.items():(P/name).write_bytes(source.read_bytes())
assets=[{'site':'/labs/126-glm-blank-infilling/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir())]
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode('utf-8'))
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/126-glm-blank-infilling/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
report={'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'unpacked_bytes':sum(map(len,payload.values())),'includes_upstream_snapshots':False}
for name,data in [('downloads.json',assets),('package.json',report)]: (O/name).write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(report))
