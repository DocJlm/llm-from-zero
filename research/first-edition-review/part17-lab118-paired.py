"""Recount the 1704 worked example from the retained per-slot rows in the Lab109 ZIP."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

MANIFEST=HERE/'part16-lab109-step-bundle.json'
SAMPLES='research/first-edition-review/part16-conditional-diffusion/samples'
OFFSETS=range(128)


def recount(z,meta,steps,scale):
    job=f'S-VQ-101-n{steps}-s{scale}-r22'
    prefix=f'{SAMPLES}/{job}/'
    def content(name):
        data=z.read('ddim-step-pairs/'+prefix+name)
        assert sha256(data).hexdigest()==meta['members'][prefix+name]
        return data
    plan=json.loads(content('plan.json'))['job']
    assert (plan['id'],plan['seed'],plan['sampling_seed'],plan['steps'],plan['cfg_scale'])==(job,101,22,steps,scale)
    report=json.loads(content('report.json'))
    assert report['job']==job and report['status']=='complete' and report['planned']==report['completed']==3072
    initial={}
    hits={'nearest':set(),'matched':set()}
    seen=set()
    for cid,record in report['shards'].items():
        raw=content(cid+'/receipt.json')
        assert sha256(raw).hexdigest()==record['receipt_sha256']
        receipt=json.loads(raw)
        i=receipt['condition']
        assert i not in initial and receipt['requested']==cid
        initial[i]=(cid,receipt['initial_sha256'])
        raw=content(cid+'/slots.jsonl')
        assert sha256(raw).hexdigest()==receipt['files']['slots.jsonl']
        for line in raw.splitlines():
            row=json.loads(line)
            slot=row['slot']
            assert slot not in seen and slot//128==i and row['requested']==cid and row['completed']
            seen.add(slot)
            same=bool(row['nearest'] and row['nearest'].split('/')[1]==cid and not row['tied'])
            assert row['matched']==(same and row['accepted'])
            if same:
                hits['nearest'].add(slot)
            if row['matched']:
                hits['matched'].add(slot)
    assert seen==set(range(3072)) and set(initial)==set(range(24))
    return initial,hits


def shift(rows,offset):
    # Slot numbers are global; never move a match to a different request.
    return {128*(j//128)+(j+offset)%128 for j in rows}


def main():
    assert __debug__
    meta=read(MANIFEST)
    path=ROOT/meta['archive']
    assert digest(path)==meta['sha256']
    order=[(16,1),(64,1),(16,3),(64,3)]
    with ZipFile(path) as z:
        pairs=[recount(z,meta,*key) for key in order]
    initial=pairs[0][0]
    assert all(d==initial for d,_ in pairs)
    result={}
    for metric,expected in [('nearest',[301,319,534,587]),('matched',[1,2,1,1])]:
        a,b,c,d=[row[metric] for _,row in pairs]
        counts=list(map(len,(a,b,c,d)))
        assert counts==expected
        changes={i:int(i in d)-int(i in c)-int(i in b)+int(i in a) for i in range(3072)}
        assert sum(changes.values())==len(d)-len(c)-len(b)+len(a)
        hist=Counter(changes.values())
        joint=[len(shift(a,i)&b) for i in OFFSETS]
        result[metric]=dict(counts=counts,interaction_numerator=sum(changes.values()),
                            per_slot_differences=dict(sorted(hist.items())),joint_s1_for_offsets_0_to_127=joint)
        if metric=='matched':
            result[metric]['positive_slots_in_order']=[sorted(s) for s in (a,b,c,d)]
            assert c=={2950} and d=={3056} and joint[:2]==[1,0]
            assert {i:x for i,x in changes.items() if x}=={2210:-1,2950:-1,3056:1}
    evidence=dict(script=digest(Path(__file__)),archive=meta['sha256'],
                  scope='saved VQ scores only, no new sampling, training or image scoring',
                  seed=101,sampling_seed=22,order_steps_scale=order,slots_per_job=3072,
                  common_initial_shard_hashes=len(initial),rows=4*3072,metrics=result)
    write(HERE/'part17-lab118-paired.json',evidence)
    for k,row in result.items():
        print(k,row['counts'],row['interaction_numerator'],row['per_slot_differences'],row['joint_s1_for_offsets_0_to_127'][:2])


if __name__=='__main__':
    main()
