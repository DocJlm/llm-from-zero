from pathlib import Path
import argparse,hashlib,itertools,json,sys
from task_data import VOCAB,TOKEN,prompt,evaluate_response,population_advantages
def main():
    if sys.flags.optimize:raise SystemExit('Run without -O; checks use assertions')
    ap=argparse.ArgumentParser();ap.add_argument('--data',required=True);ap.add_argument('--out',required=True);args=ap.parse_args();data=Path(args.data);out=Path(args.out)
    if out.exists():raise SystemExit('output already exists; no overwrite')
    manifest=json.loads((data/'MANIFEST.json').read_bytes());expected={'worlds.jsonl','sft-examples.jsonl','vocabulary.json'}
    assert {r['path'] for r in manifest['files']}==expected
    for row in manifest['files']:assert hashlib.sha256((data/row['path']).read_bytes()).hexdigest()==row['sha256']
    rows=[json.loads(x) for x in (data/'worlds.jsonl').read_text(encoding='utf8').splitlines()];examples=[json.loads(x) for x in (data/'sft-examples.jsonl').read_text(encoding='utf8').splitlines()]
    assert json.loads((data/'vocabulary.json').read_bytes())==VOCAB
    assert len(rows)==5050 and {(x['a'],x['b']) for x in rows}==set(itertools.combinations_with_replacement(range(100),2))
    index={x['world_id']:x for x in rows};assert len(index)==5050
    split={s:{r['world_id'] for r in rows if r['split']==s} for s in ['SFT','RL','validation','test']};assert [len(x) for x in split.values()]==[1010,3030,505,505]
    for a,b in itertools.combinations(split.values(),2):assert not a&b
    assert [r['split_key'] for r in rows]==sorted(r['split_key'] for r in rows)
    for rank,row in enumerate(rows):
        assert row['split']==('SFT' if rank<1010 else 'RL' if rank<4040 else 'validation' if rank<4545 else 'test')
        a,b=row['a'],row['b'];assert row['world_id']==f'w-{a:02d}-{b:02d}' and row['answer']==a+b
        assert row['split_key']==hashlib.sha256(f'm1-world-v1:137:{a:02d}:{b:02d}'.encode()).hexdigest()
        normal=[VOCAB[t] for t in prompt(a,b)];swapped=[VOCAB[t] for t in prompt(a,b,True)];assert len(normal)==len(swapped)==8
        assert ''.join(normal[2:4])==f'{a:02d}' and ''.join(swapped[2:4])==f'{b:02d}'
    assert len(examples)==2020 and len({x['example_id'] for x in examples})==2020
    assert {x['example_id'] for x in examples}=={world+suffix for world in split['SFT'] for suffix in ['-short','-long']}
    for ex in examples:
        w=index[ex['world_id']];assert w['split']=='SFT' and ex['prompt_ids']==prompt(w['a'],w['b']) and ex['response_origin']=='synthetic_teacher'
        assert ex['example_id'] in [ex['world_id']+'-short',ex['world_id']+'-long']
        decoded=[VOCAB[t] for t in ex['response_ids']]
        if ex['example_id'].endswith('-long'):assert decoded[0]=='WORK' and decoded.count('RECHECK')==1 and decoded.count('SEP')==2
        else:assert decoded[0]=='ANS'
        assert evaluate_response(w['a'],w['b'],ex['response_ids'],stop_reason='eos',max_response=32)['reward']==1
    def enc(words):return [TOKEN[x] for x in words]
    controls=[]
    for words,reason,cap,reward in [(['ANS','1','5','EOS'],'eos',32,1),(['ANS','1','6','EOS'],'eos',32,0),(['ANS','0','1','5','EOS'],'eos',32,0),(['ANS','EOS'],'eos',32,0),(['ANS','ANS','1','5','EOS'],'eos',32,0),(['PAD','ANS','1','5','EOS'],'eos',32,0),(['WORK','3','+','1','2','=','1','5','SEP','ANS','1','5','EOS'],'eos',32,1),(['WORK']*16,'length',16,-.2),(['ANS','1','5','EOS'],'eos',4,1)]:
        result=evaluate_response(3,12,enc(words),stop_reason=reason,max_response=cap);assert result['reward']==reward;controls.append({'words':words,'stop_reason':reason,'max_response':cap,'result':result})
    invalid=[('empty',[], 'eos',32),('bad_id',[999], 'length',1),('boolean_id',[True], 'length',1),('short_length_capture',enc(['WORK']*3),'length',16),('EOS_as_length',enc(['ANS','1','5','EOS']),'length',4),('extra_after_EOS',enc(['ANS','1','5','EOS','1']),'eos',32),('missing_EOS',enc(['ANS','1','5']),'eos',32),('unknown_stop',enc(['ANS','1','5','EOS']),'error',32),('over_cap',enc(['ANS','1','5','EOS']),'eos',3)]
    rejections=[]
    for label,ids,reason,cap in invalid:
        try:evaluate_response(3,12,ids,stop_reason=reason,max_response=cap)
        except ValueError as e:rejections.append({'case':label,'error':str(e)})
        else:raise AssertionError(label)
    assert population_advantages([1,0])==[1,-1]
    for rewards in [[1,1],[0,0],[1],[float('nan'),0]]:
        try:population_advantages(rewards)
        except ValueError as e:rejections.append({'case':'bad_advantage_group','input':repr(rewards),'error':str(e)})
        else:raise AssertionError(rewards)
    report={'passed':True,'worlds':5050,'order_variants_checked':10100,'synthetic_teacher_responses_checked':2020,'split_counts':{k:len(v) for k,v in split.items()},'reward_controls':controls,'contract_rejections':rejections,'model_generated_responses':0,'data_manifest_sha256':hashlib.sha256((data/'MANIFEST.json').read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'task_data_sha256':hashlib.sha256(Path(__file__).with_name('task_data.py').read_bytes()).hexdigest()}
    out.mkdir(parents=True);(out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'worlds':5050,'teacher_controls':2020,'reward_cases':len(controls),'rejections':len(rejections)}))
if __name__=='__main__':main()
