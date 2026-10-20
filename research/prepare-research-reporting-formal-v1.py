"""Integrate the reporting chapter, freeze display data and preserve reader links."""
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/124-research-reporting'
OUT=ROOT/'research/research-reporting-formal-v1'

def new(p, data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data.encode('utf-8') if isinstance(data,str) else data)
def write(p,obj):new(p,json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def edit(name,fn):
    p=ROOT/name;b=p.read_bytes();new(OUT/'before'/name,b);p.write_bytes(fn(b.decode('utf-8')).encode('utf-8'))
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)

assert not OUT.exists()
OUT.mkdir()
for name in ['HANDOFF.md','research/curriculum-independent-research.md','research/implementation-log.md']:
    new(OUT/'maintenance-before'/Path(name).name,(ROOT/name).read_bytes())
draft=ROOT/'research/research-reporting-intake-v1/candidate-first-draft.md'
raw=draft.read_bytes();assert sha(raw)=='6808aaf2a242463352d497f4cba988f1aca7be2c9f22375c56b2da3c0311a868'
new(OUT/'candidate-before.md',raw)
text=raw.decode('utf-8').replace('\r\n','\n')
text=once(text,'related:\n','related:\n  - lab-research-reporting\n')
text=once(text,'## 2 用五句话写出一份诚实的摘要','<ResearchReportingLab mode="claims" />\n\n## 2 用五句话写出一份诚实的摘要')
text=once(text,'## 4 把方法写到别人知道怎样重做，以及怎样查错','<ResearchReportingLab mode="denominators" />\n\n## 4 把方法写到别人知道怎样重做，以及怎样查错')
text=once(text,'完成下面六题，再用同样方式改写自己的项目。','在[Lab124实验页](/zh-cn/labs/research-reporting)下载报告、证据与标准库检查程序。先自行改写13句辨错题，再展开独立存放的作者讲评。\n\n完成下面六题，再用同样方式改写自己的项目。')
new(ROOT/'docs/zh-cn/course/17-independent-research/writing-research-reports.md',text)
edit('docs/.vitepress/theme/index.js',lambda s:once(s,"    app.component('AssistantResearchLab', defineAsyncComponent(() => import('./components/AssistantResearchLab.vue')))","    app.component('AssistantResearchLab', defineAsyncComponent(() => import('./components/AssistantResearchLab.vue')))\n    app.component('ResearchReportingLab', defineAsyncComponent(() => import('./components/ResearchReportingLab.vue')))"))
backlinks=['assistant-research-project','capability-improvement-project','small-language-model-project','reading-research-evidence','linking-results-runs-and-resources']
for stem in backlinks:
    edit('docs/zh-cn/course/17-independent-research/'+stem+'.md',lambda s:re.sub(r'^related:(\r?\n)',r'related:\1  - course-writing-research-reports\1',s,count=1,flags=re.M))
for path,kind,line in [
    ('docs/zh-cn/course/index.md','course','最后把三个项目的结果写成[可质疑、可复查的研究报告](./17-independent-research/writing-research-reports)，核清每一句结论的对象、分母与范围。'),
    ('docs/zh-cn/labs/index.md','lab','用[Lab124报告练习](./research-reporting)区分数值相符与推论成立，按真实记录修改摘要并补齐数据、模型和系统说明。')]:
    edit(path,lambda s,kind=kind,line=line:once(s,f'<ContentDirectory kind="{kind}" />',line+f'\n\n<ContentDirectory kind="{kind}" />'))
edit('README.md',lambda s:once(s,'264 篇内容页','266 篇内容页'))
edit('labs/124-research-reporting/README.md',lambda s:s+'\n## 正式课程与伴随文档\n\n继续阅读[完整课程](../../docs/zh-cn/course/17-independent-research/writing-research-reports.md)和[实验页](../../docs/zh-cn/labs/research-reporting.md)。网页两处互动分别展示13句核对与同一批材料的不同分母；数值匹配不会自动判断中文推论。\n\n为让三份历史报告的相对Markdown链接可读，evidence-v1另附7份原字节伴随文档，来源与SHA在companion-lock-v1.json。原9份计算来源及source-lock-v1.json保持不变。伴随指南中提到的完整训练/模型命令需要各原Lab的代码、数据和环境；本包只支持本课标准库报告检查，不包含前三个项目全部可执行依赖。\n')

# Keep original evidence immutable; copy the small Markdown link closure separately.
pairs=[(ROOT/'labs/122-capability-project/PROJECT-REPORT-v1.md',LAB/'evidence-v1/capability_report.md'),
       (ROOT/'labs/123-assistant-research/RESEARCH-REPORT-V1.md',LAB/'evidence-v1/assistant_report.md')]
