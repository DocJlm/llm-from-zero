from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/research-records-package-v1';OUT.mkdir(exist_ok=False)
archive=ROOT/'docs/public/labs/120-research-records/research-records-v1.zip'
manifest=json.loads((ROOT/'research/research-records-formal-v1/downloads.json').read_bytes())[0]
assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['sha256']
workspace=Path(tempfile.mkdtemp(prefix='lab120-reader-')).resolve()
with zipfile.ZipFile(archive) as z:
    assert len(z.namelist())==len(set(z.namelist()))==len(manifest['members'])
    assert set(z.namelist())==set(manifest['members'])
    for name in z.namelist():
        assert (workspace/name).resolve().is_relative_to(workspace)
        assert not name.startswith(('.references/','.venv','node_modules/'))
        if name not in ['START.txt','SOURCES.txt']:assert z.read(name)==(ROOT/name).read_bytes()
    z.extractall(workspace)
lab='labs/120-research-records';packet=workspace/lab/'results/my-reader-packet'
reference=ROOT/lab/'results/reference-v2/packet'
original={p.relative_to(reference).as_posix():p.read_bytes() for p in reference.rglob('*') if p.is_file()}
anchor=hashlib.sha256(original['manifest.json']).hexdigest()
commands=[
    ('build',[sys.executable,'-I','-X','utf8',lab+'/record_packet_v1.py','build','--spec',lab+'/record-spec-v1.json','--resources',lab+'/author-resources-v1.json','--output',lab+'/results/my-reader-packet']),
    ('verify',[sys.executable,'-I','-X','utf8',lab+'/record_packet_v1.py','verify','--packet',lab+'/results/my-reader-packet','--expected-manifest-sha256',anchor])]
records=[]
for name,argv in commands:
    start=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as stdout,(OUT/(name+'.stderr')).open('xb') as stderr:
        result=subprocess.run(argv,cwd=workspace,stdout=stdout,stderr=stderr,timeout=60)
    records.append({'name':name,'argv':argv,'exit_code':result.returncode,'seconds_not_benchmark':time.perf_counter()-start})
    assert result.returncode==0
    parsed=json.loads((OUT/(name+'.stdout')).read_bytes())
    assert parsed['integrity_matches_manifest'] and parsed['files_checked']==8
    assert parsed['external_anchor_supplied']==(name=='verify')
actual={p.relative_to(packet).as_posix():p.read_bytes() for p in packet.rglob('*') if p.is_file()}
assert actual==original
assert original=={p.relative_to(reference).as_posix():p.read_bytes() for p in reference.rglob('*') if p.is_file()}
record={'passed':True,'scope':'26 ZIP member bytes and two isolated reader CLIs outside checkout; identical finite packet in this environment, not model reproducibility',
        'archive_sha256':manifest['sha256'],'members':len(manifest['members']),'workspace':str(workspace),'commands':records,
        'packet_files':len(actual),'manifest_sha256':anchor,'packet_bytes_match_reference':True,'old_result_unchanged':True,
        'dependency_install':False,'model_execution':False,'real_recovery':False,'gpu_used':False,'retained':True}
(OUT/'validation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':True,'members':record['members'],'reader_clis':2,'packet_bytes_equal':True,'old_results_unchanged':True}))
