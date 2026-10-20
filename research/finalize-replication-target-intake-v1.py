from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/replication-target-intake-acceptance-v1.json'
assert not DEST.exists()
def raw(path):return (ROOT/path).read_bytes()
def sha(data):return hashlib.sha256(data).hexdigest()
def obj(path):return json.loads(raw(path))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='72cf6ba9088c8024c13fffe66c7dc6eb32d17957'
candidate=obj('research/replication-target-candidate-static-v2.json')
assert candidate['passed'] and sha(raw(candidate['file']))==candidate['sha256']
assert not (ROOT/'docs/zh-cn/course/17-independent-research/reproducing-a-specific-claim.md').exists()
assert sha(raw('research/replication-target-intake-v1/candidate-first-draft.md'))==obj('research/replication-target-candidate-static-v1.json')['sha256']
run=obj('labs/117-replication-target/results/reference-v1/validation.json')
assert run['passed'] and run['upstream_linear_executed'] and not run['paper_training_reproduced']
for item in run['sources']:
    assert sha(raw(item['path']))==item['sha256']
    assert raw(item['path'])==raw('labs/117-replication-target/results/reference-v1/'+Path(item['path']).name)
report=obj('labs/117-replication-target/results/reference-v1/execution/report.json')
assert len(report['cases'])==9 and sum(len(c['states']) for c in report['cases'])==45
assert report['passed'] and report['benchmark_results'] is None and report['runtime']['matches_declared_torch_version']
assert report['runtime']['device']=='cpu' and report['runtime']['cuda_build'] is None
for item in report['sources'].values():
    b=Path(item['path']).read_bytes();assert len(b)==item['bytes'] and sha(b)==item['sha256']
for name in ['fixture-v1.json','protocol-v1.json','replicate_v1.py','oracle_v1.py']:
    assert raw('labs/117-replication-target/'+name)==raw('labs/117-replication-target/results/reference-v1/execution/'+name)
assert obj('research/replication-target-reader-source-v1/validation.json')['passed']
manifest=obj('research/manifests/replication-target-sources-v1.json')
for group in ['documents','installed_selected_sources']:
    for item in manifest[group]:assert sha(raw(item['file']['path']))==item['file']['sha256']
assert sha(raw(manifest['upstream']['file']['path']))==manifest['upstream']['file']['sha256']
marker='下方保留历史迁移记录。'.encode()
tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
prefix='''> **最新续作定位（1703完整候选与Lab117真实小层执行）**：2026-10-20，Goal active，父72cf6ba9。1703“复现之前，先固定要检查的那条结论”八节34小节/32公式6显示/六题五来源，完整作者复读后27482B/SHA c38b00a783b5044c015a06bdb3e609f20c3e5f23777390a607ecbb4e30e28222，6bc8b2严格静态v2通过。候选首稿保留；正式仍250内容+7导航，未挂1703占位页。
>
> **真实新证据**：Lab117协议/输入先冻结，0b2bde六合同检查、一次固定上游Linear CPU执行（八非零条件+一零B，共45状态）、一次已有目录拒绝通过。5afaa8读九条件摘要：float64/32输出最大差约4.44e−16/1.19e−7，合并状态与重复调用按预定规则；两种错误参考在非零B被识别、零B却仍通过。eval/train返回None、bias仍可训练如实保留，未修补上游，没有优化或训练模型。原输入/源/协议/输出和SHA均存。
>
> **阅读与入口**：重读固定layers.py311行与许可，Pineau四页文字及p4图，PyTorch固定2.9.1文档和安装源码仅记录范围；不是新增全文论文/Datawhale信用。默认环境无torch，采用既有2.9.1+cpu无安装。源文HTTP403后改取同项目固定tag，失败摘要保留；Context7混入main未冒称固定版本证据。2724ce读者取源脚本实际下载两原件，与旧SHA一致，原件仍在.references忽略。见reading/replication-target-primary-v1.md与intake-v1.md。
>
> **直接下一步**：用已有真实数据做“零B辨别力”和“五步合并状态”两互动，正式1703/Lab117/原创下载与目录，再生产站验收，随后1704。不要再首次执行旧45状态或Lab53矩阵；打包不含上游/依赖，独立包运行需如实记录新路径/时间。完整原目标、1704—1710/三项目/家族/原文/Datawhale/全书验收及完整公开范围保持。
>
> **状态边界**：本轮确实执行上游小层，但没有语言模型训练、权重、GPU、性能/云费用、主站build/browser、新代理或公开部署。B两完整音频已获用户听核确认，不再pending/重复问；首秒/词时间与TTS再分发仍分别核。所有本批命令终止、无待poll；上一轮本轮progress，持续私有同步。HANDOFF首LF前缀/历史12558B、课程前缀、日志追加，旧1607不改。
>

'''
def prepend(path,text):
    b=raw(path);i=b.index(b'\n')+1;(ROOT/path).write_bytes(b[:i]+b'\n'+text.encode('utf-8')+b[i:])
