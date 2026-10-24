"""Hash-checked split views. No renderer, oracle, or combined-truth reader."""
from pathlib import Path
import io,json,random
import numpy as np
from PIL import Image
import torch
from spec import canonical,digest,image_digest
from protocol import encode,decode
from read_audit import Audit
def require(x,message):
    if not x:raise ValueError(message)
class Data:
    def __init__(self,data,views):
        self.data=Path(data).resolve();self.views=Path(views).resolve();self.audit=Audit(self.data,self.views);self._public={};self._truth={}
        with self.audit.scope('metadata',[self.data/'manifest.json',self.views/'manifest.json']):
            base=(self.data/'manifest.json').read_bytes();raw=(self.views/'manifest.json').read_bytes()
        self.base_manifest=json.loads(base);self.manifest=json.loads(raw)
        require(self.base_manifest['schema']=='preserve-edits-data-v1' and self.manifest['schema']=='preserve-edits-views-v1','data/view schema')
        require(self.manifest['source_data_manifest_sha256']==digest(base),'view parent identity')
        self.base_files={r['path']:r for r in self.base_manifest['files']};self.view_files={r['path']:r for r in self.manifest['files']}
        self.identity=digest(canonical({'data':digest(base),'views':digest(raw)}))
    def _bytes(self,root,index,name,role,ids=()):
        require(name in index,'file listed in manifest');p=(root/name).resolve();require(root in p.parents,'contained data path')
        with self.audit.scope(role,[p],ids):raw=p.read_bytes()
        r=index[name];require(len(raw)==r['bytes'] and digest(raw)==r['sha256'],'data file checksum');return raw
    def public(self,role):
        require(role in ['train','val','generate','score'],'data role');split=role if role in ['train','val'] else 'test'
        if role not in self._public:
            rows=[json.loads(x) for x in self._bytes(self.views,self.view_files,'public/'+split+'.jsonl',role).splitlines()];seen=set()
            for r in rows:
                require(r['split']==split and (split=='test' or r['role']=='single'),'role split')
                require(r['tokens']==encode(r['command']) and decode(r['tokens'])==r['command'],'instruction grammar')
                require(r['id']==digest(canonical({'source':r['source_pixel_sha256'],'tokens':r['tokens']})) and r['id'] not in seen,'request identity');seen.add(r['id'])
                require(r['source']=='public/images/'+r['source_pixel_sha256']+'.png' and r['source'] in self.base_files,'source path')
            self._public[role]={r['id']:r for r in rows}
        return list(self._public[role].values())
    def truths(self,role):
        require(role in ['train','val','score'],'truth role');split='test' if role=='score' else role
        if role not in self._truth:
            rows=[json.loads(x) for x in self._bytes(self.views,self.view_files,'private/'+split+'.jsonl',role).splitlines()];pub={r['id']:r for r in self.public(role)}
            require(len(rows)==len(pub) and {r['id'] for r in rows}==set(pub),'truth coverage')
            for r in rows:require(r['split']==split and r['target']=='private/targets/'+r['target_pixel_sha256']+'.png' and r['target'] in self.base_files,'truth split/path')
            self._truth[role]={r['id']:r for r in rows}
        return self._truth[role]
    def _valid_row(self,row,role):
        self.public(role);require(row['id'] in self._public[role] and row==self._public[role][row['id']],'unaltered request for role')
    def _image(self,name,pixel_sha,png_sha,role,rid):
        raw=self._bytes(self.data,self.base_files,name,role,[rid]);require(digest(raw)==png_sha,'request PNG hash')
        with Image.open(io.BytesIO(raw)) as im:require(im.mode=='RGB' and im.size==(64,64),'RGB64 image');a=np.array(im)
        require(image_digest(a.tobytes())==pixel_sha,'pixel identity');return a
    def source_array(self,row,role):
        self._valid_row(row,role);return self._image(row['source'],row['source_pixel_sha256'],row['source_png_sha256'],role,row['id'])
    def target_array(self,row,role):
        self._valid_row(row,role);g=self.truths(role)[row['id']];return self._image(g['target'],g['target_pixel_sha256'],g['target_png_sha256'],role,row['id'])
    def batch(self,rows,role):
        require(role in ['train','val'] and rows,'nonempty supervised batch')
        source=torch.stack([torch.from_numpy(self.source_array(r,role).copy()).permute(2,0,1).float()/127.5-1 for r in rows])
        target=torch.stack([torch.from_numpy(self.target_array(r,role).copy()).permute(2,0,1).float()/127.5-1 for r in rows])
        return {'source':source,'target':target,'tokens':torch.tensor([r['tokens'] for r in rows],dtype=torch.long),'ids':[r['id'] for r in rows]}
class Sampler:
    def __init__(self,ids,seed):self.ids=list(ids);self.rng=random.Random(seed);self.order=list(range(len(ids)));self.rng.shuffle(self.order);self.position=0;self.epoch=0;self.drawn=0
    def next(self,n):
        require(type(n) is int and n>=0 and self.ids,'sample count');out=[]
        for _ in range(n):
            if self.position==len(self.ids):self.epoch+=1;self.rng.shuffle(self.order);self.position=0
            out.append(self.ids[self.order[self.position]]);self.position+=1;self.drawn+=1
        return out
    def state(self):return {'order':list(self.order),'position':self.position,'epoch':self.epoch,'drawn':self.drawn,'rng':self.rng.getstate()}
    def restore(self,state):
        require(type(state) is dict and set(state)=={'order','position','epoch','drawn','rng'},'sampler fields')
        require(type(state['order']) is list and all(type(x) is int for x in state['order']) and sorted(state['order'])==list(range(len(self.ids))),'sampler permutation')
        require(all(type(state[k]) is int and state[k]>=0 for k in ['position','epoch','drawn']) and state['position']<=len(self.ids) and state['drawn']==state['epoch']*len(self.ids)+state['position'],'sampler cursor')
        self.rng.setstate(state['rng']);self.order=list(state['order']);self.position=state['position'];self.epoch=state['epoch'];self.drawn=state['drawn']
