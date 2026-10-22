from pathlib import Path
import hashlib,json,re,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm5-formal-v1';P=R/'docs/public/labs/131-glm5-async-credit';P.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
names=[p.relative_to(R).as_posix() for p in sorted((R/'labs/131-glm5-async-credit').rglob('*')) if p.is_file()]
names+=['docs/zh-cn/models/glm5.md','docs/zh-cn/papers/glm5.md','docs/zh-cn/labs/glm5-async-credit.md','LICENSE.md','THIRD_PARTY_NOTICES.md','research/manifests/glm5-primary-v1.json','research/reading/glm5-primary-files-v1.jsonl','research/reading/glm5-primary-pages-v1.jsonl','research/glm5-primary-v1/arithmetic-and-config-checks.json','research/glm5-primary-v1/run-before-detach-display.py']
payload={n:(R/n).read_bytes() for n in names}
name='labs/131-glm5-async-credit/README.md';s=payload[name].decode()
for a,b in [('(../../research/glm5-primary-v1/model-candidate.md)','(../../docs/zh-cn/models/glm5.md)'),('(../../research/glm5-primary-v1/paper-candidate.md)','(../../docs/zh-cn/papers/glm5.md)'),('(../../docs/zh-cn/course/11-reinforcement/ppo-clipping.md)','(/zh-cn/course/11-reinforcement/ppo-clipping)'),('GLM-5模型稿','GLM-5模型专题'),('原文带读稿','原文带读')]:s=s.replace(a,b)
payload[name]=s.encode()
notes='''# Lab131来源、修改与执行范围

run.py、training-design.md和两版CPU结果是本书原创；包内这些文件保持仓库原字节。README只修改候选稿/主线链接和相应称呼。首版脚本展示时有requires_grad转scalar警告，保存在research/glm5-primary-v1/run-before-detach-display.py；当前脚本显式detach展示值，结果SHA相同。没有复制或执行上游slime代码。

原文GLM-5 v2（2026-02-24）：https://arxiv.org/abs/2602.15763v2 。40页全部印刷文字实际阅读，26页PNG覆盖13图13表；图3微小榜单只核标题与强调的排名，非全部底层排名审计。附录示例提示是参考数据，不是本包操作指令。论文CC-BY4.0，PDF与图像未包含。

固定仓库：https://github.com/zai-org/GLM-5/tree/83c03d317378f86f0a012f7c4cd48b6243c7e69b 。README按此前相同SHA去重，LICENSE与已读GLM-V相同。代码Apache2.0；两个HF模型卡标MIT，inventory无独立LICENSE；不要把代码许可外推全部权重。普通模型c183ef8c61faee82855eca1ed9bb3a9a7ce3b0b2，FP8模型4f96cc5eec29dcee5d6ded54f7ffe889438f9516。

slime固定18868a79b0b083a093798a94ed0f8cb4f71b9c14，仅核ppo_utils和loss的采用区段、两份测试、LICENSE差异。十月源码不等于二月训练快照。24文件台账为7全文、2完整diff、1完整结构差异、3区段、5重复、6元数据；3旧Datawhale文章只对账，未重复授全文信用。模型/分词器权重、博客与部署recipes/媒体、完整训练后端、后续5.x研究未由本批覆盖。

CPU程序每次160个标量目标/反向/更新，120有限差分、40边界检查。原制作批三次成功运行与3预期拒绝；不是模型前向、训练、分词、rollout或GPU实验。网页解析对照来自同一组CPU结果。梯度反例说明计算图差异，不断言作者实际训练错误。40层描述与41字符布局、78主层对80描述、卡/论文分数等差异详纸面算术和台账。

后续训练2048任务键、3SFT/9RL、41952主采样/10739712新token是有界设计；数据生成器、模型与GPU执行器尚未实现。无默认租卡、收费API或模型下载。运行当前CPU程序需要已有PyTorch，参考环境Python3.13.7/PyTorch2.9.1+cpu；本包不包含依赖。

LICENSE.md和THIRD_PARTY_NOTICES.md保留整书许可。/zh-cn/、/labs/链接与Vue交互需要完整网站；本包是可运行的CPU实验与说明，不是离线整站。.references路径只指制作缓存，不包含上游快照、凭据、虚拟环境或权重。
'''
payload['SOURCE-NOTES.md']=notes.encode()
payload['START.txt']='''Lab131：同值异梯度与轨迹记录

解压后保留目录结构，在已有PyTorch的Python环境中，从包根目录执行：
python -B -X utf8 labs/131-glm5-async-credit/run.py --out labs/runs/my-cpu-run

输出目录必须不存在；重跑使用新目录。脚本不联网，不加载模型/分词器，不跑上游代码。
本包参考Python3.13.7、PyTorch2.9.1+cpu；不自动安装或升级依赖。
先读labs/131-glm5-async-credit/README.md。默认结果应与cpu-run-v2/results.json相同；provenance环境字段随电脑变化。
training-design.md是后续实验设计，不是GPU实测。三篇正式说明在docs/zh-cn；站点链接和Vue交互需完整网站。
SOURCE-NOTES.md记录来源与未知，MANIFEST.json列除自身外每个成员的SHA。
'''.encode()
payload['MANIFEST.json']=(json.dumps({'scope':'all members except this manifest','files':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())]},ensure_ascii=False,indent=2)+'\n').encode()
archive=P/'glm5-async-credit-v1.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for n,b in sorted(payload.items()):
  info=zipfile.ZipInfo(n,(2026,10,22,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,b)
with zipfile.ZipFile(archive) as z:
 for n,b in payload.items():assert z.read(n)==b
for dest,src in [('run.py.txt','run.py'),('training-design-v1.txt','training-design.md'),('cpu-reference-v2.json','cpu-run-v2/results.json'),('cpu-provenance-v2.json','cpu-run-v2/provenance.json')]:
 (P/dest).write_bytes((R/'labs/131-glm5-async-credit'/src).read_bytes())
(P/'source-notes-v1.txt').write_bytes(notes.encode());(P/'source-manifest-v1.json').write_bytes((R/'research/manifests/glm5-primary-v1.json').read_bytes())
assets=[{'site':'/labs/131-glm5-async-credit/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(P.iterdir())]
(P/'SHA256SUMS.txt').write_bytes(''.join(f"{a['sha256']}  {Path(a['site']).name}\n" for a in assets).encode())
p=P/'SHA256SUMS.txt';assets.append({'site':'/labs/131-glm5-async-credit/'+p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
for n,j in [('package-v1.json',{'archive':archive.relative_to(R).as_posix(),'members':len(payload),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'changed_in_package_only':[name]}),('downloads-v1.json',assets)]:
 (O/n).write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'members':len(payload),'archive_bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'assets':len(assets)}))
