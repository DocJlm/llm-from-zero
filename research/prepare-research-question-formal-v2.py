from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def new(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b.encode('utf-8') if isinstance(b,str) else b)
def replace_once(text,a,b):assert text.count(a)==1,a;return text.replace(a,b)
out=ROOT/'research/research-question-formal-v1'
assert (out/'candidate-before.md').exists()
p=ROOT/'docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md';text=p.read_bytes().decode('utf-8');assert '  - course-formulating-research-questions' not in text;match=re.search(r'^related:(\r?\n)',text,re.M);assert match;text=text[:match.end()]+'  - course-formulating-research-questions'+match.group(1)+text[match.end():];p.write_bytes(text.encode('utf-8'))
p=ROOT/'docs/zh-cn/labs/index.md';text=p.read_bytes().decode('utf-8');text=replace_once(text,'<ContentDirectory kind="lab" />','准备独立研究时，先用[同一份题表核对平均对象和未决结果](./research-question)，再决定实际模型比较的条件。\n\n<ContentDirectory kind="lab" />');p.write_bytes(text.encode('utf-8'))
p=ROOT/'docs/zh-cn/course/index.md';text=p.read_bytes().decode('utf-8');text=replace_once(text,'<ContentDirectory kind="course" />','已有一个可运行的学习助手以后，从[写清这次研究要回答什么](./17-independent-research/formulating-research-questions)开始，把问题、比较条件和允许的结论连起来。\n\n<ContentDirectory kind="course" />');p.write_bytes(text.encode('utf-8'))
public=ROOT/'docs/public/labs/115-research-question';public.mkdir(parents=True,exist_ok=False)
members=['LICENSE.md','THIRD_PARTY_NOTICES.md']+['labs/115-research-question/'+s for s in ['README.md','author-cases-v1.json','study-question-v1.json','summarize_v1.py','test_summary_v1.py','results/reference-v1/summary/report.json']]
package=public/'research-question-v1.zip'
with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name in members:z.writestr(name,(ROOT/name).read_bytes())
    z.writestr('START.txt','本包是原创作者题表计数练习，无模型或依赖下载。在解压根目录运行课程/实验页给出的labs/115-research-question命令。研究卡为design_only；模型实验条件仍待补齐。许可与第三方说明保留。\n')
with zipfile.ZipFile(package) as z:
    for name in members:assert z.read(name)==(ROOT/name).read_bytes()
assets=[{'site':'/labs/115-research-question/research-question-v1.zip','bytes':package.stat().st_size,'sha256':sha(package.read_bytes()),'members':members}]
for name in ['study-question-v1.json','author-cases-v1.json']:
    b=(ROOT/'labs/115-research-question'/name).read_bytes();new(public/name,b);assets.append({'site':'/labs/115-research-question/'+name,'source':'labs/115-research-question/'+name,'bytes':len(b),'sha256':sha(b)})
new(public/'SHA256SUMS.txt',''.join(a['sha256']+'  '+a['site'].split('/')[-1]+'\n' for a in assets))
new(out/'downloads.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'formal_bytes':(ROOT/'docs/zh-cn/course/17-independent-research/formulating-research-questions.md').stat().st_size,'download_files':len(assets),'zip_members':len(members)+1}))
