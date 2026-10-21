"""Package original Lab128 with complete relative Markdown dependencies, no upstream payloads."""
from pathlib import Path
import hashlib,json,posixpath,re,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/chatglm-formal-v1';P=R/'docs/public/labs/128-chatglm-context-budget';P.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
names=[p.relative_to(R).as_posix() for p in sorted((R/'labs/128-chatglm-context-budget').rglob('*')) if p.is_file()]
names+=['docs/zh-cn/papers/chatglm.md','docs/zh-cn/models/chatglm-glm4.md','docs/zh-cn/labs/chatglm-context-budget.md','LICENSE.md','THIRD_PARTY_NOTICES.md',
 'research/manifests/chatglm-primary-v1.json','research/reading/chatglm-primary-files-v1.jsonl','research/reading/chatglm-v2-pages.jsonl']
payload={n:(R/n).read_bytes() for n in names};queue=list(names);changes=[]
while queue:
    name=queue.pop(0)
    if not name.endswith('.md'):continue
    def change(match):
        link=match[1]
        if link.startswith(('http:','https:','/','#')):return match[0]
        part,sep,anchor=link.partition('#');dest=posixpath.normpath(posixpath.join(posixpath.dirname(name),part))
        p=(R/dest).resolve();assert p.is_relative_to(R) and not dest.startswith('.references/'),(name,link)
        if not p.is_file():
            assert (R/(dest+'.md')).is_file(),(name,link)
            dest+='.md';part+='.md';p=R/dest;changes.append({'file':name,'before':link,'after':part+(sep+anchor if sep else '')})
        if dest not in payload:payload[dest]=p.read_bytes();queue.append(dest)
        return ']('+part+(sep+anchor if sep else '')+')'
    payload[name]=re.sub(r'\]\(([^)]+)\)',change,payload[name].decode('utf-8')).encode('utf-8')
payload['START.txt']='''Lab128：发布配置、KV分组与长度预算

解压后保留目录结构。从本包根目录运行：
python -B -X utf8 labs/128-chatglm-context-budget/inspect_cache.py --out labs/runs/my-cache-check

需要Python3.10或更新版本，无第三方依赖。已有结果为Python3.13.7。
输出目录必须不存在；输入与代码副本和SHA随结果保存。不要覆盖历史结果。
程序仅做CPU整数运算和小型uint16缓冲，未加载模型、分词器或上游代码。

复制labs/128-chatglm-context-budget/case-v1.json到根目录并改名case-short.json，
只将comparison_tokens从2048改成1024，然后运行：
python -B -X utf8 labs/128-chatglm-context-budget/inspect_cache.py --case case-short.json --out labs/runs/my-short-comparison

先读labs/128-chatglm-context-budget/README.md。结果v1/v2保留真实运行身份，
v2补V摘要、小端表示与预算ID检查，共同数值不变。
RESEARCH-DESIGN-V1.md是完整后续系统测量设计，90格/90预热/270计量均未执行。

SOURCE-NOTES.md说明来源和修改范围，MANIFEST.json列除自身外的全部成员SHA。
Markdown相对链接所需文件已包含并补齐.md；/zh-cn/与/labs/网站链接及Vue交互需完整网站。
本包不是离线整站，不含上游PDF、源码快照、权重、词表或环境依赖。
'''.encode('utf-8')
payload['SOURCE-NOTES.md']='''# Lab128来源、修改与边界

本包Python、教学输入、说明与系统协议为本书原创。配置表是从固定发布物提取的事实，source字段提供原文件身份；CLI不联网认证读者改写后的声明。上游原件不随包再分发。

- 原报告：https://arxiv.org/abs/2406.12793v2 ，2024-07-30修订，19页/4图10表实际读完，10页图像查看；论文CC-BY4.0，PDF未包含。
- 固定2024发布说明：https://github.com/zai-org/GLM-4/blob/024d8fd48e62cf53785b68d657f1e018f87b5674/README_zh_240605.md 。文字/表格/命令全读，但外链图未看。现代README文字与历史文件分开，不把2025更新当成2024训练配方。
- 七个HF发布项的revision/config SHA、模型与tokenizer长度见case-v1.json及来源manifest。配置全文已读，modeling/tokenization仅台账指定区段；未取得真实词表或模型权重，未执行上游代码。

research/reading的19页与34文件JSONL保留具体观察、完整文字/差异/区段/重复范围。被引用原文不因出现在书目中自动变成已读。manifest中的.references指向制作缓存，不包含在包内。

代码Apache2.0与各历史模型协议分开。固定GLM-4四模型协议同字节且含登记、协议副本与标识等条件；不能把代码许可套用到权重。本书许可与第三方说明见LICENSE.md/THIRD_PARTY_NOTICES.md，不改变上游许可。

每次标准CPU结果有八个命名K/V占位缓冲，不统计临时切片和Python对象，也不是BF16注意力或真实显存。完整系统设计与语言质量测验区分；没有GPU峰值、吞吐、模型生成或费用实测。相对Markdown链接仅补扩展名与必要伴随文件，没有修改科学程序和历史输出。
'''.encode('utf-8')
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())]},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
archive=P/'chatglm-context-budget-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for n,b in sorted(payload.items()):
        item=zipfile.ZipInfo(n,(2026,10,21,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o644<<16;z.writestr(item,b)
with zipfile.ZipFile(archive) as z:
    for n,b in payload.items():assert z.read(n)==b
for dest,src in [('case-v1.json','case-v1.json'),('cpu-report-v2.json','results/cpu-v2/report.json'),('inspect_cache.py.txt','inspect_cache.py'),('research-design-v1.txt','RESEARCH-DESIGN-V1.md')]:
    (P/dest).write_bytes((R/'labs/128-chatglm-context-budget'/src).read_bytes())
assets=[{'site':'/labs/128-chatglm-context-budget/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir())]
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode())
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/128-chatglm-context-budget/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
report={'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'normalized_relative_links':changes}
for name,v in [('downloads-v1.json',assets),('package-v1.json',report)]: (O/name).write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report))
