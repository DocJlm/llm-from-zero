from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication-target-formal-v1';OUT.mkdir(exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data.encode('utf-8') if isinstance(data,str) else data)
def once(text,old,new_text):
    assert text.count(old)==1,old
    return text.replace(old,new_text)
path=ROOT/'research/reading/replication-target-course-candidate.md'
before=path.read_bytes()
assert sha(before)=='c38b00a783b5044c015a06bdb3e609f20c3e5f23777390a607ecbb4e30e28222'
new(OUT/'candidate-before.md',before)
text=before.decode('utf-8')
text=once(text,'related:\n','related:\n  - lab-replication-target\n')
text=once(text,'### 5.3 存储方向不同，不代表数学矩阵不同','<ReplicationTargetLab mode="sensitivity" />\n\n### 5.3 存储方向不同，不代表数学矩阵不同')
text=once(text,'### 6.3 一个接口细节也要按实际版本处理','<ReplicationTargetLab mode="trace" />\n\n### 6.3 一个接口细节也要按实际版本处理')
text=re.sub(r'^> 制作状态：[^\r\n]*','> 制作状态：1703作者复读与Lab117首次有限检查完成；两项真实记录互动、正式页和读者下载在本批接入，生产站验收另存，不代表论文训练或整书验收。',text,flags=re.M)
path.write_bytes(text.encode('utf-8'))
new(ROOT/'docs/zh-cn/course/17-independent-research/reproducing-a-specific-claim.md',re.sub(r'^> 制作状态：[^\r\n]*\n\n','',text,flags=re.M))
path=ROOT/'docs/.vitepress/theme/index.js';text=path.read_bytes().decode('utf-8')
match=re.search(r"import ResearchEvidenceLab from './components/ResearchEvidenceLab.vue'(\r?\n)",text);assert match
text=text[:match.end()]+"import ReplicationTargetLab from './components/ReplicationTargetLab.vue'"+match.group(1)+text[match.end():]
match=re.search(r"    app.component\('ResearchEvidenceLab', ResearchEvidenceLab\)(\r?\n)",text);assert match
text=text[:match.end()]+"    app.component('ReplicationTargetLab', ReplicationTargetLab)"+match.group(1)+text[match.end():]
path.write_bytes(text.encode('utf-8'))
for rel in ['docs/zh-cn/course/17-independent-research/reading-research-evidence.md','docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md']:
    path=ROOT/rel;text=path.read_bytes().decode('utf-8')
    assert '  - course-reproducing-a-specific-claim' not in text
    match=re.search(r'^related:(\r?\n)',text,re.M);assert match
    text=text[:match.end()]+'  - course-reproducing-a-specific-claim'+match.group(1)+text[match.end():]
    path.write_bytes(text.encode('utf-8'))
for rel,snippet in [
    ('docs/zh-cn/course/index.md','找到依据后，先[固定要检查的复现结论](./17-independent-research/reproducing-a-specific-claim)，再决定需要怎样运行与比较。'),
    ('docs/zh-cn/labs/index.md','沿[固定实现的小层检查](./replication-target)，把协议、实际运行和允许结论对应起来。')
]:
    path=ROOT/rel;text=path.read_bytes().decode('utf-8')
    target='<ContentDirectory kind="course" />' if '/course/' in rel else '<ContentDirectory kind="lab" />'
    path.write_bytes(once(text,target,snippet+'\n\n'+target).encode('utf-8'))
path=ROOT/'README.md';path.write_bytes(once(path.read_bytes().decode('utf-8'),'250 篇内容页','252 篇内容页').encode('utf-8'))
public=ROOT/'docs/public/labs/117-replication-target';public.mkdir(exist_ok=False)
members=['LICENSE.md','THIRD_PARTY_NOTICES.md']+['labs/117-replication-target/'+name for name in [
    'README.md','difference-record-template.md','fetch_source_v1.py','fixture-v1.json','oracle_v1.py',
    'protocol-v1.json','replicate_v1.py','test_contract_v1.py','results/reference-v1/execution/report.json']]
archive=public/'replication-target-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name in members:z.writestr(name,(ROOT/name).read_bytes())
    z.writestr('START.txt','本包为原创复现目标练习：先读labs/117-replication-target/README.md。保留labs目录结构，准备明确的CPU torch环境，另取固定上游源码及许可，再从解压根目录运行。上游源码/依赖/权重未打包；参考报告不是新运行或论文训练成绩。完整制作日志在仓库研究目录。\n')
assets=[{'site':'/labs/117-replication-target/replication-target-v1.zip','bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'members':members}]
for source_name,download_name in [('protocol-v1.json','protocol-v1.json'),('difference-record-template.md','difference-record-template.txt')]:
    source='labs/117-replication-target/'+source_name;raw=(ROOT/source).read_bytes();new(public/download_name,raw)
    assets.append({'site':'/labs/117-replication-target/'+download_name,'source':source,'bytes':len(raw),'sha256':sha(raw)})
new(public/'SHA256SUMS.txt',''.join(row['sha256']+'  '+row['site'].split('/')[-1]+'\n' for row in assets))
new(OUT/'downloads.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'zip_members':len(members)+1,'download_files':len(assets),'formal_content':252,'upstream_included':False}))
