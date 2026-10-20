from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/small-lm-project-formal-v1'
LAB=ROOT/'labs/121-small-lm-project'
PUBLIC=ROOT/'docs/public/labs/121-small-lm-project'
PUBLIC.mkdir(parents=True,exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def new(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(value.encode() if isinstance(value,str) else value)
def once(text,a,b):
    assert text.count(a)==1,a
    return text.replace(a,b)
candidate=ROOT/'research/reading/small-lm-project-course-candidate.md'
before=candidate.read_bytes()
assert sha(before)=='041d607e8598987d684b75bd9700e2584c78dada4f09630c2f90beab2f6bfbe8'
new(OUT/'candidate-before.md',before)
text=before.decode()
text=once(text,'related:\n','related:\n  - lab-small-language-model-project\n  - model-pythia\n  - paper-pythia\n')
text=once(text,'## 3 让输入、标签和评价分母使用同一套约定','<SmallLmProjectLab mode="materials" />\n\n## 3 让输入、标签和评价分母使用同一套约定')
text=once(text,'## 6 把基线、两种失败和允许结论放在一起','<SmallLmProjectLab mode="generation" />\n\n## 6 把基线、两种失败和允许结论放在一起')
text,n=re.subn(r'^> 制作状态：[^\r\n]*(?:\r?\n)?','',text,flags=re.M);assert n==1
new(ROOT/'docs/zh-cn/course/17-independent-research/small-language-model-project.md',text)
p=ROOT/'docs/.vitepress/theme/index.js';text=p.read_bytes().decode()
for pattern,line in [
    (r"import ResearchRecordsLab from './components/ResearchRecordsLab.vue'(\r?\n)","import SmallLmProjectLab from './components/SmallLmProjectLab.vue'"),
    (r"    app.component\('ResearchRecordsLab', ResearchRecordsLab\)(\r?\n)","    app.component('SmallLmProjectLab', SmallLmProjectLab)")]:
    m=re.search(pattern,text);assert m
    text=text[:m.end()]+line+m.group(1)+text[m.end():]
p.write_bytes(text.encode())
backlinks=['docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md',
           'docs/zh-cn/course/05-text-language/perplexity.md',
           'docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md',
           'docs/zh-cn/models/pythia.md','docs/zh-cn/papers/pythia.md']
for rel in backlinks:
    p=ROOT/rel;text=p.read_bytes().decode();assert '  - course-small-language-model-project' not in text
    m=re.search(r'^related:(\r?\n)',text,re.M);assert m
    p.write_bytes((text[:m.end()]+'  - course-small-language-model-project'+m.group(1)+text[m.end():]).encode())
for rel,kind,line in [
    ('docs/zh-cn/course/index.md','course','把这些约定接到[从原始语料训练一个可复查的小语言模型](./17-independent-research/small-language-model-project)，沿数据、更新、恢复和生成检查完整证据。'),
    ('docs/zh-cn/labs/index.md','lab','用[小语言模型综合项目](./small-lm-project)，完成原创材料的准备、CPU训练与恢复，并保留全部生成和公开材料的停止决定。')]:
    p=ROOT/rel;p.write_bytes(once(p.read_bytes().decode(),f'<ContentDirectory kind="{kind}" />',line+f'\n\n<ContentDirectory kind="{kind}" />').encode())
p=ROOT/'README.md';p.write_bytes(once(p.read_bytes().decode(),'258 篇内容页','260 篇内容页').encode())
members=['LICENSE.md','THIRD_PARTY_NOTICES.md']
members += [p.relative_to(ROOT).as_posix() for p in sorted(LAB.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.pyc','.pyo']]
members += [
    'research/reading/small-lm-project-design-v1.md',
    'research/small-lm-project-public-intake-v1/study-material.json',
    'research/small-lm-project-public-intake-v1/independent-public.json',
    'research/small-lm-project-public-intake-v1/acquisition-receipt.json',
    'research/small-lm-project-public-intake-v1/research-stop-check.json',
    'research/small-lm-project-public-intake-v1/prepared-manifest-original.json',
    'research/small-lm-project-public-intake-v1/gloo-device-probes.json',
    'research/small-lm-project-data-intake-v1/before-json-fix-prepare_v1.py',
    'research/small-lm-project-data-intake-v1/before-json-fix-test_prepare_v1.py',
    'research/small-lm-project-data-intake-v1/json-before.json',
    'research/small-lm-project-data-intake-v1/json-after.json',
]
for directory in ['distributed-before-engineering-mode','distributed-before-live-arm-check']:
    members += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'research/small-lm-project-public-intake-v1'/directory).iterdir()) if p.is_file()]
assert len(members)==len(set(members))
assert all(not x.startswith(('.references/','node_modules/','.venv')) for x in members)
extra={
    'START.txt':'先读labs/121-small-lm-project/README.md，从解压根目录运行，保留labs和research结构。数据准备只需标准库，CPU训练/生成需已有PyTorch环境；参考检查点使用Python3.13.7和Torch2.9.1+cpu，完整状态身份会检查版本。可先阅读全部已有结果，不必重复训练。所有新输出目录必须不存在。\n\n本包含当前原创源码与原件、Lab121实际参考结果和小型原创CPU检查点、八份完整生成、Gloo失败原件、公开来源锁和选定回执。上游全文/派生公开文本与流、依赖/虚拟环境不包含。22k选择身份与完整制作台账在完整仓库。MANIFEST.json逐项记录包内文件，外部SHA256SUMS核ZIP字节；清单不是作者签名。\n',
    'SOURCES.txt':'来源与采用范围：\nTinyStories https://huggingface.co/datasets/roneneldan/TinyStories/tree/f54c09fd23315a6f9c86f9dc80f725de7d8f9c64 ：卡与文件身份；上游文本未随包再分发。\nnanoGPT https://github.com/karpathy/nanoGPT/tree/3adf61e154c3fe3fca428ad6bc3818b27a3b8291 ：字符准备、LICENSE、train指定选段作参照，本Lab模型/训练代码原创。\nPyTorch https://github.com/pytorch/pytorch/tree/v2.9.1 ：randomness/random/serialization/DDP/run/multinomial指定段，范围见完整仓库research/reading记录。\nUTF-8 https://www.rfc-editor.org/rfc/rfc3629 ：第3、4节。\n项目许可与第三方说明原样附在根目录。数据、代码与引用不因打包而改变原许可。\n'
}
payload={name:(ROOT/name).read_bytes() for name in members}
payload.update({name:value.encode() for name,value in extra.items()})
manifest={'schema':'lab121-reader-package-v1','scope':'current lab and selected evidence, not all production research logs or upstream corpus',
          'files':[{'path':name,'bytes':len(b),'sha256':sha(b),'source':name if name in members else None} for name,b in sorted(payload.items())]}
payload['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
archive=PUBLIC/'small-lm-project-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,b in sorted(payload.items()):z.writestr(name,b)
assets=[{'site':'/labs/121-small-lm-project/small-lm-project-v1.zip','bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'members':list(sorted(payload))}]
for source,destination in [
    ('labs/121-small-lm-project/profiles-v1.json','profiles-v1.json'),
    ('labs/121-small-lm-project/generation-plan-v1.json','generation-plan-v1.json'),
    ('research/small-lm-project-public-intake-v1/study-material.json','study-material.json'),
    ('labs/121-small-lm-project/PROJECT-REPORT-v1.md','project-report-v1.txt')]:
    b=(ROOT/source).read_bytes();new(PUBLIC/destination,b)
    assets.append({'site':'/labs/121-small-lm-project/'+destination,'source':source,'bytes':len(b),'sha256':sha(b)})
checksum=''.join(a['sha256']+'  '+a['site'].split('/')[-1]+'\n' for a in assets)
new(PUBLIC/'SHA256SUMS.txt',checksum)
assets.append({'site':'/labs/121-small-lm-project/SHA256SUMS.txt','bytes':len(checksum.encode()),'sha256':sha(checksum.encode())})
new(OUT/'downloads.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
new(OUT/'package-manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
new(OUT/'formal-edits.json',json.dumps({'candidate_sha256':sha(before),'candidate_unchanged':candidate.read_bytes()==before,
                                      'backlinks':backlinks,'formal_content':260,'navigation':7,'reader_members':len(payload)},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'formal_content':260,'reader_members':len(payload),'zip_bytes':archive.stat().st_size,'downloads':len(assets),'upstream_text_included':False}))
