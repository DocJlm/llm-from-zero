"""Publish documentation corrections while retaining all scientific artifacts."""
from pathlib import Path
import hashlib, json, zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/part17-crosslinks-resources-v1/packages-v1'
OUT.mkdir(exist_ok=False)
(OUT/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
plans=[
 ('121-small-lm-project','small-lm-project',2,3,
  ['labs/121-small-lm-project/DISTRIBUTED-README-v1.md'],
  'v3补明四卡NCCL需要支持该后端的Linux/CUDA环境，并分别给出PowerShell单卡与Bash四卡命令。程序、数据和原始运行结果不变。'),
 ('122-capability-project','capability-project',1,2,
  ['labs/122-capability-project/PUBLIC-RESEARCH-v1.md','docs/zh-cn/course/17-independent-research/capability-improvement-project.md','docs/zh-cn/labs/capability-project.md'],
  'v2在资源表单列适配器权重4A；LoRA常驻数组为4P+16A，检查点数组12A不含梯度。当前运行说明已补齐，原程序/权重/题目/实测结果不变。'),
 ('124-research-reporting','research-reporting',1,2,
  ['labs/124-research-reporting/README.md','docs/zh-cn/labs/research-reporting.md'],
  'v2增加冻结伴随文档的更正提示：Lab122旧资源表漏单列适配器权重4A，完整常驻数组为4P+16A。九份计算证据和七份历史伴随文件保持原字节；更正不改变13句机械检查或模型结果。')
]
reports=[]
for folder,stem,old_v,new_v,updates,note in plans:
    public=ROOT/'docs/public/labs'/folder
    old=public/f'{stem}-v{old_v}.zip';new=public/f'{stem}-v{new_v}.zip'
    original=old.read_bytes()
    with zipfile.ZipFile(old) as z: old_payload={n:z.read(n) for n in z.namelist()}
    payload=old_payload.copy();manifest=json.loads(payload['MANIFEST.json'])
    assert set(payload)=={r['path'] for r in manifest['files']}|{'MANIFEST.json'}
    for row in manifest['files']:
        b=payload[row['path']];assert len(b)==row['bytes'] and sha(b)==row['sha256']
    for name in updates:
        if name in payload:payload[name]=(ROOT/name).read_bytes()
    payload['START.txt']=note.encode()+b'\n\n'+payload['START.txt']
    manifest['documentation_revision']=new_v
    manifest['previous_archive']=dict(name=old.name,bytes=len(original),sha256=sha(original))
    manifest['change_scope']=note
    for row in manifest['files']:
        b=payload[row['path']];row['bytes']=len(b);row['sha256']=sha(b)
    payload['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
    changed=[n for n in payload if payload[n]!=old_payload[n]]
    assert set(changed)<=set(updates)|{'START.txt','MANIFEST.json'}
    assert all(n not in changed for n in payload if n.endswith(('.py','.pt','.bin','.u16','.npz','.jsonl')))
    if folder=='124-research-reporting':
        assert all(payload[n]==old_payload[n] for n in payload if n.startswith('labs/124-research-reporting/evidence-v1/'))
        for name in ['source-lock-v1.json','companion-lock-v1.json']:
            n='labs/124-research-reporting/'+name;assert payload[n]==old_payload[n]
    with zipfile.ZipFile(new,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,b in sorted(payload.items()):z.writestr(name,b)
    with zipfile.ZipFile(new) as z:
        assert len(z.namelist())==len(set(z.namelist()))==len(payload)
        assert all(z.read(n)==b for n,b in payload.items())
    assert old.read_bytes()==original
    check=public/'SHA256SUMS.txt';previous=check.read_bytes();assert new.name.encode() not in previous
    check.write_bytes(previous+(sha(new.read_bytes())+'  '+new.name+'\n').encode())
    reports.append(dict(archive=new.relative_to(ROOT).as_posix(),members=len(payload),bytes=new.stat().st_size,
        sha256=sha(new.read_bytes()),previous_archive=old.relative_to(ROOT).as_posix(),previous_sha256=sha(original),
        changed_members=changed,unchanged_members=len(payload)-len(changed),original_science_and_program_files_unchanged=True,
        validation='read-back of every ZIP member and manifest; no new CLI, model, GPU or browser execution'))
public=ROOT/'docs/public/labs/122-capability-project'
asset=public/'public-research-v2.txt';assert not asset.exists()
asset.write_bytes((ROOT/'labs/122-capability-project/PUBLIC-RESEARCH-v1.md').read_bytes())
check=public/'SHA256SUMS.txt';check.write_bytes(check.read_bytes()+(sha(asset.read_bytes())+'  '+asset.name+'\n').encode())
result=dict(passed=True,packages=reports,standalone_updated_guide=dict(path=asset.relative_to(ROOT).as_posix(),bytes=asset.stat().st_size,sha256=sha(asset.read_bytes())),
    original_archives_preserved=True,model_calls=0,new_training_updates=0,new_data_or_scoring=False)
(OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps([dict(archive=r['archive'],members=r['members'],changed=len(r['changed_members']),bytes=r['bytes']) for r in reports]))
