from pathlib import Path
import argparse,json
from spec import canonical
from runtime_data import Data,Sampler
def main(data,views,out):
    out.mkdir(parents=True,exist_ok=False);d=Data(data,views);checks=[]
    def check(name,value):assert value,name;checks.append(name)
    a=d.public('train');v=d.public('val');t=d.public('generate');check('role_counts',list(map(len,[a,v,t]))==[2412,318,399])
    check('disjoint_request_ids',not ({r['id'] for r in a}&{r['id'] for r in v}|{r['id'] for r in a}&{r['id'] for r in t}|{r['id'] for r in v}&{r['id'] for r in t}))
    check('train_val_only_single',all(r['role']=='single' for r in a+v))
    b=d.batch(a[:2],'train');c=d.batch(v[:2],'val');check('actual_supervised_RGB_shapes',b['source'].shape==b['target'].shape==c['source'].shape==(2,3,64,64))
    current=d.data/t[0]['source'];d.source_array(t[0],'generate');other=next(r for r in t if r['source']!=t[0]['source'])
    forbidden=[d.data/'private/truth.jsonl',d.views/'private/test.jsonl',d.data/other['source']]
    for i,p in enumerate(forbidden):
        try:
            with d.audit.scope('generate',[current],[t[0]['id']]):p.read_bytes()
        except PermissionError:check('actual_open_denied_'+str(i),True)
        else:raise AssertionError(p)
    try:d.truths('generate')
    except ValueError:check('generation_truth_API_rejected',True)
    else:raise AssertionError('generation truth allowed')
    truth=d.truths('score');check('scoring_test_truth_allowed',len(truth)==399)
    bad=dict(t[0]);bad['source']=other['source']
    try:d.source_array(bad,'generate')
    except ValueError:check('mutated_request_source_rejected',True)
    else:raise AssertionError('source mutation')
    s=Sampler(['a','b','c'],5);prefix=s.next(5);saved=s.state();tail=s.next(8);r=Sampler(['a','b','c'],5);r.restore(saved);check('sampler_epoch_crossing_resume',tail==r.next(8) and s.state()==r.state())
    check('only_probe_reads_blocked',sum(not e['allowed'] for e in d.audit.events)==3)
    check('combined_truth_never_read',all(not e['allowed'] for e in d.audit.events if e['path']=='data/private/truth.jsonl'))
    result={'passed':True,'checks':checks,'check_count':len(checks),'data_identity':d.identity,'read_events':len(d.audit.events),'denied_open_events':3,'neural_forwards':0,'optimizer_updates':0,'scope':'Adopted Python open events under two data roots; not a general operating-system sandbox.'}
    (out/'result.json').write_bytes(canonical(result)+b'\n');(out/'read-audit.json').write_bytes(canonical(d.audit.events)+b'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--views',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.data,a.views,a.out)
