"""Build a portable, bounded reporting exercise; no upstream assets."""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/124-research-reporting'
OUT=ROOT/'research/research-reporting-formal-v1'
PUBLIC=ROOT/'docs/public/labs/124-research-reporting'
PUBLIC.mkdir(parents=True,exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
members={p.relative_to(ROOT).as_posix() for p in LAB.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in {'.pyc','.pyo'}}
members.update(['LICENSE.md','THIRD_PARTY_NOTICES.md','docs/zh-cn/course/17-independent-research/writing-research-reports.md',
                'docs/zh-cn/labs/research-reporting.md','research/manifests/research-reporting-primary-v1.json',
                'research/reading/research-reporting-intake-v1.md'])
assert not any(n.startswith(('.references/','.venv','node_modules/')) or n.lower().endswith(('.pdf','.safetensors','.wav','.ttf')) for n in members)
payload={n:(ROOT/n).read_bytes() for n in sorted(members)}
extras={
 'START.txt':'保留本解压根目录的labs/docs/research结构，先读labs/124-research-reporting/README.md。\n已有Python3.10或更新版本后，从根目录运行：\npython -B -X utf8 labs/124-research-reporting/reporting_v1.py --out labs/runs/my-report-check\n只用标准库，不安装依赖、不联网、不运行模型。13句中10数值匹配/2不符/1未检查是原题预期；语义全部未评。已有输出目录拒绝覆盖。\n',
 'SOURCES.txt':'本课程序、讲解、13句辨错题及作者讲评由本项目编写。9份冻结来源510939B来自Lab121/122/123既有结果、协议和报告，保持原字节；source-lock-v1.json给出原路径、父提交和SHA。\n另7份伴随Markdown只为保留历史报告相对链接，身份见companion-lock-v1.json；不因此包含原Lab全部代码/原材料/模型执行依赖。原指南命令需要原项目环境。\nModel Cards v2、Datasheets v8、NeurIPS指定范围的阅读和版本记录保留，论文/HTML/上游数据/模型/依赖不分发。根LICENSE.md和THIRD_PARTY_NOTICES.md原样保留；摘要不提供许可或数字签名。\n',
 'PACKAGE-SCOPE.txt':'支持本课标准库数值检查、逐题证据复查及报告写作。不是三个综合项目的完整复现包。\n原报告里的代码路径和历史命令仅记录当时执行身份；未取得的模型结果、峰值和GPU表现仍未知。\n不含TinyStories原文、预训练权重、tokenizer、第三方依赖、音频、字体、上游论文全文或整书维护备份。\n网页交互是正式网站组件；本包保留课程Markdown及数据/程序，不是离线可启动的网站副本。\n'}
payload.update({n:s.encode() for n,s in extras.items()})
manifest={'schema':'lab124-reader-package-v1','scope':'bounded reporting exercise and original evidence, not complete prior model studies',
          'files':[{'path':n,'bytes':len(b),'sha256':sha(b),'source':n if n in members else None} for n,b in sorted(payload.items())]}
payload['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
archive=PUBLIC/'research-reporting-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for n,b in sorted(payload.items()):z.writestr(n,b)
assets=[{'site':'/labs/124-research-reporting/'+archive.name,'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes())}]
for src,dst in [('REPORT-EXAMPLE-V1.md','report-example-v1.txt'),('DOCUMENTATION-EXAMPLES-V1.md','documentation-examples-v1.txt'),('claims-v1.json','claims-v1.json'),('source-lock-v1.json','source-lock-v1.json')]:
    b=(LAB/src).read_bytes();(PUBLIC/dst).write_bytes(b)
    assets.append({'site':'/labs/124-research-reporting/'+dst,'source':'labs/124-research-reporting/'+src,'bytes':len(b),'sha256':sha(b)})
b=''.join(x['sha256']+'  '+x['site'].split('/')[-1]+'\n' for x in assets).encode()
(PUBLIC/'SHA256SUMS.txt').write_bytes(b)
assets.append({'site':'/labs/124-research-reporting/SHA256SUMS.txt','bytes':len(b),'sha256':sha(b)})
save(OUT/'package-manifest.json',manifest);save(OUT/'downloads.json',assets)
print(json.dumps({'members':len(payload),'zip_bytes':archive.stat().st_size,'downloads':len(assets)}))
