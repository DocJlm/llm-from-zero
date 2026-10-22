from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in paths:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
report={}
def insert_after_first_lf(name,note):
 p=R/name;old=p.read_bytes();pos=old.index(b'\n')+1;added=note.encode('utf-8');new=old[:pos]+added+old[pos:];p.write_bytes(new)
 assert new[:pos]+new[pos+len(added):]==old
 report[name]={'mode':'insert_after_first_actual_LF','old_sha256':hashlib.sha256(old).hexdigest(),'added_bytes':len(added),'prior_bytes_preserved':True}
insert_after_first_lf('HANDOFF.md','''

> **最新续作定位（GLM5.1/5.2、Bebop与Lab132研究批）**：2026-10-22，Goal active，父78d43645。本批Bebop30页/26原页PNG+图10局部、两官方博客完整可见正文/12可用图态、32文件或区段按范围登记；两候选稿各8节6答案，Lab132落盘。正式仍285内容+7导航，未新增正式网页。见research/reading/glm-next-primary-v1.md及glm-next-primary-acceptance-v1.json。
>
> **实证与审校**：2025分布对/完整条件概率树每run精确核，2CPU运行合390反向/386向量更新/1152FD，仓库外中文空格复制脚本结果同SHA，3拒绝用例。纠正熵/maxp单调的适用范围、概率乘积条件、bonus差一与长任务/吞吐基准；保留图10相关系数等来源冲突。0模型训练/采样rollout/GPU/费用/新依赖/新代理。后续3432参数/12run/28704768节点均设计未执行。
>
> **直接下一步**：先读5.2 IndexShare所链的IndexCache（2603.12201v1，当前只摘要）并补采用范围，再将本批两稿/Lab132接正式页、交互、便携包及浏览器验收；然后继续5.3/Flash和其余全家族/多模态/Datawhale Notebook练习媒体/全书总验收。旧Datawhale三篇不重复授全文，7+4+4图未映射；5.1视频未完整看。B音频完整听核沿确认。
>
> **收尾**：glmnextresearch已关，无本地预览、CPU或浏览器待poll。原引用快照/DOM不提交，首LF插入与历史尾12558B不变、实施日志仅追加。持续私有commit/push，完整首版前不公开、不启Pages、不标complete。

''')
insert_after_first_lf('research/first-edition-remaining-20261021.md','''
> 2026-10-22续更：GLM5.1/5.2官方博客、Bebop30页、32文件范围与Lab132完成研究批；两个候选稿尚未正式集成。正式仍285内容+7导航。下一IndexCache全文（目前仅摘要），再两稿/Lab132三页/交互/包/网页验收，5.3等其余范围继续。当前证据以reading/glm-next-primary-v1.md及glm-next-primary-acceptance-v1.json为准，不把旧下步/计数当现状。

''')
p=R/'research/implementation-log.md';old=p.read_bytes()
p.write_bytes(old+'''

## 2026-10-22 GLM5.1/5.2、Bebop与Lab132原始研究

父78d43645，Bebop30页文字/26原页PNG+图10局部；两个官方博客完整可见正文及12可用图态，5.1视频/655帧未全看；32文件全文/diff/重复/区段/metadata分开。固定HF5.1/5.2、Transformers5.12.0与SGLangPR26312，未跑上游；IndexShare链接真题名IndexCache，目前仅摘要。Datawhale前三篇新增全文信用0，15图未映射。

两候选稿各8节6答案/论文4公式、Lab132精确2025分布对与条件树；2CPU run390反向/386向量更新/1152FD，仓库外中文空格复制脚本结果SHA一致，3拒绝正常。无模型/分词/Jinja/GPU/采样rollout/费用/依赖/新代理。512键/3432参数/4loss3seed12run/28704768节点等均后续设计，未实施。

核保熵/maxp不普遍单调、早步权重不总更大、q小不保证无关、softmax交叉项、clip反向、gamma+1位置与计数；图10等冲突与5.2基准分母保留。Markdown/本地链接/KaTeX、source/cache SHA和维护字节由本批脚本检查。正式仍285+7，无正式前端变更，不重跑旧277测试/build；glmnextresearch已关无服务/待poll。下一IndexCache全文及三正式页/交互/便携包，再全部其余目标；B听核沿确认。持续私有备份，Goal active。
'''.encode())
assert p.read_bytes().startswith(old);report['research/implementation-log.md']={'mode':'append_only','old_bytes':len(old),'prefix_sha256':hashlib.sha256(old).hexdigest(),'prefix_preserved':True}
p=R/'research/model-source-inbox.json';old=p.read_bytes();text=old.decode('utf-8');before=json.loads(text)
family=next(x for x in before['families'] if x['family']=='GLM');start=text.rfind('{',0,text.index('"family": "GLM"'));parsed,end=json.JSONDecoder().raw_decode(text,start);assert parsed==family
family['entries'][-1]['later_followup_record']='reading/glm-next-primary-v1.md'
family['entries'].append({'name':'GLM-5.1/5.2 and Bebop selected primary research',
 'state':'primary_reading_and_two_candidates_lab132_done_formal_integration_pending',
 'source_manifest':'manifests/glm-next-primary-v1.json','acceptance':'glm-next-primary-acceptance-v1.json',
 'reading_scope':'Bebop30 pages26 page PNGs1 detail;2 full visible blogs12 usable visual states;32 bounded file scopes',
 'model_draft':'research/glm-next-primary-v1/model-candidate.md','paper_draft':'research/glm-next-primary-v1/paper-candidate.md',
 'lab':'labs/132-bebop-rejection','execution':'2 original CPU probability/autograd runs;390 backwards;no model/GPU/upstream code',
 'pending':'IndexCache full paper;GLM5.1 video and unreviewed linked media;unmapped Datawhale15 images;5.3/Flash;formal pages/interactions/package/browser acceptance'})
family['state']='historical_through_GLM5_formal_done_GLM51_GLM52_Bebop_primary_selected_done_family_incomplete'
family['next']='先读IndexCache2603.12201v1全文（目前只摘要），再将GLM5.1/5.2与Bebop两稿/Lab132接正式页、交互、包及浏览器验收；5.3/Flash、其他家族、多模态与全部阅读验收继续。'
family['reading_records']+=['reading/glm-next-primary-v1.md','reading/glm-next-primary-pages-v1.jsonl','reading/glm-next-primary-files-v1.jsonl']
nl='\r\n' if '\r\n' in text[start:end] else '\n'
replacement=json.dumps(family,ensure_ascii=False,indent=2).replace('\n','\n    ').replace('\n',nl)
new=text[:start]+replacement+text[end:];p.write_bytes(new.encode())
after=json.loads(new);assert [x for x in before['families'] if x['family']!='GLM']==[x for x in after['families'] if x['family']!='GLM']
assert new[:start]==text[:start] and new[start+len(replacement):]==text[end:]
report['research/model-source-inbox.json']={'mode':'GLM_object_only','all_bytes_outside_GLM_object_preserved':True,'non_GLM_families_preserved':True}
tail=(R/'HANDOFF.md').read_bytes()[-12558:];assert hashlib.sha256(tail).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
report['handoff_tail']={'bytes':12558,'sha256':hashlib.sha256(tail).hexdigest()}
(D/'maintenance-preservation.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(report,ensure_ascii=False))
