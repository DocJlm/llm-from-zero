"""Hash-checked role data; never imports the generator or answer oracle."""
from pathlib import Path
import io,json,hashlib,random
from PIL import Image
import torch
import codec
from common import require,digest

class Data:
    def __init__(self,root):
        self.root=Path(root).resolve();self.manifest=json.loads((self.root/'manifest.json').read_bytes());require(self.manifest['format']=='faithful-cells-data-v1','data schema')
        self.files={r['path']:r for r in self.manifest['files']};self.identity=digest(self.manifest)
    def bytes(self,name):
        require(name in self.files,'unlisted data file');raw=(self.root/name).read_bytes();ref=self.files[name]
        require(len(raw)==ref['bytes'] and hashlib.sha256(raw).hexdigest()==ref['sha256'],'data checksum');return raw
    def rows(self,name):return [json.loads(s) for s in self.bytes(name).decode().splitlines() if s]
    def public(self,split):
        require(split in ['train','validation','test'],'split');rows=self.rows('public/'+split+'.jsonl');seen=set()
        for row in rows:
            require(set(row)=={'request_id','image','pixel_sha256','mode'} and row['mode'] in codec.MODES,'public fields')
            require(row['request_id']==digest([row['pixel_sha256'],row['mode']]) and row['request_id'] not in seen,'request identity');seen.add(row['request_id'])
            require(row['image']=='public/images/'+row['pixel_sha256']+'.png' and row['image'] in self.files,'image path')
        return rows
    def groups(self,split):
        require(split in ['train','validation'],'training/validation only');public=self.public(split);refs={r['request_id']:r for r in self.rows('private/'+split+'.jsonl')};groups=[]
        require(len(public)%2==0 and len(refs)==len(public),'paired data')
        for i in range(0,len(public),2):
            pair=public[i:i+2];require([p['mode'] for p in pair]==['READ','CELLS'] and pair[0]['image']==pair[1]['image'],'mode pair')
            answers=[refs[p['request_id']] for p in pair];require(answers[0]['cells']==answers[1]['cells'] and answers[0]['variant']==answers[1]['variant'],'paired truth')
            for p,a in zip(pair,answers):require(codec.answer(a['cells'],p['mode'])==a['answer'],'answer contract')
            groups.append({'public':pair,'cells':answers[0]['cells'],'variant':answers[0]['variant']})
        return groups
    def pixels(self,row):
        with Image.open(io.BytesIO(self.bytes(row['image']))) as im:
            require(im.mode=='L' and im.size==(160,48),'image shape');raw=im.tobytes()
        require(hashlib.sha256(raw).hexdigest()==row['pixel_sha256'],'pixel identity')
        return torch.tensor(list(raw),dtype=torch.float32).reshape(1,48,160)/255
    def batch(self,group,merge,draft=False):
        packs=[codec.pack(group['cells'],r['mode'],merge) for r in group['public']]
        if draft:
            for p in packs:p['ids']=p['ids']+[codec.EOS]
        n=max(len(p['ids']) for p in packs);ids=torch.zeros(2,n,dtype=torch.long);valid=torch.zeros_like(ids,dtype=torch.bool);labels=torch.full_like(ids,-100);supervised=torch.zeros_like(valid)
        for i,p in enumerate(packs):
            length=len(p['ids']);ids[i,:length]=torch.tensor(p['ids']);valid[i,:length]=True
            if draft:supervised[i,p['prompt_length']:length]=True
            else:labels[i,:length]=torch.tensor(p['labels'])
        pixels=self.pixels(group['public'][0]).unsqueeze(0).repeat(2,1,1,1)
        return {'ids':ids,'valid':valid,'labels':labels,'supervised':supervised,'pixels':pixels,'prompt_lengths':[p['prompt_length'] for p in packs]}

class Sampler:
    def __init__(self,groups,arm,seed):
        require(arm in ['ordinary','counterfactual'],'mixture arm');self.arm=arm;self.rng=random.Random(seed);self.buckets={}
        for i,g in enumerate(groups):self.buckets.setdefault(g['variant'],[]).append(i)
        require(set(self.buckets)=={'normal','word-edit','digit-edit','repeat','blank','occluded','no-text'},'complete mixture');self.cursor=0
    def next(self,n):
        result=[];names=['normal','repeat','blank','occluded'] if self.arm=='ordinary' else ['normal','word-edit','digit-edit','repeat','blank','occluded'];weights=[.7,.1,.1,.1] if self.arm=='ordinary' else [.45,.125,.125,.1,.1,.1]
        for _ in range(n):
            kind='no-text' if self.rng.random()<1/16 else self.rng.choices(names,weights=weights,k=1)[0]
            result.append(self.rng.choice(self.buckets[kind]));self.cursor+=1
        return result
    def state(self):return {'arm':self.arm,'cursor':self.cursor,'rng':self.rng.getstate()}
    def restore(self,x):
        require(set(x)=={'arm','cursor','rng'} and x['arm']==self.arm and type(x['cursor']) is int and x['cursor']>=0,'sampler state');self.rng.setstate(x['rng']);self.cursor=x['cursor']
