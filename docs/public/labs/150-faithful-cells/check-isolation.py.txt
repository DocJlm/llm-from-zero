from pathlib import Path
import argparse,json,subprocess,sys
from common import new_dir,read_json,read_rows,write_json
p=argparse.ArgumentParser();p.add_argument('--lab',required=True);p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();lab=Path(a.lab).resolve();data=Path(a.data).resolve();out=new_dir(a.out)
images={split:{r['image'] for r in read_rows(data/'public'/f'{split}.jsonl')} for split in ['train','validation','test']}
names=[('train',x) for x in ['target-full-v1','target-pause-v1','target-resume-v1','draft-full-v1','draft-pause-v1','draft-resume-v1']]
gen=['greedy-ar-v1','greedy-draft-v1','random-full-v1','random-ar-v1','random-reverse-v1','random-prefix9-v1','random-resume7-to9-v1']+[f'random-{kind}{n}-v1' for n in [0,1,7,13] for kind in ['pause','resume']]
names += [('generate',x) for x in gen]+[('score','score-greedy-v1'),('score','scoring-check-v1/evaluation')]
records=[]
for role,name in names:
    events=read_json(lab/name/'read-audit.json');assert events and all(e['allowed'] and not e['write'] and e['role']==role for e in events)
    paths={e['path'] for e in events};allowed={'manifest.json'}
    if role=='train':allowed|={'public/train.jsonl','public/validation.jsonl','private/train.jsonl','private/validation.jsonl'}|images['train']|images['validation'];assert 'private/test.jsonl' not in paths
    elif role=='generate':allowed|={'public/test.jsonl'}|images['test'];assert not any(s.startswith('private/') for s in paths)
    else:allowed|={'public/test.jsonl','private/test.jsonl'};assert not any(s.startswith('public/images/') for s in paths)
    assert paths<=allowed,(name,paths-allowed);records.append({'run':name,'role':role,'open_events':len(events),'unique_paths':len(paths),'passed':True})
probe='''from pathlib import Path
import sys,json
import audit
root=Path(sys.argv[1]);role=sys.argv[2];events=audit.enable(root,role)
(root/'manifest.json').read_bytes()
bad='private/test.jsonl' if role=='train' else 'private/train.jsonl'
try:(root/bad).read_bytes()
except PermissionError:pass
else:raise AssertionError('forbidden open accepted')
assert events[-1]['path']==bad and not events[-1]['allowed']
print(json.dumps({'passed':True,'role':role,'events':events}))
'''
probes=[]
for role in ['train','generate','score']:
    r=subprocess.run([sys.executable,'-B','-X','utf8','-c',probe,str(data),role],cwd=Path(__file__).resolve().parent,capture_output=True,text=True,encoding='utf8');(out/(role+'-probe.log')).write_text(r.stdout+r.stderr,encoding='utf8');assert r.returncode==0,r.stderr;probes.append(json.loads(r.stdout))
write_json(out/'result.json',{'passed':True,'actual_run_audits':records,'runs':len(records),'negative_open_probes':probes,'training_and_generation_test_answers_opened':False,'generator_inputs_private_files':False,'scope':'Actual file opens beneath the selected data root; not a general OS sandbox or claim about all possible code paths','new_neural_runs':0});print({'passed':True,'run_audits':len(records),'negative_probes':3})
