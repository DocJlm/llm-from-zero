"""Replay the previous call in one live Lab86 runner and compare it to a fresh one."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
FILE='labs/application-retrieval/application-retrieval.zip'
LAB='labs/86-limited-tools'
INPUTS=['task.json','cards.json','parameters.json','answer.schema.json','fixtures.jsonl','requirements.txt','replay.py']


def load(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return sha256(raw).hexdigest()


def exercise(lab):
    sys.path.insert(0,str(lab))
    import replay
    assert Path(replay.__file__).resolve().parent==lab
    from importlib.metadata import version
    assert version('jsonschema')=='4.26.0'
    config,rows=replay.load_inputs()
    original=next(row for row in rows if row['scenario_id']=='T01')
    first=deepcopy(original['steps'][0])

    def edit(version,new_id=False):
        step=deepcopy(first)
        call=json.loads(step['raw_proposal'])
        call['arguments']['version']=version
        if new_id:call['call_id']='call_lookup_2'
        step['raw_proposal']=json.dumps(call,separators=(',',':'))
        return step

    def run(steps,tag):
        row=deepcopy(original)
        row['steps']=deepcopy(steps)
        r=replay.Runner(config['task.json'],config['cards.json'],config['parameters.json'],
                        config['answer.schema.json'],row,tag)
        data={}
        def save(index,raw):
            data[index]=raw
            return f'memory/{index}'
        result=r.run(save)
        assert len(data)==len(steps)
        return dict(body=result['counts']['tool_body_calls'],proposals=[
           {k:e[k] for k in ['call_id','code','replayed','reused_proposal_index']}
           for e in result['events']])

    stale=edit('card-v2')
    return dict(shared=run([first,first,stale],'cache-shared'),
                fresh=run([stale],'cache-fresh'),
                distinct=run([first,edit('card-v2',True)],'cache-distinct'))


def check():
    book=ROOT/'docs/public'/FILE
    row,=[r for r in load(ROOT/'docs/.vitepress/application-versions.json') if r['path']==FILE]
    assert sha(book.read_bytes())==row['current']
    with TemporaryDirectory(prefix='cached-card-') as tmp:
        lab=Path(tmp)
        hashes={}
        with ZipFile(book) as z:
            for name in INPUTS:
                raw=z.read('application-retrieval/'+LAB+'/'+name)
                assert raw==(ROOT/LAB/name).read_bytes()
                hashes[name]=sha(raw)
                (lab/name).write_bytes(raw)
        out=exercise(lab)
    assert not lab.exists()
    return dict(program=sha(SELF.read_bytes()),book=row['current'],files=hashes,cases=out,modelCalls=0,released=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    proof=check()
    runs=proof['cases']
    assert [r['body'] for r in runs.values()]==[1,0,1]
    a,b,c=[r['proposals'] for r in runs.values()]
    assert [e['code'] for e in a]==['ok','ok','call_id_conflict']
    assert len({e['call_id'] for e in a})==1
    assert a[1]['replayed'] and a[1]['reused_proposal_index']==1
    assert [e['code'] for e in b]==['task_version_mismatch']
    assert [e['code'] for e in c]==['ok','task_version_mismatch']
    assert c[0]['call_id']!=c[1]['call_id'] and b[0]['call_id']==a[0]['call_id']
    path=SELF.with_suffix('.json')
    if not path.exists():
        path.write_bytes((json.dumps(proof,indent=2)+'\n').encode())
    assert load(path)==proof
    print(proof['cases'])