prepend('HANDOFF.md',prefix)
prepend('research/curriculum-independent-research.md','''> **1703候选与Lab117进展**：2026-10-20，父72cf6ba9。完整八节/六题候选、来源定点复核、全章作者复读与固定上游小层九条件45状态已完成，正式仍250+7。按reading/replication-target-intake-v1.md接两互动、正式课程/实验包和站点验收，再1704；不重跑旧矩阵，不把小层检查称为论文训练复现。全书其余范围保持。

''')
assert raw('HANDOFF.md').split(marker,1)[1]==tail
log='''\n## 2026-10-20 — 1703复现目标候选与Lab117固定上游小层\n\n父72cf6ba9，上一轮progress、本轮progress。f95063核HEAD/干净树/AGENTS与第17编计划。3a1a2e/7e63d9对1004/Lab53排重，不重跑旧原创网络矩阵；转为具体复现对象、实现/环境/目标差异与实际上游小层。layers.py全311行和MIT重读，仅Linear执行；Pineau四页文字/p4图，PyTorch2.9.1数值/随机性与安装Module/assert_close局部读证见primary-v1。Context7查询混有main，以安装源和固定tag作版本证据。fea81d docs源文403、646a05核目录空，5b91af换同项目公开tag成功，原脚本/摘要保留，无ACM阅读信用。\n\nLab117先冻结protocol/fixture/source身份，再0b2bde六标准库合同检查、一次CPU固定Linear九条件45状态、一次已有目录拒绝。真实torch2.9.1+cpu、无安装/优化器/GPU，dtype64/32、存储方向和合并开关有明确边界。5afaa8读回全部条件摘要、返回None/bias可训练、原stderr和拒绝栈；输出最大差约4.44e−16/1.19e−7，非零B识别漏缩放/双倍参考，零B不能。没有全语言模型训练、质量或资源成绩。2724ce实际读者下载器取layers/许可，身份与旧原件一致，18a890读回输出，.references排除提交。\n\n61c7aa候选首稿27296B/d10a226c，八节34小节32公式6显示六题五来源；a51543/7f11ff/043e89完整作者复读及运行器/标量参考读回，104d90保存首稿。补Dropout条件、容差和rank分开记、重复加增量措辞及状态，18a890读修改段和检查/下载器，6bc8b2静态v2通过27482B/c38b00a783b5044c015a06bdb3e609f20c3e5f23777390a607ecbb4e30e28222。原执行代码/协议/数据不改，不为文字改动重跑矩阵。新增未填差异模板、完整取源/环境/运行说明。\n\n直接两项实际结果互动、正式1703/Lab117/原创包/站点检查，再1704。正式250+7无本批主站build/browser，新代理/模型权重/云费用/公开站均无，所有命令终止无待poll。B完整两段用户听核已确认、不重复问；短窗/词时间/TTS再分发按范围另核。17编其余/三综合项目/家族/原文/Datawhale/整书完整公开保持。持续私有commit/push，历史后缀12558B、课程前缀、日志追加；旧1607不改。\n'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf-8'))
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv')) for p in files)
receipt={'parent':parent,'scope':'1703 candidate and finite pinned upstream Linear execution; not paper training, formal1703 or whole-book acceptance',
         'previous_turn':'progress','current_turn':'progress','goal_status':'active','candidate':candidate,
         'lab_validation':'labs/117-replication-target/results/reference-v1/validation.json',
         'reader_source_validation':'research/replication-target-reader-source-v1/validation.json',
         'source_manifest':'research/manifests/replication-target-sources-v1.json',
         'upstream_linear_executed':True,'cases':9,'states':45,'contract_checks':6,
         'language_model_training':False,'gpu_used':False,'dependency_install':False,'site_build':False,'browser':False,
         'formal_content':250,'navigation':7,'new_full_paper_credit':False,'new_datawhale_credit':False,
         'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
         'pending':['two targeted interactions from retained observations','formal1703/Lab117 and reader package/site checks','1704 and all remaining approved book scope','B short-window/word alignment if adopted and TTS redistribution final audit'],
         'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
DEST.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files_before_receipt':len(files),'candidate_bytes':candidate['bytes'],'upstream_cases':9,'states':45,'formal_content':250,'goal':'active'}))
