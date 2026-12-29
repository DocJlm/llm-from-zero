from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/visual-evidence-evaluation.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='d93343bc6b77aa5ecc18ffd101110cdbdca02547'
NAME='instruction-evidence'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==19872875 and len(names)==len(set(names))==983 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==36692122
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/103-visual-evidence/',NAME+'/research/first-edition-review/part16-instruction-record/',NAME+'/research/evidence-hallusionbench-probe-v1/')) and '/windows/' not in n}
sources={k:sha(b) for k,b in files.items()}

from collections import Counter
import numpy as np
from PIL import Image
from importlib.util import spec_from_file_location,module_from_spec
base='labs/103-visual-evidence/'
vr='research/first-edition-review/part16-instruction-record/'
cpu=HERE/'part16-instruction-replay-20261230.json'
prior=read(cpu)
assert prior['archive']==archive and prior['released'] and digest(cpu.with_suffix('.py'))==prior['driver']
def get(k):return json.loads(files[k+'.json'])
def lab(k):return get(base+k)
d=read(ROOT/'docs/.vitepress/theme/data/visual-evidence-examples.json')
scores=get(vr+'lesson-observations')['evidence']
assert digest(ROOT/vr/'lesson-observations.json')==sources[vr+'lesson-observations.json']
ids=read(ROOT/'docs/.vitepress/theme/data/visual-output-ids.json')
external={}
for ref in d['sources']:
    k=ref['path']
    if k not in files:
        assert k.startswith('research/evidence-pope-probe-v1/')
        external[k]=sha(git(PIN,k))
    assert sources.get(k,external.get(k))==ref['sha256'],k
assert len(d['sources'])==59 and len(external)==2
assets={}
pixels={}
for key,ref in d['images'].items():
    raw=files[ref['original']['path']]
    src=ref['published']['path']
    assert digest(ROOT/src)==sha(raw)==ref['original']['sha256']==ref['published']['sha256']
    with Image.open(BytesIO(raw)) as im:
        pixels[key]=im.convert('RGB').tobytes()
        assert sha(pixels[key])==ref['rgb_sha256']
    assets[src]=sha(raw)
assert len(assets)==31
for w in d['witnesses']:
    a,b=w['originals']
    l,r=w['masked']
    assert pixels[a]!=pixels[b] and pixels[l]==pixels[r]
    assert len(set(w['answers']))==2 and w['gold']=='unknown'
assert len(d['witnesses'])==5
assert d['groups']==lab('inputs-v1/groups') and d['edges']==lab('inputs-v1/edges')
assert len(d['families'])==6 and len(d['groups'])==18 and len(d['edges'])==72
registered=d['records']
assert len(ids)==len(registered)==90 and ids.keys()==registered.keys()
assert len(set(r['question'] for r in registered.values()))==18
relations=Counter()
for edge in d['edges']:
    a,b=[registered[edge[k]] for k in ('base','changed')]
    assert a['question']==b['question']
    relation='invariant' if a['gold']==b['gold'] else 'insufficient_evidence' if b['gold']=='unknown' else 'answer_change'
    assert edge['expected_relation']==relation,edge
    relations[relation]+=1
print(relations,flush=True)
authored={}
with TemporaryDirectory(dir=ROOT,prefix='evidence103-') as tmp:
    root=Path(tmp)
    for path,blob in files.items():
        if not path.startswith(base) or '/results/' in path:continue
        dest=root/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(blob)
    spec=spec_from_file_location('lab103',root/base/'evidence_eval.py')
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    materials=mod.load_materials()
    project_request=mod.project_request
    assets_by_id=materials['assets']
    image_directory=materials['root']
    fragment,=re.findall(r'```python\n([^\x60]*)```',page)
    context=dict(project_request=project_request,assets=assets_by_id,image_directory=image_directory)
    requests={}
    for registered_row in materials['rows']:
        key=registered_row['id']
        assert registered[key]==registered_row
        context.update(registered_row=registered_row)
        exec(fragment,context)
        payload=context['model_input']
        assert set(payload)=={'text','images'} and payload['text']==registered_row['question']
        assert [im.tobytes() for im in payload['images']]==[pixels[k] for k in registered_row['image_order']]
        requests[key]=mod.payload_digest(payload)
    assert len(requests)==90
    for probe in d['finite_parser_cases']:
        assert mod.parse_answer(probe['raw'],probe['kind'])==probe['expected']
    for case in d['scores']:
        key=case['id']
        folder=base+'results/cpu-contract-v1/'+key
        packages=[get(k[:-5]) for k in sorted(files) if k.startswith(folder+'-shard-') and k.endswith('.json')]
        assert packages
        actual=mod.score_packages(packages,materials)
        assert actual==get(folder+'-scores')
        assert actual['summary']==case['summary']
        rows={v['id']:v['success'] for v in case['rows']}
        assert len(rows)==90 and all(rows[v['id']]==v['success'] for v in actual['rows'])
        ng=sum(all(rows[k] for k in group['required_members']) for group in d['groups'])
        ne=sum(rows[e['base']] and rows[e['changed']] for e in d['edges'])
        totals=[sum(rows.values()),ng,ne]
        assert totals==[actual['summary'][k]['numerator'] for k in ['rows','groups','edges']]
        authored[key]=totals
    for case,reference in [('A07','A01'),('A08','A06')]:
        prefix=base+'results/cpu-contract-v1/'
        package=[get(prefix+f'{case}-shard-{i}') for i in reversed(range(3))]
        result=mod.score_packages(package,materials)
        assert result==get(prefix+case+'-scores')
        expected=get(prefix+reference+'-scores')
        assert all(result[k]==expected[k] for k in ['summary','rows','groups','edges'])
    for limit in ('16','64'):
        archive_key=vr+'smol'+limit+'/'
        scored=mod.score_packages([get(archive_key+'predictions')],materials)
        assert scored==get(archive_key+'scores') and scored['summary']==scores['totals'][limit]
