"""Exercise two reader commands at fresh roots, once intact and once without every matched member."""
from importlib.metadata import version
from io import BytesIO
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256
import json
import os
import platform
import subprocess
import sys
import relocation_inputs as src

SELF=Path(__file__).resolve()
NAMES={122:('122-capability-project','capability-project-v2.zip','labs/122-capability-project/results/my-reader-check'),
       123:('123-assistant-research','assistant-research-v1.zip','labs/runs/my-assistant-reader-check')}


def read(f):
    return json.loads(f.read_bytes())


def canonical(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def digest(v):
    return sha256(canonical(v)).hexdigest()


def different(left,right):
    assert left.keys()==right.keys()
    return sorted(k for k in left if canonical(left[k])!=canonical(right[k]))


def compare(dest,lab,output,result):
    assert result['passed']
    if lab==122:
        assert result['generated_attempts']==16 and not result['public_model_execution']
        assert result['optimizer_updates']==0 and result['source_sha256']==src.checksum(dest/'labs'/NAMES[lab][0]/'reader_check_v1.py')
        assert sorted(result['results'])==['base','lora-17081']
        for key,case in result['results'].items():
            assert case['rows']==len(read(output/(key+'.json')))==8 and case['max_logp_error']<=1e-6
            folder=dest/'labs'/NAMES[lab][0]/'results/cpu-stage-v1'/key
            entry=read(folder/'run.json')['checkpoints'][-1]
            state=(folder/entry['path']).resolve(strict=True)
            assert state.is_relative_to(folder) and src.checksum(state)==case['checkpoint_sha256']==entry['sha256']
        return dict(report=result,outputHashes={k:src.checksum(output/(k+'.json')) for k in result['results']})
    assert result['prepared_and_retrieval_unchanged']
    assert all(result[k]==0 for k in ['actual_model_forward_calls','tokenization_calls','ASR_calls'])
    assert len(result['commands'])==5 and len(result['pairs'])==2
    for cmd in result['commands']:
        assert cmd['exit_code']==0 and Path(cmd['cwd']).resolve()==dest
        assert Path(cmd['argv'][4])==dest/'labs'/NAMES[lab][0]/'state_worker_v1.py'
        for flag in ('--request','--output'):
            p=Path(cmd['argv'][cmd['argv'].index(flag)+1])
            assert p.is_relative_to(output)
            if flag=='--request':
                request=read(p)
                assert Path(request['workspace'])==output/'workspace'
                for key in ['packet_folder','control_report','bundle']:
                    if key in request:assert Path(request[key]).is_relative_to(dest)
    counts=result['counts']
    assert all(counts[k]==2 for k in ['attempt','candidate','note'])
    assert counts.get('review',0)==counts.get('model_run',0)==0
    pairs=[]
    for r in result['pairs']:
        assert r['writer_pid']!=r['observer_pid'] and r['saved_review_state']=='unreviewed'
        policy=r['policy']
        control=read(output/(policy+'-control')/'report.json')
        observer=read(output/(policy+'-observe')/'report.json')
        packet=observer['attempt']['packet']
        body={k:v for k,v in packet.items() if k!='packet_sha256'}
        assert digest(body)==packet['packet_sha256']==control['packet_sha256']
        candidate=read(output/(policy+'-control')/'candidate.raw')
        assert candidate['packet_sha256']==packet['packet_sha256']
        assert digest(candidate)==r['candidate_sha256']==control['candidate_sha256']
        assert digest(body['model_input'])==r['model_input_sha256']
        assert observer['attempt']['review'] is None and observer['note']==control['note']
        import base64
        assert base64.b64decode(observer['attempt']['candidate_body_base64'],validate=True)==canonical(candidate)
        pairs.append(dict(policy=policy,attempt=r['attempt_id'],source=r['original_packet_sha256'],
                          packet=body,packetDigest=digest(body),candidate=candidate,
                          candidateDigest=digest(candidate)))
    return dict(workers=5,distinctReopens=2,pairs=pairs,counts=counts,modelCalls=0)


def trial(where,lab,omit):
    folder,archive,target=NAMES[lab]
    location='release/'+archive
    raw=src.read_blob(location)
    command=['labs/'+folder+'/reader_check_v1.py','--output',target]
    with TemporaryDirectory(dir=where,prefix='对照 副本-' if omit else 'fresh-') as tmp:
        dest=Path(tmp).resolve()
        missing=[]
        matched=[]
        inputs={}
        comparisons=0
        with ZipFile(BytesIO(raw)) as z:
            for item in z.infolist():
                p=PurePosixPath(item.filename)
                assert not p.is_absolute() and '..' not in p.parts and '\\' not in item.filename and ':' not in item.filename
                assert (dest/p).resolve().is_relative_to(dest) and not (dest/p).exists()
                if item.is_dir():continue
                buf=z.read(item)
                if p.suffix=='.py':
                    assert buf==(src.ROOT/p).read_bytes()
                    comparisons+=1
                if src.match(buf):
                    assert p.parts[:3]==('labs',folder,'results') and p.suffix not in ['.py','.md']
                    matched.append(item.filename)
                    if omit:
                        missing.append(item.filename)
                        continue
                z.extract(item,dest)
                inputs[item.filename]=sha256(buf).hexdigest()
        assert comparisons==(87 if lab==122 else 213)
        assert len(matched)==(104 if lab==122 else 290)
        assert all(not (dest/p).exists() for p in missing)
        env={k:v for k,v in os.environ.items() if k.upper() not in ['PYTHONPATH','PYTHONHOME']}
        env.update(PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
                   OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
        print('run',lab,'omitted',len(missing),'of',len(matched),'inputs',len(inputs),flush=True)
        out=dest/target
        done=subprocess.run([sys.executable,'-B','-X','utf8',*command],cwd=dest,env=env,
                            capture_output=True,timeout=600)
        if done.returncode:
            print(done.stdout.decode('utf8','replace')[-360:],done.stderr.decode('utf8','replace')[-550:])
            if out.is_dir():
                for file in out.glob('*.stderr'):
                    print(file.name,file.read_text('utf8',errors='replace')[-430:])
            done.check_returncode()
        result=compare(dest,lab,out,read(out/'report.json'))
        assert all(src.checksum(dest/n)==h for n,h in inputs.items())
        assert all(p.is_relative_to(out) or p.relative_to(dest).as_posix() in inputs
                   for p in dest.rglob('*') if p.is_file())
        assert not any((dest/n).exists() for n in missing)
        report=dict(download=src.path_of(location),sha256=sha256(raw).hexdigest(),scripts=comparisons,
                    command=command,inputs=len(inputs),omitted=len(missing),matches=len(matched),evidence=result)
    assert not dest.exists()
    print('verified',lab,omit,flush=True)
    return report


def main(parent,lab):
    rows=[trial(parent,lab,omit) for omit in [False,True]]
    comparisons=[]
    if lab==123:
        left,right=[r['evidence'] for r in rows]
        assert left['counts']==right['counts']
        for a,b in zip(left['pairs'],right['pairs'],strict=True):
            assert a['policy']==b['policy'] and a['source']==b['source'] and a['attempt']!=b['attempt']
            assert a['packetDigest']!=b['packetDigest'] and a['candidateDigest']!=b['candidateDigest']
            packetKeys=different(a['packet'],b['packet'])
            candidateKeys=different(a['candidate'],b['candidate'])
            print(a['policy'],packetKeys,candidateKeys,flush=True)
            assert packetKeys==['packet_id'] and candidateKeys==['packet_sha256']
            rebound={**a['packet'],'packet_id':b['packet']['packet_id']}
            assert canonical(rebound)==canonical(b['packet']) and digest(rebound)==b['packetDigest']
            assert canonical({**a['candidate'],'packet_sha256':digest(rebound)})==canonical(b['candidate'])
            assert canonical(a['packet']['model_input'])==canonical(b['packet']['model_input'])
            assert canonical(a['packet']['bindings'])==canonical(b['packet']['bindings'])
            assert canonical(a['candidate']['claims'])==canonical(b['candidate']['claims'])
            comparisons.append(dict(policy=a['policy'],packetDiff=packetKeys,candidateDiff=candidateKeys,
                                    sameInput=True,sameBindings=True,sameClaims=True,reboundExact=True))
            for sample in (a,b):
                sample['payload']=digest(sample.pop('packet')['model_input'])
                sample['claims']=digest(sample.pop('candidate')['claims'])
                sample.pop('attempt')
    else:
        assert rows[0]['evidence']==rows[1]['evidence']
    assert rows[0]['sha256']==rows[1]['sha256'] and rows[0]['inputs']==rows[1]['inputs']+rows[1]['omitted']
    deps=['numpy','torch'] if lab==122 else ['pillow','jsonschema']
    record=dict(program=src.checksum(SELF),helper=src.checksum(Path(src.__file__)),python=platform.python_version(),
                packages={name:version(name) for name in deps},first=rows[0],second=rows[1],
                equivalent=True,contentComparisons=comparisons,rawIdentical=lab==122,inputsUnchanged=True,temporaryRemoved=True)
    file=SELF.with_name(SELF.stem+'-'+str(lab)+'.json')
    if file.exists() and lab==123:
        # Each trial issues a fresh packet identifier. Compare identities inside each run only.
        saved=read(file)
        for item in (saved,record):
            for slot in ['first','second']:
                for r in item[slot]['evidence']['pairs']:
                    for k in ['packetDigest','candidateDigest']:
                        r.pop(k)
        assert saved==record
    else:
        src.save(file,record)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    main(Path(sys.argv[1]).resolve(strict=True),int(sys.argv[2]))
