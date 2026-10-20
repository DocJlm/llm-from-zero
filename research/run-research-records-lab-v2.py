from pathlib import Path
import hashlib,json,platform,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/120-research-records'
OUT=LAB/'results/reference-v2';OUT.mkdir(parents=True,exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
paths=sorted([p for p in LAB.rglob('*') if p.is_file() and 'results' not in p.relative_to(LAB).parts and '__pycache__' not in p.parts])
sources=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in paths]
(OUT/'before-execution-sources.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf-8')
records=[]
def run(name,argv,expected,cwd=ROOT):
    start=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as stdout,(OUT/(name+'.stderr')).open('xb') as stderr:
        p=subprocess.run(argv,cwd=cwd,stdout=stdout,stderr=stderr,timeout=60)
    item={'name':name,'argv':argv,'cwd':str(cwd),'exit_code':p.returncode,'expected_exit_code':expected,'seconds_not_model_performance':time.perf_counter()-start}
    records.append(item);(OUT/'commands.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert p.returncode==expected,item
    print(json.dumps({'phase':name,'exit_code':p.returncode,'expected':expected}),flush=True)
run('tests',[sys.executable,'-X','utf8','-m','unittest','test_record_packet_v1.py'],0,LAB)
script='labs/120-research-records/record_packet_v1.py';packet=OUT/'packet'
argv=[sys.executable,'-X','utf8',script,'build','--spec','labs/120-research-records/record-spec-v1.json','--resources','labs/120-research-records/author-resources-v1.json','--output',str(packet)]
run('build',argv,0)
anchor=sha((packet/'manifest.json').read_bytes())
original={p.relative_to(packet).as_posix():sha(p.read_bytes()) for p in packet.rglob('*') if p.is_file()}
reader=OUT/'reader-copy';shutil.copytree(packet,reader)
run('independent-reader',[sys.executable,'-I','-X','utf8','record_packet_v1.py','verify','--packet','.','--expected-manifest-sha256',anchor],0,reader)
run('existing-refusal',argv,1)
tamper=OUT/'tampered-copy';shutil.copytree(packet,tamper);(tamper/'inspection.json').write_bytes(b'{"intentional_test_corruption":true}\n')
run('tamper-refusal',[sys.executable,'-X','utf8',script,'verify','--packet',str(tamper),'--expected-manifest-sha256',anchor],1)
assert original=={p.relative_to(packet).as_posix():sha(p.read_bytes()) for p in packet.rglob('*') if p.is_file()}
assert all(sha((ROOT/r['path']).read_bytes())==r['sha256'] for r in sources)
report={'passed':True,'scope':'ten tests, one packet build, one isolated reader verification, existing-output and intentional-tamper refusals',
        'python':platform.python_version(),'tests':10,'manifest_sha256_retained_before_tamper':anchor,'packet_files':len(original),
        'source_files_unchanged':True,'original_packet_unchanged':True,'old_program_rerun':False,'model_executed':False,
        'resource_numbers':'author assumptions, not actual hardware timing','commands':records}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':True,'tests':10,'packet_files':len(original),'commands':len(records),'model_executed':False}))
