from pathlib import Path
import collections,copy,hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import write_json
from neural_data import dataset,CONDITIONS,collate
from neural_train import DEFAULT_CONFIG,validate_config,contract
from neural_model import CounterDecoder

write_json(L/'configs/diagnostic-sft.json',DEFAULT_CONFIG)
for seed in [17,29,43]:
    c=copy.deepcopy(DEFAULT_CONFIG);c.update(seed=seed,profile='full',total_steps=2000,batch_size=32,microbatch=2,warmup_steps=100,eval_every=100)
    validate_config(c);write_json(L/f'configs/full-sft-seed{seed}.json',c)
stats={}
for profile in ['diagnostic','full']:
    stats[profile]={}
    for split in ['train','validation']:
        tasks,rows=dataset(L/'data-v1'/profile,split)
        x,y,mask,n=collate(rows[:4]);assert n==sum(len(r['target']) for r in rows[:4])
        counts=collections.Counter(r['condition'] for r in rows);tokens=collections.Counter()
        for r in rows:tokens[r['condition']]+=len(r['target'])
        assert set(counts)==set(CONDITIONS) and len(set(counts.values()))==1
        stats[profile][split]={'tasks':len(tasks),'examples':len(rows),'conditions':dict(counts),'target_tokens_by_condition':dict(tokens),
          'max_prompt':max(len(r['prompt']) for r in rows),'max_target':max(len(r['target']) for r in rows),'max_combined':max(len(r['prompt'])+len(r['target']) for r in rows),
          'data_hash':hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()}
model=CounterDecoder();assert sum(p.numel() for p in model.parameters())==25312
write_json(D/'preparation.json',{'conditioning':'U-trace,S64-trace,U-direct,S0-direct for each task; equal examples, not equal target-token mass',
 'unseen_training_prompt_budgets':[16,32],'diagnostic_sampling':'random over 64 examples, no exact within-batch or 12-step balance guarantee','stats':stats,
 'parameters':25312,'max_context':512,'new_model_forward_calls':0,'new_backwards':0,'optimizer_updates':0,'diagnostic_contract':contract(L/'data-v1',DEFAULT_CONFIG),
 'full_training_seeds_planned':[17,29,43],'full_training_executed':False})
print({'parameters':25312,'stats':stats,'forward_calls':0})
