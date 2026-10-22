from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/133-index-pool'
def sha(b):return hashlib.sha256(b).hexdigest()
entries=[]
out=D/'lab133-indexpool-v1.zip';assert not out.exists()
with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(L.rglob('*')):
  if not p.is_file():continue
  assert '__pycache__' not in p.parts and p.suffix not in ['.pyc','.pyo']
  raw=p.read_bytes();b=raw;name=p.relative_to(L).as_posix()
  if name=='README.md':
   s=raw.decode()
   a='本实验把“书”换成小向量，分别检查分组、可见位置、缓存续写和学习池化门。配套[GLM候选讲解](../../research/glm53-primary-v1/model-candidate.md)、[配置与缓存伴读](../../research/glm53-pipeline-v1/pipeline-study.md)。这里的卡片、数据与训练器是原创教学实现，没有加载GLM权重。'
   btext='本实验把“书”换成小向量，分别检查分组、可见位置、缓存续写和学习池化门。方法背景见[GLM Flash官方介绍](https://z.ai/blog/glm-5.3-flash)。这里的卡片、数据与训练器是原创教学实现，没有加载GLM权重。'
   assert s.count(a)==1;b=s.replace(a,btext).encode()
  info=zipfile.ZipInfo('lab133/'+name,date_time=(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
  z.writestr(info,b)
  entries.append({'member':'lab133/'+name,'source_path':p.relative_to(R).as_posix(),'source_sha256':sha(raw),
                  'member_sha256':sha(b),'bytes':len(b),'modified_for_standalone_links':b!=raw})
 manifest={'files':entries,'manifest_excludes_itself':True,'contains_original_synthetic_data_and_weights':True,'contains_upstream_snapshots':False}
 info=zipfile.ZipInfo('lab133/MANIFEST.json',date_time=(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
 z.writestr(info,(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
tmp=Path(tempfile.mkdtemp(prefix='IndexPool133 解包检查 '))
with zipfile.ZipFile(out) as z:
 for name in z.namelist():
  dest=(tmp/name).resolve();assert dest.is_relative_to(tmp.resolve())
 z.extractall(tmp)
for row in entries:assert sha((tmp/row['member']).read_bytes())==row['member_sha256']
cmd=[sys.executable,'-B','-X','utf8','run.py','--out','reader-run']
p=subprocess.run(cmd,cwd=tmp/'lab133',capture_output=True)
(D/'package-run.stdout.bin').write_bytes(p.stdout);(D/'package-run.stderr.bin').write_bytes(p.stderr);assert p.returncode==0
assert (tmp/'lab133/reader-run/results.json').read_bytes()==(L/'cpu-run-v1/results.json').read_bytes()
checks=[]
for label,cmd in [
 ('train-reject-existing',[sys.executable,'-B','-X','utf8','train.py','--out','training-run-v1']),
 ('train-reject-optimized',[sys.executable,'-B','-O','-X','utf8','train.py','--out','optimized-run'])]:
 p=subprocess.run(cmd,cwd=tmp/'lab133',capture_output=True)
 (D/(label+'.stdout.bin')).write_bytes(p.stdout);(D/(label+'.stderr.bin')).write_bytes(p.stderr)
 assert p.returncode==2;checks.append({'name':label,'command':cmd,'returncode':2})
assert not (tmp/'lab133/optimized-run').exists()
report={'package':out.relative_to(R).as_posix(),'bytes':out.stat().st_size,'sha256':sha(out.read_bytes()),
 'source_files':len(entries),'zip_members_including_manifest':len(entries)+1,'member_hashes_verified':True,
 'external_extraction_directory':str(tmp),'outside_chinese_space_path_run_passed':True,
 'selection_result_byte_identical':True,'selection_successful_runs_in_batch_now':3,'training_CLI_rejections':checks,
 'new_training_runs_from_package':0,'README_only_modified_to_use_official_background_link':True}
(D/'package-checks.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report,ensure_ascii=False))