assert not root.exists()
print(authored)

prefix=base+'results/processor-v1/'
verified=Counter()
for budget,settings in d['processor']['budgets'].items():
    for sid in (registered if budget=='low' else d['processor']['matrix']['extra_ids']):
        tag=prefix+('low/'+sid if budget=='low' else 'other-budgets/'+sid+'-'+budget)+'/'
        trace=get(tag+'trace')
        if budget=='low' and sid in d['processor']['selected']:assert trace==d['processor']['selected'][sid]
        row,=trace['rows']
        assert row['request_sha256']==requests[sid] and trace['budget']==budget
        order=registered[sid]['image_order']
        with np.load(BytesIO(files[tag+'arrays.npz']),allow_pickle=False) as ar:
            count=row['input_tokens']
            assert ar['input_ids'].shape==(1,count) and ar['attention_mask'].all()
            assert ar['position_ids'].shape==(3,1,count)
            assert ar['position_ids'].max()+1-count==row['rope_delta']==ar['rope_deltas'].item()
            assert len(order)*settings['visual_tokens']==row['visual_tokens']
            assert ar['pixel_values'].shape==(len(order)*settings['patches'],1176)
            tokens=ar['input_ids'][0]
            for i,(asset,v) in enumerate(zip(order,row['image_occurrences'],strict=True)):
                assert v['occurrence']==i and v['decoded']['rgb_sha256']==sha(pixels[asset])
                assert v['grid']==settings['grid_thw']==ar['image_grid_thw'][i].tolist()
                l,r=v['patch_interval']
                assert (l,r)==(i*settings['patches'],(i+1)*settings['patches'])
                assert sha(ar['pixel_values'][l:r].tobytes())==v['processed']['sha256']
                l,r=v['padded_token_interval']
                assert r-l==settings['visual_tokens'] and np.all(tokens[l:r]==151655)
                assert (tokens[l-1],tokens[r])==(151652,151653)
        verified[budget]+=1
        if budget=='low':verified['appearances']+=len(order)
print(verified)
totals=Counter()
out={r['id']:r for r in scores['rows']}
assert len(out)==90
for cap in ('16','64'):
    folder=vr+'smol'+cap+'/'
    plan=get(folder+'plan')
    assert plan['eos_token_id']==49279
    logs=[json.loads(v) for v in files[folder+'tokens.jsonl'].splitlines()]
    assert len(logs)==90
    for row,score in zip(logs,get(folder+'scores')['rows'],strict=True):
        sid=row['id']
        seq=row['new_ids']
        assert sid==score['id'] and requests[sid]==row['request_sha256'] and seq==ids[sid][cap]
        assert all(row[k]==v for k,v in score['prediction'].items())
        assert 0<len(seq)<=int(cap) and 49279 not in seq[:-1] and row['images']==len(registered[sid]['image_order'])
        assert out[sid]['question']==registered[sid]['question'].splitlines()[-1]
        assert out[sid]['images']==registered[sid]['image_order'] and out[sid]['gold']==registered[sid]['gold']
        assert out[sid]['outputs'][cap]==dict(raw=row['raw_text'],tokens=len(seq),finish=row['finish_reason'],
                                              state=score['state'],success=score['success'])
        if seq[-1]==49279:
            assert row['finish_reason']=='eos' and score['state']=='invalid'
        else:assert row['finish_reason']==score['state']=='length' and len(seq)==int(cap)
        if cap=='64':
            prev=first[sid]
            assert prev['input_ids_sha256']==row['input_ids_sha256']
            assert prev['new_ids']==seq[:len(prev['new_ids'])]
            if prev['finish_reason']=='eos':
                assert prev['new_ids']==seq
                totals['both']+=1
            else:totals['extended' if row['finish_reason']=='eos' else 'capped']+=1
    if cap=='16':first={v['id']:v for v in logs}
assert totals==dict(both=43,extended=14,capped=33)
assert out['S02-Q2-base']['outputs']['16']['raw'].endswith(chr(65533))
assert ids['S02-Q2-base']['64'][16:]==[224,30567,112,19076,49279]
options=get(vr+'choices/scores')
assert {r['id'] for r in options}=={sid for sid,r in registered.items() if r['answer_kind']=='boolean'}
choices=dict(original=0,gray=0,always_yes=0,changed=0,total=len(options))
for r in options:
    sid=r['id']
    assert r['request_sha256']==requests[sid]
    ref=registered[sid]['gold']
    for kind in ('original','gray'):
        entry=r[kind]
        logps=entry['per_token_logps']
        assert set(logps)=={'yes','no','unknown'} and all(len(arr)==2 for arr in logps.values())
        sums={k:sum(arr) for k,arr in logps.items()}
        assert entry['choice']==max(sums,key=sums.get)
        assert out[sid]['choices'][kind]==dict(choice=entry['choice'],logps=sums)
        choices[kind]+=int(entry['choice']==ref)
    choices['changed']+=int(r['original']['choice']!=r['gray']['choice'])
    choices['always_yes']+=int(ref=='yes')
assert choices==scores['choice_summary']
print(totals,choices)
cases=dict(d,token_ids=ids)
extras=dict(pin=PIN,archive=archive,sources=sources,external=external,cpu=digest(cpu),scores=scores,assets=assets,
            relations=relations,verified=verified,totals=totals,choices=choices,authored=authored,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
