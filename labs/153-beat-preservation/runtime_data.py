"""Externally bound view identities and an explicit 4G/4E training sampler."""
from pathlib import Path
import random
from protocol import *
from views import View
from model import stack_conditions
import checkpoint as ck

CONTRACT=Path(__file__).resolve().parent/'runtime-contract.json'
def contract():
    obj=parse_json(CONTRACT.read_bytes());ck.require(obj.get('version')=='bp-runtime-contract-v1','runtime contract');return obj

class Inputs:
    def __init__(self,root,key,gate=None):
        spec=contract()['views'][key];self.key=key;self.root=Path(root).resolve();self.gate=gate
        if gate:gate.permit([self.root/'manifest.json'])
        manifest_raw=(self.root/'manifest.json').read_bytes();ck.require(sha(manifest_raw)==spec['manifest_sha256'],'external view manifest binding')
        m=parse_json(manifest_raw);ck.require(m['identity']==spec['identity'] and m['master_identity']==contract()['master_identity'],'external view/master binding')
        if gate:gate.permit(path_in(self.root,p) for p in m['files'])
        self.view=View(root,supervised=spec['targets']);ck.require(self.view.family==spec['family'] and self.view.store.manifest['split']==spec['split'] and sorted(self.view.cases)==spec['request_ids'],'view IDs/split/family')
        # Bind the complete physical view now, not only the next selected item.
        for name,f in self.view.store.files.items():self.view.store.read(name,f['role'])
        self.ids=spec['request_ids'];self.identity=spec['identity'];self.supervised=spec['targets']
    def load(self,rid,targets=False):return self.view.load(rid,with_target=targets)
    def conditions(self,ids):return stack_conditions([self.load(rid) for rid in ids])

class TrainData:
    def __init__(self,root,split,gate=None):
        ck.require(split in ('train','dev'),'supervised split');self.split=split
        self.G=Inputs(Path(root)/(split+'G'),split+'G',gate);self.E=Inputs(Path(root)/(split+'E'),split+'E',gate)
        self.worlds=[rid//8 for rid in self.G.ids];ck.require(all(w*8+v in self.E.ids for w in self.worlds for v in range(1,8)),'full edit coverage')
        self.identity={'G':self.G.identity,'E':self.E.identity}
    def batch(self,ids):
        conditions=[];targets=[]
        for rid in ids:
            integer(rid,0,6143,'training ID');view=self.G if rid%8==0 else self.E
            c,t=view.load(rid,targets=True);conditions.append(c);targets.append(t)
        import torch
        return stack_conditions(conditions),torch.from_numpy(np.stack(targets))
    def validation_ids(self):
        # One complete world from each of four held-out development templates.
        worlds=[]
        for template in sorted({w//24 for w in self.worlds}):worlds.append(min(w for w in self.worlds if w//24==template))
        return [w*8+v for w in worlds for v in range(8)]

class Sampler:
    def __init__(self,worlds,seed):self.worlds=list(worlds);self.seed=seed;self.rng=random.Random(seed);self.batches=0
    def next(self):
        ids=[self.rng.choice(self.worlds)*8 for _ in range(4)]
        ids += [self.rng.choice(self.worlds)*8+self.rng.randrange(1,8) for _ in range(4)]
        self.batches+=1;return ids
    def state(self):return {'seed':self.seed,'batches':self.batches,'python_rng':self.rng.getstate(),'batch_cursor':0}
    def restore(self,state,batches):
        ck.require(type(state) is dict and set(state)=={'seed','batches','python_rng','batch_cursor'} and state['seed']==self.seed and type(state['batches']) is int and state['batches']==batches and type(state['batch_cursor']) is int and state['batch_cursor']==0,'sampler fields/cursor')
        expected=Sampler(self.worlds,self.seed)
        for _ in range(batches):expected.next()
        ck.require(ck.identity(state)==ck.identity(expected.state()),'sampler trajectory')
        self.rng.setstate(state['python_rng']);self.batches=batches