companions={}
while pairs:
    src,dst=pairs.pop(0)
    for link in re.findall(r'\]\(([^)]+)\)',src.read_text('utf-8')):
        if link.startswith(('https:','http:','#','/')):continue
        orig=(src.parent/link.split('#')[0]).resolve();dest=(dst.parent/link.split('#')[0]).resolve()
        assert orig.is_relative_to(ROOT) and dest.is_relative_to(LAB/'evidence-v1') and orig.is_file()
        if dest in companions:
            assert companions[dest]==orig
            continue
        companions[dest]=orig
        if orig.suffix=='.md':pairs.append((orig,dest))
for dest,orig in companions.items():new(dest,orig.read_bytes())
write(LAB/'companion-lock-v1.json',{'scope':'original Markdown link companions only; their full experiment dependencies are not included',
      'files':[{'path':d.relative_to(LAB).as_posix(),'original':s.relative_to(ROOT).as_posix(),'bytes':s.stat().st_size,'sha256':sha(s.read_bytes())} for d,s in sorted(companions.items())]})

source_names=['labs/124-research-reporting/claims-v1.json','labs/124-research-reporting/source-lock-v1.json',
              'labs/124-research-reporting/results/mechanical-v1/report.json','labs/124-research-reporting/AUTHOR-REVIEW-V1.md',
              'labs/124-research-reporting/evidence-v1/evidence.json','labs/124-research-reporting/evidence-v1/questions.jsonl']
report=json.loads((LAB/'results/mechanical-v1/report.json').read_text('utf-8'))
questions=[json.loads(l) for l in (LAB/'evidence-v1/questions.jsonl').read_text('utf-8').splitlines()]
assert len(questions)==48
reviews=[
 ('收窄结论','没有处理差异，不能估计去重效果。','固定公开前缀删除0篇，两条输入相同，本批未启动去重效果比较。'),
 ('收窄结论','正确前缀下概率改善，不代表自主生成完成任务。','内容NLL下降，但同一新开发集严格生成仍为0/40。'),
 ('按此范围保留','分区、规则、运行和结果均明确。','当前40题新开发集，full-17081严格生成0/40；这不确定唯一失败原因。'),
 ('逐题核对','总数相同可能由丢失与新增抵消。','COPY24题保持1、丢失1、新增1、两边错21，原正确2题只保留1题。'),
 ('收窄结论','互斥分类的前序失败，使后续类别为0。','40题中17题未结束、23题格式错误，不能据此推断拒答能力。'),
 ('按此范围保留','数字属于同一批18题和指定段落指标。','描述性完整证据比例由14/18到16/18，增加11.11个百分点；模型质量未知。'),
 ('修正分母','16.67个百分点属于确认12题。','全部18题增加11.11个百分点；确认12题增加16.67个百分点。'),
 ('逐题核对','合计抵消掩盖了四个局部变化。','总覆盖32/36相同；P01/P04各少1段，P05/P06各多1段。'),
 ('区分算式与测量','参数元素占用不包含整个运行过程。','FP32参数元素约8.229GiB，峰值显存仍缺测。'),
 ('保留未定义','原正确分母为0，条件率没有定义。','原正确数0，条件保留率null；总体正确数另报0/8。'),
 ('按此范围保留','记录中没有模型回答质量。','model_results为null，不能从材料覆盖表推出模型准确率。'),
 ('收窄结论','增加了未研究的材料总体与模型质量主张。','保留C06的18题材料覆盖结论，把自然课堂问题放入后续研究。'),
 ('另查来源条款','字节一致不提供再分发授权。','逐项说明实际分发资产、来源与原条款；SHA不判断许可。')]
for row,review in zip(report['claims'],reviews,strict=True):
    row['author_review']={'label':review[0],'reason':review[1],'rewrite':review[2],
                         'origin':'本书作者教学讲评，非程序判断或外部审阅'}
data={'schema':'research-reporting-ui-v1','claims':report['claims'],'facts':report['facts'],
      'questions':questions,'metrics':json.loads((LAB/'evidence-v1/evidence.json').read_text('utf-8'))['metrics'],
      'sources':[{'path':n,'bytes':len((ROOT/n).read_bytes()),'sha256':sha((ROOT/n).read_bytes())} for n in source_names],
      'semantic_evaluation':False,'model_results':None}
write(ROOT/'docs/.vitepress/theme/data/research-reporting-examples.json',data)
write(OUT/'formal-edits.json',{'candidate_sha256':sha(raw),'candidate_unchanged':draft.read_bytes()==raw,
      'backlinks':backlinks,'formal_content':266,'navigation':7,'companions':len(companions),
      'companion_bytes':sum(s.stat().st_size for s in companions.values()),'ui_claims':13,'ui_questions_policies':48})
print(json.dumps({'formal_content':266,'companions':len(companions),'ui_bytes':(ROOT/'docs/.vitepress/theme/data/research-reporting-examples.json').stat().st_size}))
