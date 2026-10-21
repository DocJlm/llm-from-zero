"""Record actual completed intake and preserve the established handoff history."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'research/tinystories-intake-v1'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

# Actual additional selected-range reading, not whole-file reading.
implementation_path=ROOT/'research/manifests/tinystories-implementation-v1.json'
implementation=read(implementation_path)
for record in implementation['files']:
    if record['path'].endswith('modeling_gpt_neo.py'):
        assert [368,382] not in record['actual_ranges']
        record['actual_ranges'].append([368,382])
implementation['scope']='selected constructor, initialization and weight-tying ranges only; source never imported or executed; no full implementation-file reading credit'
write(implementation_path,implementation)

model_manifest_path=ROOT/'research/manifests/tinystories-model-metadata-v1.json'
manifest=read(model_manifest_path)
manifest['author_listing']['url']='https://huggingface.co/api/models?author=roneneldan&search=TinyStories&limit=100'
write(model_manifest_path,manifest)

ledger_path=ROOT/'research/reading/tinystories-model-metadata-v1.jsonl'
ledger=[json.loads(line) for line in ledger_path.read_text(encoding='utf-8').splitlines()]
arithmetic=read(BASE/'metadata-arithmetic-v1/report.json')
by_repo={row['repository']:row for row in arithmetic['rows']}
for item in ledger:
    row=by_repo[item['repository']]
    if item['path']=='config.json':
        pattern='单层global' if row['layers']==1 else 'global/local交替'
        item['knowledge_points']=[
            f"完整配置：d={row['hidden_size']}、N={row['layers']}、16头，每头{row['head_dim']}；{pattern}；词表50257、位置2048、局部窗口256。",
            f"默认绑定结构核算{row['configured_parameter_count']}参数元素；这是配置计算，不是已经读取权重。"]
        item['technical_caveats']=['intermediate_size为null，按对应代码取4d；不以发布名称代替参数量，不从配置容量推定原训练实际长度。']
    else:
        item['knowledge_points']=['完整README：基础生成示例引用EleutherAI/gpt-neo-125M分词器；max_length=1000为总长度，不能记为新增1000token；未执行示例。']
        if item['repository'].endswith('TinyStories-33M'):
            item['knowledge_points'].append('该卡额外列MIT文字、lr5e-4常量、weight_decay0.1、Adamβ0.9/0.95、context512、batch80、累积16；batch进程范围未说明。')
            item['technical_caveats']=['该卡文字不自动扩给另外13个模型；没有由batch80和累积16推断全局训练token预算。']
        else:
            item['technical_caveats']=['该卡未因33M另一张卡的文字而自动获得相同许可或训练超参；不采用平台自动生成的部署示例充当作者内容。']
ledger_path.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in ledger),encoding='utf-8')

inbox_path=ROOT/'research/model-source-inbox.json'
assert inbox_path.read_bytes()==(BASE/'before/research/model-source-inbox.json').read_bytes()
inbox=read(inbox_path)
def find_family(obj):
    if isinstance(obj,dict):
        if obj.get('family')=='Pythia/TinyStories':return obj
        for value in obj.values():
            found=find_family(value)
            if found is not None:return found
    if isinstance(obj,list):
        for value in obj:
            found=find_family(value)
            if found is not None:return found
family=find_family(inbox)
assert family is not None
family['state']='pythia_formal_and_cpu_done_tinystories_paper_read_model_paper_drafts_and_lab125_cpu_design_authored_pending_formal_integration'
family['reading_records'].extend(['reading/tinystories-primary-v1.md','reading/tinystories-paper-v2-pages.jsonl','reading/tinystories-model-metadata-v1.jsonl'])
family['next']='TinyStories v2 27页/24图、14配置/3卡和固定实现指定范围已读；两篇制作稿及Lab125原创CPU算术/单多卡设计已落盘，接正式专题/带读/实验页、数值互动与可迁移包后做站点验收。未读权重/分词器、未复现论文训练，家族不标全部完成。Pythia既有成果保留。'
family['tinystories_intake']={'checked_date':'2026-10-21','paper_version':'2305.07759v2','new_full_papers':1,'paper_pages':27,'numbered_figures':24,
 'model_configs':14,'model_cards':3,'unavailable_model_cards':11,'declared_weight_hashes':12,'weight_downloads':0,
 'manifest':'manifests/tinystories-model-metadata-v1.json','lab':'labs/125-tinystories-audit','formal_site_integrated':False}
write(inbox_path,inbox)

handoff_path=ROOT/'HANDOFF.md'
before=(BASE/'before/HANDOFF.md').read_bytes()
assert handoff_path.read_bytes()==before
marker='下方保留历史迁移记录。'.encode('utf-8')
tail=before[before.index(marker)+len(marker):]
# The established historical tail begins after the marker's line break.
tail_hashes=[]
for candidate in [tail,tail.lstrip(b'\r\n'),before[before.index(marker):]]:
    tail_hashes.append((len(candidate),sha(candidate)))
expected='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
historical=next((b for b in [tail,tail.lstrip(b'\r\n'),before[before.index(marker):]] if len(b)==12558 and sha(b)==expected),None)
assert historical is not None,tail_hashes
insert='''

> **最新续作定位（TinyStories原文/模型与Lab125制作稿）**：2026-10-21，Goal active，父b996ec66。原报告v2的27页正文、全部24编号图表已读，新增1篇全文；作者14配置/3份可得README及固定4.28实现指定范围已读。两稿8节/7节各6题、Lab125原创CPU算术与完整单/多卡设计已落盘，未正式接站。见research/reading/tinystories-primary-v1.md、research/tinystories-intake-acceptance-v1.json。
>
> **关键发现与实际检查**：发布1M配置按默认绑定结构为3745984参数；14名称只有12种声明权重SHA，两个普通/指令组共摘要，尚未下载验证权重。11份README404如实保留，33M卡许可/超参不扩给其他项。92缓存文件SHA、14逐张量形状/闭式/CPU核算相符；仓库外中文路径成功且拒绝覆盖、重复JSON键、布尔评分。5Markdown/5公式/6本地目标静态通过，两稿12完整答案。27文本/18实际图页；密集图未逐点取数，Poppler两字体警告保留。
>
> **直接下一步**：两稿在research/tinystories-intake-v1/{paper,model}-candidate.md，Lab125在labs/125-tinystories-audit。制作正式模型/带读/实验页，转换稿间相对链接，接真实数值互动与可迁移包，然后build、仓库外与桌面手机验收。当前正式266内容+7导航；不要重新把已读论文或旧Lab121去重停止实验当下一轮任务。
>
> **真实边界**：Lab125评分/概率为原创教学输入；12待用提示无输出，6训练/288生成仅计划。0模型构造/权重/分词/前向/训练/GPU/收费/依赖安装/新代理，本批无build/browser/HTTP验收。初始化L368—382补读，不计全源码。既有B音频听核沿用，Inter/大chunk/TTS再分发词窗等整书余项不替代完成；首版完成前保持私有持续同步，Goal不可标complete。
>
'''.encode('utf-8')
nl=before.index(b'\n')+1
after=before[:nl]+insert+before[nl:]
handoff_path.write_bytes(after)
assert after.endswith(historical)

log_path=ROOT/'research/implementation-log.md'
oldlog=(BASE/'before/research/implementation-log.md').read_bytes()
assert log_path.read_bytes()==oldlog
append='''

## 2026-10-21：TinyStories原报告全文、发布配置与Lab125制作稿

父b996ec6631125cf810e498ab8ca2a3efc8dec018。TinyStories 2305.07759v2全文27页/24编号图表已读，18实际PNG页；1篇新全文、27分页具体观察，不将参考33篇或下载文件计作通读。Poppler退出0但两字体警告保留，密集图不逐点取数。14固定config/3份README完整读，11份README404；5份固定实现文件只读构造/初始化/绑定指定范围，4.28.0/1同字节实现映射复用。92缓存文件身份核回，原件ignored不提交。

发布参数口径与名称分离：7种结构核算3745984至78748672，14项逐形状/闭式/新CPU程序一致；14名称12个声明权重摘要，两组普通/指令别名，未下载权重验证。33M卡MIT文字与超参只按该卡记录，batch进程范围未知。论文评分归一化、50×10相关、重复4-gram截断、ROUGE符号/哨兵、复杂模板、缩放指数/图号与神经元层号疑点明确，不补造原训练合同。

两篇完整制作稿8/7节各6题，Lab125原始事实摘录、标准库程序、原创重叠/归一化/贪心/分组缺失例、12待用提示、CPU至单/四卡研究设计完成。CPU一次实际运行与仓库外中文路径一致；外部4次CLI含1成功3预期拒绝，四边界函数和协议算术核回，临时目录校界后清理。6训练/288生成是设计，不是结果，Lab121原去重停止与所有旧结果不改。5Markdown/5公式/6本地目标通过；仅稿件互链和当前ID核，不算正式路由/build/browser验收。

来源笔记reading/tinystories-primary-v1.md与接受记录tinystories-intake-acceptance-v1.json；队列更新但家族未标完成。接下来正式模型/带读/Lab125页、数值互动、可迁移包与站点验收，再全部目标余项。当前仍266内容+7导航，Goal active；0模型/权重/分词/前向/训练/GPU/收费/依赖安装/新代理，沿用B音频听核。首LF/历史12558B/日志追加保留，持续私有commit/push，完整首版前不公开。
'''.encode('utf-8')
log_path.write_bytes(oldlog+append)

cpu=read(BASE/'cpu-verification-v1/report.json')
static=read(BASE/'static-v1/report.json')
assert cpu['passed'] and static['passed']
acceptance={'passed':True,'date':'2026-10-21','parent_commit':'b996ec6631125cf810e498ab8ca2a3efc8dec018',
 'scope':'primary reading, original drafts and bounded CPU arithmetic/design intake; not first-edition completion or formal-site acceptance',
 'new_full_papers':1,'paper_pages':27,'numbered_figures':24,'actual_png_pages':18,
 'model_configs_read':14,'readmes_read':3,'readmes_unavailable':11,'implementation_full_files_read':0,
 'source_identity_files_checked':92,'shape_arithmetic_models':14,'declared_weight_hashes':12,'actual_weights_downloaded':0,
 'drafts':2,'full_exercise_answers':12,'cpu_report':'labs/125-tinystories-audit/results/cpu-v1/report.json',
 'verification_report':'research/tinystories-intake-v1/cpu-verification-v1/report.json',
 'static_report':'research/tinystories-intake-v1/static-v1/report.json',
 'static_markdown':len(static['rows']),'static_formulas':sum(r['formulas'] for r in static['rows']),
 'static_local_links':sum(len(r['local_links']) for r in static['rows']),
 'outside_cli_attempts':4,'outside_cli_successes':1,'expected_cli_refusals':3,
 'boundary_cases':cpu['boundary_cases'],'planned_training_runs':6,'planned_generation_records':288,
 'model_calls':0,'training_updates':0,'gpu_runs':0,'browser_checks':0,'site_builds':0,'new_independent_agents':0,
 'formal_catalog':{'course':180,'models':20,'papers':30,'labs':35,'resources':1,'navigation':7},
 'preservation':{'handoff_first_lf_insertion':True,'historical_tail_bytes':len(historical),'historical_tail_sha256':sha(historical),
 'implementation_log_original_prefix':True,'existing_scientific_artifacts_modified':False},
 'limitations':['metadata hashes not locally downloaded weights','draft crosslinks not formal routes','CPU examples are authored not model measurements','no training executor for new design','no formal site/package/browser acceptance','same-author checks not independent review'],
 'next':'Integrate TinyStories model/paper/Lab125 pages, interactive arithmetic and portable reader package; then bounded build/browser/mobile acceptance.',
 'goal_status':'active','repository_visibility_required':'PRIVATE'}
write(ROOT/'research/tinystories-intake-acceptance-v1.json',acceptance)
print(json.dumps({'recorded':True,'historical_tail_bytes':len(historical),'source_reading_scope_updated':True,'goal':'active'},ensure_ascii=False))
