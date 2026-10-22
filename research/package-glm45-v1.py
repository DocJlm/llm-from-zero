"""Portable original CPU lab and relative Markdown companions; upstream payloads excluded."""
from pathlib import Path
import hashlib,json,posixpath,re,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm45-formal-v1';P=R/'docs/public/labs/129-glm45-reward-gradients';P.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
names=[p.relative_to(R).as_posix() for p in sorted((R/'labs/129-glm45-reward-gradients').rglob('*')) if p.is_file()]
names+=['docs/zh-cn/papers/glm45.md','docs/zh-cn/models/glm45.md','docs/zh-cn/labs/glm45-reward-gradients.md','LICENSE.md','THIRD_PARTY_NOTICES.md',
        'research/manifests/glm45-primary-v1.json','research/reading/glm45-primary-files-v1.jsonl','research/reading/glm45-v1-pages.jsonl']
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
payload['START.txt']='''Lab129：奖励中心化、长度归约和环境位置

解压后保留目录结构，从本包根目录运行：
python -B -X utf8 labs/129-glm45-reward-gradients/run.py --out labs/runs/my-first-run
python -B -X utf8 labs/129-glm45-reward-gradients/run.py --theta 0.4 --step 0.1 --out labs/runs/shifted-start

需要已有CPU PyTorch环境，已有结果使用Python3.13.7和PyTorch2.9.1+cpu。
包内不含依赖；程序不会安装软件、下载模型或连接服务。
输出目录必须不存在；每次保存代码/输入副本、SHA和14个标量目标结果。
构造样本不是模型生成轨迹，14次反向/标量更新不是语言模型训练。

先读labs/129-glm45-reward-gradients/README.md。
RESEARCH-DESIGN-V1.md是单至四GPU的完整后续训练设计，执行器尚未建立，
3SFT/6RL和49152四类主采样都是计划，不能当作已有实验记录。

SOURCE-NOTES.md保留来源、许可与修改边界；MANIFEST.json列除自身外全部成员SHA。
相对Markdown依赖已包含并补齐扩展名；/zh-cn/与/labs/网站链接、Vue交互需要完整网站。
本包不是离线整站，不含上游PDF、源码、图片、分词器、权重或模型运行环境。
'''.encode('utf-8')
payload['SOURCE-NOTES.md']='''# Lab129来源、许可与修改

标量策略程序、六种固定二元动作输入、实验解释与未来训练协议为本书原创。科学程序与已保存cpu-v1结果保持原字节，README仅改正式页面链接并澄清归约目标值。

- 原报告：https://arxiv.org/abs/2508.06471v1 ，2025-08-08，26页13图12表已读，18页PNG实看。报告CC-BY4.0，原文与原图未包含。
- 代码仓库：https://github.com/zai-org/GLM-4.5/tree/170f20b2c10659008fdbc909d478bc2a75bc3627 ，README等五文件文字全文，媒体未看；代码Apache2.0。
- 发布物与Transformers固定revision、文件SHA、指定阅读范围见manifest及19条文件记录（13全文1区段5重复）。模型卡声明MIT，但四模型metadata清单未列独立LICENSE，不声称读过该文件；没有取得权重或执行上游代码。

模型资料只是解释上下文，本程序不调用模型。参考论文的印刷平均式缺少参数依赖，不足以定义训练目标；本程序也不是其完整GRPO复现。主例按回答平均目标值为0，按token平均目标值为log(2)/4约0.173287；梯度分别+.125与−.0625。

26页逐页记录保留具体观察；引用文献标题不等于被引论文通读。manifest里的.references路径是制作缓存，不在本包中。博客只取得JS壳、GLM-V v6只核摘要入口，未授正文信用。许可见LICENSE.md/THIRD_PARTY_NOTICES.md，不改变任何上游许可。

相对Markdown链接仅补扩展名与必要伴随文件。真实训练协议与现有CPU机制结果分别说明，没有虚构生成、曲线、显存或成本。
'''.encode('utf-8')
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())]},ensure_ascii=False,indent=2)+'\n').encode('utf-8')
archive=P/'glm45-reward-gradients-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for n,b in sorted(payload.items()):
  info=zipfile.ZipInfo(n,(2026,10,22,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,b)
with zipfile.ZipFile(archive) as z:
 for n,b in payload.items():assert z.read(n)==b
for dest,src in [('case-v1.json','case-v1.json'),('cpu-report-v1.json','results/cpu-v1/report.json'),('run.py.txt','run.py'),('research-design-v1.txt','RESEARCH-DESIGN-V1.md')]:
 (P/dest).write_bytes((R/'labs/129-glm45-reward-gradients'/src).read_bytes())
assets=[{'site':'/labs/129-glm45-reward-gradients/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir())]
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode('utf-8'))
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/129-glm45-reward-gradients/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
report={'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'normalized_relative_links':changes}
for name,v in [('downloads-v1.json',assets),('package-v1.json',report)]: (O/name).write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(report))
