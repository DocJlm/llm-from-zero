from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/137-cispo-weights'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for name in ['README.md','MANIFEST.json']:
 p=D/'before-readme-count-fix'/name;p.parent.mkdir(exist_ok=True);p.write_bytes((L/name).read_bytes())
old=(L/'README.md').read_text(encoding='utf8');new=old.replace('## 2. 从三个不需要模型的命令开始','## 2. 从四个不需要模型的命令开始');assert old!=new
(L/'README.md').write_text(new,encoding='utf8');manifest=read(L/'MANIFEST.json')
for row in manifest['files']:
 if row['path']=='README.md':row.update(bytes=(L/'README.md').stat().st_size,sha256=sha(L/'README.md'))
write(L/'MANIFEST.json',manifest);oldpkg=read(D/'package-check.json');target=D/'lab137-cispo-weights-v2.zip';assert not target.exists()
names=[x['path'] for x in manifest['files']]+['MANIFEST.json']
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for n in names:z.write(L/n,'lab137/'+n)
with zipfile.ZipFile(R/oldpkg['zip_path']) as a,zipfile.ZipFile(target) as b:
 assert a.namelist()==b.namelist() and b.testzip() is None
 changed=[n for n in a.namelist() if a.read(n)!=b.read(n)];assert set(changed)=={'lab137/README.md','lab137/MANIFEST.json'}
 for n in b.namelist():assert b.read(n)==(L/n.removeprefix('lab137/')).read_bytes()
 before=[x for x in a.read('lab137/README.md').decode().splitlines() if x.startswith('python ')]
 after=[x for x in new.splitlines() if x.startswith('python ')];assert before==after
final={**oldpkg,'zip_path':target.relative_to(R).as_posix(),'zip_bytes':target.stat().st_size,'zip_sha256':sha(target),'final_v2_separately_executed':False,'execution_evidence_inherited_from':oldpkg['zip_path'],'changed_members':changed,'change':'README heading says four standard-library commands; command strings, all code/data/results unchanged','all_reader_commands_and_code_identical_to_executed_v1':True}
write(D/'package-v2-check.json',final)
# Update only this uncommitted batch's artifact identity; preserve historical execution record.
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/reading/cispo-lab-v1.md']:
 p=R/name;b=p.read_bytes();assert b.count(oldpkg['zip_sha256'].encode())==1
 b=b.replace(oldpkg['zip_sha256'].encode(),final['zip_sha256'].encode()).replace(str(oldpkg['zip_bytes']).encode(),str(final['zip_bytes']).encode())
 b=b.replace(b'research/cispo-lab-v1/lab137-cispo-weights.zip',b'research/cispo-lab-v1/lab137-cispo-weights-v2.zip')
 if name=='research/reading/cispo-lab-v1.md':
  b=b.replace(b'../cispo-lab-v1/lab137-cispo-weights.zip',b'../cispo-lab-v1/lab137-cispo-weights-v2.zip')
  b+='\n最终v2只将README的“三个命令”更正为“四个命令”，另更新MANIFEST；全部读者命令、程序、数据和结果与已经执行的v1逐字节相同。v2没有另跑完整命令，继承v1执行证据并逐成员核最终包；原v1包和原package-check保留。\n'.encode()
 p.write_bytes(b)
for name in ['HANDOFF.md','research/implementation-log.md']:
 p=R/name;b=p.read_bytes();sentence='v2仅修README命令数标题与manifest，代码/命令/数据同已执行v1，继承范围明确。'
 marker='**最终包与边界**：' if name=='HANDOFF.md' else '最终ZIP'
 idx=b.index(marker.encode()) if name=='HANDOFF.md' else b.rindex(marker.encode());end=b.index(b'\n',idx);end=end-1 if b[end-1:end]==b'\r' else end;b=b[:end]+sentence.encode()+b[end:];p.write_bytes(b)
accept=read(R/'research/cispo-lab-acceptance-v1.json');accept['package']=final;accept['initial_package_execution']=oldpkg;write(R/'research/cispo-lab-acceptance-v1.json',accept)
lock=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(L.rglob('*')) if p.is_file()];write(D/'lab-file-lock.json',lock)
mf=read(R/'research/manifests/cispo-lab-v1.json');mf['lab_file_lock']=lock;mf['package']={'path':final['zip_path'],'sha256':final['zip_sha256'],'members':25,'execution_inherited_from_unchanged_v1_code':True};write(R/'research/manifests/cispo-lab-v1.json',mf)
with (D/'verification-history.md').open('a',encoding='utf8') as f:f.write('\n- 收尾修README标题：实际有四条标准库命令，原标题误写三个。最终v2只改README/MANIFEST；命令和程序逐字节同真实执行v1，不重复计算。最终逐成员与CRC核对，保留两个包与继承范围。\n- 数据检查增加完整排序位置/模板身份与长模板结构，v1原源码保留；v2及解包通过，三个更新自报SHA的损坏包仍被拒绝。\n')
print(json.dumps({'final_bytes':final['zip_bytes'],'final_sha256':final['zip_sha256'],'changed_members':changed,'commands_unchanged':True}))
