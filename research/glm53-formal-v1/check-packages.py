from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;rows=[]
for lab,stem in [('134-sao-credit','sao-credit'),('135-mhc-mixing','mhc-mixing')]:
 p=R/'docs/public/labs'/lab/(stem+'-v1.zip');tmp=Path(tempfile.mkdtemp(prefix='正式Lab'+lab[:3]+' 解包 '))
 with zipfile.ZipFile(p) as z:
  names=z.namelist()
  for name in names:assert (tmp/name).resolve().is_relative_to(tmp.resolve())
  z.extractall(tmp)
 base=tmp/('lab'+lab[:3]);m=json.loads((base/'MANIFEST.json').read_bytes())
 for entry in m['files']:assert hashlib.sha256((tmp/entry['member']).read_bytes()).hexdigest()==entry['member_sha256']
 cmd=[sys.executable,'-B','-X','utf8','run.py','--out','reader-check']
 proc=subprocess.run(cmd,cwd=base,capture_output=True)
 (D/(lab+'-stdout.bin')).write_bytes(proc.stdout);(D/(lab+'-stderr.bin')).write_bytes(proc.stderr);assert proc.returncode==0
 original=(R/'labs'/lab/'cpu-run-v1/results.json').read_bytes()
 assert (base/'reader-check/results.json').read_bytes()==original
 rows.append({'lab':lab,'package':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
   'members':len(names),'outside_chinese_space_path':str(base),'command':cmd,'exit_code':proc.returncode,'results_identical':True,'results_sha256':hashlib.sha256(original).hexdigest()})
p=R/'docs/public/labs/133-index-pool/indexpool-v1.zip'
assert p.read_bytes()==(R/'research/indexpool-lab-v1/lab133-indexpool-v1.zip').read_bytes()
report={'new_package_reader_runs':rows,'lab133_prior_verified_package_bytes_unchanged':True,'new_training_or_backward_calls':0,
 'new_standard_library_full_runs':2,'lab134_core_cases':972,'lab134_observation_comparisons':11664,
 'lab135_vector_checks':1134,'lab135_product_checks':196,'lab135_finite_cases':100}
(D/'package-checks.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(report,ensure_ascii=False))
