"""Original deterministic paired-world generator; no scoring oracle import."""
import random
from common import digest, require

def encode(events, target):
    return [1]+[x for k,v in events for x in (6+k,14+v,3)]+[4,6+target,5]

def generate(config):
    rng = random.Random(config['seed'])
    problems, worlds = [], []
    seen_inputs, seen_pairs = set(), set()
    attempts = 0
    for split in config['splits']:
        for E, age in split['strata']:
            made = 0
            while made < split['worlds_per_stratum']:
                attempts += 1
                require(attempts <= 100000, 'generation attempts exhausted')
                target = rng.randrange(8); r = E-age
                order = list(range(8)); rng.shuffle(order)
                if r < 8:
                    at = order.index(target); order[at], order[r] = order[r], order[at]
                events = []
                for i in range(E):
                    if i < 8: key = order[i]
                    elif i == r: key = target
                    elif i > r: key = rng.choice([k for k in range(8) if k != target])
                    else: key = rng.randrange(8)
                    events.append([key, rng.randrange(8)])
                other = [x[:] for x in events]
                other[r][1] = (other[r][1]+rng.randrange(1,8)) % 8
                inputs = [encode(events,target), encode(other,target)]
                hashes = [digest(x) for x in inputs]
                pair_hash = digest(sorted(hashes))
                if pair_hash in seen_pairs or any(h in seen_inputs for h in hashes): continue
                seen_pairs.add(pair_hash); seen_inputs.update(hashes)
                wid = f'w{len(worlds):04d}'; ids = [wid+'-0',wid+'-1']
                worlds.append({'id':wid,'split':split['name'],'stratum':f'E{E}-a{age}',
                    'E':E,'age':age,'target':target,'last_record':r,'ids':ids,'pair_sha256':pair_hash})
                for variant, tokens in enumerate(inputs):
                    problems.append({'id':ids[variant],'world':wid,'split':split['name'],
                        'stratum':f'E{E}-a{age}','variant':variant,'tokens':tokens,'input_sha256':hashes[variant]})
                made += 1
    return problems, worlds, {'seed':config['seed'],'attempts':attempts,
        'duplicate_world_attempts':attempts-len(worlds),'worlds':len(worlds),'examples':len(problems)}
