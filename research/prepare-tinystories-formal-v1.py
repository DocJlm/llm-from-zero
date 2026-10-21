"""Integrate original TinyStories drafts; preserve intake and scientific records."""
import hashlib,json,shutil
from pathlib import Path

R=Path(__file__).resolve().parents[1]
O=R/'research/tinystories-formal-v1'
O.mkdir(exist_ok=False)
before=['HANDOFF.md','README.md','research/implementation-log.md','research/model-source-inbox.json',
        'docs/.vitepress/theme/index.js','docs/zh-cn/models/index.md','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md',
        'docs/zh-cn/models/pythia.md','docs/zh-cn/course/17-independent-research/small-language-model-project.md',
        'docs/zh-cn/labs/small-lm-project.md','labs/125-tinystories-audit/README.md']
for name in before:
    out=O/'before'/name;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes((R/name).read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
lab=R/'labs/125-tinystories-audit'
initial=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
         for p in lab.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc']
(O/'lab-before.json').write_text(json.dumps(initial,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def edit(name,fn):
    p=R/name;s=p.read_text(encoding='utf-8');new=fn(s);assert s!=new,name;p.write_text(new,encoding='utf-8')
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new,1)
for kind in ['model','paper']:
    raw=(R/f'research/tinystories-intake-v1/{kind}-candidate.md').read_text(encoding='utf-8')
    raw=once(raw,'code: labs/125-tinystories-audit','code: labs/125-tinystories-audit/README.md')
    raw=once(raw,'related:\n','related:\n  - lab-tinystories-audit\n')
    if kind=='model':
        raw=once(raw,'[TinyStories带读稿](./paper-candidate.md)','[TinyStories原文带读](/zh-cn/papers/tinystories)')
        raw=once(raw,'这些是配置与源码核算值，不是对下载权重逐张量验过的数字。','<TinyStoriesLab mode="parameters" />\n\n这些是配置与源码核算值，不是对下载权重逐张量验过的数字。')
        raw=once(raw,'不需要先租GPU才能学习这个系列。','[Lab125](/zh-cn/labs/tinystories-audit)提供本页参数算式、声明摘要分组与原创测量反例的CPU程序，以及完整后续研究协议。\n\n不需要先租GPU才能学习这个系列。')
    else:
        raw=once(raw,'另一个重要条件写在图4图注：','<TinyStoriesLab mode="normalization" />\n\n另一个重要条件写在图4图注：')
        raw=once(raw,'原文第17—18页的符号在集合、多重集与precision下标上有不清楚的地方，','<TinyStoriesLab mode="overlap" />\n\n原文第17—18页的符号在集合、多重集与precision下标上有不清楚的地方，')
        raw=once(raw,'可以分三层安排后续工作：','[Lab125](/zh-cn/labs/tinystories-audit)已经把下面第一层做成可下载运行的标准库练习，并为后续宽深比较写出数据、更新、恢复和评价协议。其评分与概率数值是原创教学输入，尚无该协议的训练或生成结果。\n\n可以分三层安排后续工作：')
    out=R/f'docs/zh-cn/{kind}s/tinystories.md';assert not out.exists();out.write_text(raw,encoding='utf-8')
for name,ids in [
    ('docs/zh-cn/models/pythia.md',['model-tinystories']),
    ('docs/zh-cn/course/17-independent-research/small-language-model-project.md',['model-tinystories','paper-tinystories','lab-tinystories-audit']),
    ('docs/zh-cn/labs/small-lm-project.md',['lab-tinystories-audit'])]:
    edit(name,lambda s,ids=ids:once(s,'related:\n','related:\n'+''.join('  - '+i+'\n' for i in ids)))
for name,kind,line in [
    ('docs/zh-cn/models/index.md','model','从[TinyStories](./tinystories)区分模型名称、结构容量与发布文件身份，并把小模型的故事任务放回明确的研究范围。'),
    ('docs/zh-cn/papers/index.md','paper','读[TinyStories原文](./tinystories)，沿生成材料、评分、重叠与神经元图，判断每项观察能支持多大的结论。'),
    ('docs/zh-cn/labs/index.md','lab','用[Lab125](./tinystories-audit)在CPU上核参数与测量口径，再按完整协议设计单卡和多卡研究。')]:
    edit(name,lambda s,kind=kind,line=line:once(s,f'<ContentDirectory kind="{kind}" />',line+f'\n\n<ContentDirectory kind="{kind}" />'))
edit('README.md',lambda s:once(s,'266 篇内容页','269 篇内容页'))
edit('docs/.vitepress/theme/index.js',lambda s:once(s,"    app.component('MermaidDiagram', MermaidDiagram)","    app.component('TinyStoriesLab', defineAsyncComponent(() => import('./components/TinyStoriesLab.vue')))\n    app.component('MermaidDiagram', MermaidDiagram)"))
edit('labs/125-tinystories-audit/README.md',lambda s:once(s,'本目录当前是可从私有仓库运行的实验制作稿，尚未形成独立下载包或正式站点实验页。后续接站时保留这些真实边界。','完整[实验页](../../docs/zh-cn/labs/tinystories-audit.md)、[模型专题](../../docs/zh-cn/models/tinystories.md)与[原文带读](../../docs/zh-cn/papers/tinystories.md)给出阅读路径；下载包保留这些文档与根许可。网页数值互动不运行模型，后续研究设计继续按计划与实际结果分开。'))
dest=R/'docs/.vitepress/theme/data/tinystories-facts.json'
assert not dest.exists();dest.write_bytes((lab/'facts-v1.json').read_bytes())
print(json.dumps({'new_pages':2,'planned_lab_page':1,'formal_content_after_lab_page':269,'ui_data_is_exact_facts_copy':True}))
