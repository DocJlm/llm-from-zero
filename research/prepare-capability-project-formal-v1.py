from pathlib import Path
import json,hashlib,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/capability-project-formal-v1'
LAB=ROOT/'labs/122-capability-project'
PUBLIC=ROOT/'docs/public/labs/122-capability-project'
PUBLIC.mkdir(parents=True,exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def new(path,b):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(b.encode() if isinstance(b,str) else b)
def once(text,old,value):
    assert text.count(old)==1,old
    return text.replace(old,value)
candidate=ROOT/'research/reading/capability-project-course-candidate.md'
raw=candidate.read_bytes()
assert sha(raw)=='b650e00c2d3ae5fedebb0a501c9fc73d93fc66e2161fdf39f6e236c4ce9197bc'
new(OUT/'candidate-before.md',raw)
text=raw.decode()
text=once(text,'### 6.2 总正确数相同，原来的题也可能换了一批','<CapabilityProjectLab mode="outcomes" />\n\n### 6.2 总正确数相同，原来的题也可能换了一批')
text=once(text,'### 6.3 把失败输出和成功的执行分开读','<CapabilityProjectLab mode="retention" />\n\n### 6.3 把失败输出和成功的执行分开读')
new(ROOT/'docs/zh-cn/course/17-independent-research/capability-improvement-project.md',text)
p=ROOT/'docs/.vitepress/theme/index.js';text=p.read_bytes().decode()
text=once(text,"import { onMounted, onBeforeUnmount, nextTick, watch } from 'vue'","import { onMounted, onBeforeUnmount, nextTick, watch, defineAsyncComponent } from 'vue'")
m=re.search(r"    app.component\('SmallLmProjectLab', SmallLmProjectLab\)(\r?\n)",text);assert m
text=text[:m.end()]+"    app.component('CapabilityProjectLab', defineAsyncComponent(() => import('./components/CapabilityProjectLab.vue')))"+m.group(1)+text[m.end():]
p.write_bytes(text.encode())
backlinks=['docs/zh-cn/course/17-independent-research/small-language-model-project.md',
    'docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md',
    'docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md',
    'docs/zh-cn/course/10-finetuning/checking-retained-abilities.md',
    'docs/zh-cn/models/qwen3.md','docs/zh-cn/papers/qwen3.md']
for rel in backlinks:
    p=ROOT/rel;text=p.read_bytes().decode();assert '  - course-capability-improvement-project' not in text
    m=re.search(r'^related:(\r?\n)',text,re.M);assert m
    p.write_bytes((text[:m.end()]+'  - course-capability-improvement-project'+m.group(1)+text[m.end():]).encode())
for rel,kind,line in [
    ('docs/zh-cn/course/index.md','course','接着完成[能力适配综合项目](./17-independent-research/capability-improvement-project)，同时检查新题、旧题、证据不足判断与实际代价。'),
    ('docs/zh-cn/labs/index.md','lab','用[能力适配项目](./capability-project)复查同一基座的全量与LoRA结果，保留所有旧题配对、零分母和原始失败。')]:
    p=ROOT/rel;p.write_bytes(once(p.read_bytes().decode(),f'<ContentDirectory kind="{kind}" />',line+f'\n\n<ContentDirectory kind="{kind}" />').encode())
p=ROOT/'README.md';p.write_bytes(once(p.read_bytes().decode(),'260 篇内容页','262 篇内容页').encode())
for name in ['README.md','CPU-README-v1.md']:
    p=LAB/name;new(OUT/(name+'.before-formal'),p.read_bytes())
p=LAB/'README.md';text=p.read_bytes().decode()
text=once(text,'完整1708候选正文另存于research，仍待互动、读者包与正式网站验收。','1708正文、两处保存证据互动及读者包已接入网站，实际构建与浏览器验收范围另见research制作记录。')
text=once(text,'报告和八节候选正文已完成本批检查，后续接互动、读者包和正式站验收；','完整报告、正文与读者入口已经连通；')
text+='\n## 检查解压包的有限入口\n\n从解压根目录运行 `python -X utf8 labs/122-capability-project/reader_check_v1.py --output labs/122-capability-project/results/my-reader-check`，在已有兼容Torch环境加载base与lora-17081，各对前8条旧训练题推理，核原ID、字节、停止与概率；16次实际推理、0次优化。它只核解压后的有限连接，不重跑整套1120生成，也不作新能力结论。包内保留labs/121-small-lm-project/model_v1.py作为固定原创依赖。完整来源身份在MANIFEST.json，ZIP外部SHA另附。\n'
p.write_bytes(text.encode())
p=LAB/'CPU-README-v1.md';text=p.read_bytes().decode()
text=once(text,'参考包将来还要按最终章节组织，不能把本阶段文件当作独立读者包已验收。','读者包保留本Lab和固定原创decoder的目录结构；解压后的有限连接检查使用reader_check_v1.py，实际检查范围另见正式接入记录。')
p.write_bytes(text.encode())
members=['LICENSE.md','THIRD_PARTY_NOTICES.md','labs/121-small-lm-project/model_v1.py']
members += [p.relative_to(ROOT).as_posix() for p in sorted(LAB.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.pyc','.pyo']]
members += ['research/reading/'+n for n in ['capability-project-design-v1.md','capability-project-primary-v1.md',
    'capability-project-public-primary-v1.md','capability-project-public-pipeline-intake-v1.md',
    'capability-project-report-intake-v1.md']]
assert len(members)==len(set(members)) and all(not n.startswith(('.references/','node_modules/','.venv')) for n in members)
payload={n:(ROOT/n).read_bytes() for n in members}
extra={
 'START.txt':'从解压根目录运行，保留labs与research结构。先读labs/122-capability-project/README.md和PROJECT-REPORT-v1.md。\n数据准备/独立重建只需标准库；CPU需要已有兼容Torch。公开入口另需固定Transformers/tokenizers和用户自行准备的固定tokenizer/预训练权重。没有依赖、虚拟环境或上游模型文件随包分发。\n可只读已保存结果；reader_check_v1.py只复核两CPU模型各前8条旧训练题，16次推理、0次优化。新输出目录必须不存在。原历史日志可能带制作端绝对路径，保留原身份，不自动迁移所有历史引用；新的研究在新目录建立自己的记录。\nMANIFEST.json核包内字节，ZIP的SHA256SUMS在包外；清单不是数字签名。\n',
 'SOURCES.txt':'原创记录数据、参考答案、实现和小模型结果来自本项目，含固定复用的Lab121原创decoder。小型随机Qwen权重仅用于机制检查，不是发布者预训练权重。\n固定Qwen来源：https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca\nLoRA：https://arxiv.org/abs/2106.09685v2\nLoRA学习/保持研究：https://arxiv.org/html/2405.09673v2 （本项目仅采用指定章节）\nTransformers：https://github.com/huggingface/transformers/tree/v4.57.3\nPyTorch：https://github.com/pytorch/pytorch/tree/v2.9.1\n采用范围见research/reading；原文、上游tokenizer和预训练权重未随包再分发。根目录LICENSE.md和THIRD_PARTY_NOTICES.md原样附入，打包不改变原许可。\n'}
payload.update({n:s.encode() for n,s in extra.items()})
manifest={'schema':'lab122-reader-package-v1','scope':'current original lab, reference results and selected source reading records; no dependencies or upstream assets',
          'files':[{'path':n,'bytes':len(b),'sha256':sha(b),'source':n if n in members else None} for n,b in sorted(payload.items())]}
payload['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
archive=PUBLIC/'capability-project-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,b in sorted(payload.items()):z.writestr(name,b)
assets=[{'site':'/labs/122-capability-project/'+archive.name,'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes())}]
for source,name in [('contract-v1.json','contract-v1.json'),('public-pipeline-contract-v1.json','public-pipeline-contract-v1.json'),
                    ('PROJECT-REPORT-v1.md','project-report-v1.txt'),('PUBLIC-RESEARCH-v1.md','public-research-v1.txt')]:
    b=(LAB/source).read_bytes();new(PUBLIC/name,b)
    assets.append({'site':'/labs/122-capability-project/'+name,'source':'labs/122-capability-project/'+source,'bytes':len(b),'sha256':sha(b)})
checksum=''.join(a['sha256']+'  '+a['site'].split('/')[-1]+'\n' for a in assets)
new(PUBLIC/'SHA256SUMS.txt',checksum)
assets.append({'site':'/labs/122-capability-project/SHA256SUMS.txt','bytes':len(checksum.encode()),'sha256':sha(checksum.encode())})
new(OUT/'downloads.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
new(OUT/'package-manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
new(OUT/'formal-edits.json',json.dumps({'candidate_unchanged':candidate.read_bytes()==raw,'candidate_sha256':sha(raw),
    'backlinks':backlinks,'formal_content':262,'navigation':7,'reader_members':len(payload),'lazy_component':True},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'reader_members':len(payload),'zip_bytes':archive.stat().st_size,'downloads':len(assets),'formal_content':262}))
