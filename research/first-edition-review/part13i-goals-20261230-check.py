"""Match 1309 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='74fe72f608ad22fa3914bf8e6d48536a5b737dbd'
STEM='research/first-edition-review/part13i-goals-20261230'
TESTS=["tests/deployment-budget.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from zipfile import ZipFile
    from io import BytesIO
    import re,shlex
    assert replay['cpu']==lab['extra']
    old='research/first-edition-review/part13-'
    assert lab['run']==sha(files[old+'model-run.json']) and lab['convert']==sha(files[old+'conversion.json'])
    model=json.loads(files[old+'model-run.json'])
    rows=json.loads(files[old+'conversion.json'])['source_manifest']['files']
    assert len(rows)==10 and sum(x['bytes'] for x in rows)==lab['original']['bytes']==1519209243
    assert [x.split()[0] for x in lab['original']['guards']]==['FileExistsError','FileNotFoundError','ValueError','ValueError']
    with ZipFile(BytesIO(files[lab['extra']['path']])) as cpu:
        provenance=json.loads(cpu.read('inference-cpu-record/provenance.json'))
        actual=shlex.split(provenance['cli_command'])
        assert provenance['artifact']==json.loads(z.read('inference-experiments/labs/79-local-deployment/artifact.json'))
        assert sha(cpu.read('inference-cpu-record/cli/answer.txt'))==model['answer_sha256']
        log=cpu.read('inference-cpu-record/cli/cpu-info.log').decode()
        assert all(re.search(fr'/ +{k} tokens',log) for k in [52,186,238])
        assert 'n_tokens = 237, truncated = 0' in log
    assert lab['counters']==dict(context=2048,prompt=52,generated=186,total=238,stored=237)
    assert len(site['links'])==4 and len(site['states'])==36
    page=files[next(iter(lab['pages']))].decode()
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1309
        if k=='command':
            i,line=data
            assert line in page and shlex.split(line.replace(chr(92),'/'))[1:]==actual[1:]
            assert line.startswith(('./build-cpu/bin/llama-cli ','.'+chr(92)+'build-cpu'+chr(92)+'bin'+chr(92)+'Release'+chr(92)+'llama-cli.exe ')[i])
            seen.add((w,px,k,i))
        elif k=='exercise':
            assert data==[px==17]
            seen.add((w,px,k))
        else:
            cap,j=map(int,k.split('-'))
            count=[52,237,cap][j]
            assert lab['cases'][k]==dict(positions=count,perToken=114688,bytes=count*114688,mib=count*7/64,maximum=cap*7//64)
            assert data==[[str(cap),['读完提示','释放前','假设填满'][j],'114688 B',f'{count} / {cap}',f'{count*114688} B',
                           f'{count*7/64:f}'.rstrip('0').rstrip('.')+' MiB',f'{cap*7//64} MiB',
                           ['52 枚提示','52 + 186 − 1 = 237',f'假定已处理 {cap} 枚'][j]]]
            seen.add((w,px,k))
    assert len(seen)==36


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1309],TESTS,check)
