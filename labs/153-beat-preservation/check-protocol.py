"""Filesystem counterexamples, including rehashed but semantically invalid views."""
from pathlib import Path
import argparse,shutil,copy
from protocol import *
from views import View

def verify(groot,eroot,output):
    out=new_dir(output);checks=[]
    def check(name,yes,error=None):checks.append({'name':name,'passed':bool(yes),'error':error});assert yes,name
    g=View(groot);e=View(eroot)
    for v in [g,e]:
        for rid in v.cases:
            row=v.load(rid);check(f'valid request {rid}',set(row)=={'tokens','frames','audio','video_mask','audio_mask'} and np.isfinite(row['frames']).all() and np.isfinite(row['audio']).all())
    def fixture(name,source,mutate,load=False):
        dest=out/'fixtures'/name;shutil.copytree(source,dest)
        m=parse_json((dest/'manifest.json').read_bytes());rows=jsonl_read((dest/'requests.jsonl').read_bytes())
        mutate(dest,m,rows)
        # All fixtures normally recompute every declared file hash and the root identity.
        for path,spec in m['files'].items():
            p=path_in(dest,path)
            if p.exists():spec.update(sha256=sha(p.read_bytes()),bytes=p.stat().st_size)
        m.pop('identity');m['identity']=sha(canonical(m));(dest/'manifest.json').write_bytes(canonical(m))
        try:
            v=View(dest)
            if load:v.load(next(iter(v.cases)))
        except (ProtocolError,OSError,ValueError,KeyError) as exc:check(name,True,type(exc).__name__+': '+str(exc))
        else:check(name,False)
    def edit_rows(fn):
        def mutate(p,m,rows):fn(rows,m);(p/'requests.jsonl').write_bytes(jsonl_bytes(rows))
        return mutate
    fixture('bool-ID',groot,edit_rows(lambda r,m:r[0].update(request_id=True)))
    fixture('mixed-split',groot,edit_rows(lambda r,m:r[0].update(split='train')))
    fixture('duplicate-ID',groot,edit_rows(lambda r,m:(r.append(copy.deepcopy(r[0])),m.update(requests=len(r)))))
    fixture('empty-requests',groot,edit_rows(lambda r,m:(r.clear(),m.update(requests=0))))
    fixture('target-field',groot,edit_rows(lambda r,m:r[0].update(target='target.npy')))
    fixture('E-hidden-class',eroot,edit_rows(lambda r,m:r[0]['tokens'].__setitem__(1,'T0_A12')))
    fixture('G-no-amplitude',groot,edit_rows(lambda r,m:r[0]['tokens'].__setitem__(1,'T0')))
    fixture('legal-token-wrong-ID',groot,edit_rows(lambda r,m:r[0]['tokens'].__setitem__(1,'T0_A20')))
    fixture('E-wrong-ordinal',eroot,edit_rows(lambda r,m:r[0]['tokens'].__setitem__(5,'N2')))
    fixture('path-traversal',groot,edit_rows(lambda r,m:r[0]['inputs'].update(video='../truth.json')),load=True)
    def add_target(p,m,rows):
        target='hidden/target.npy';write_bytes(path_in(p,target),controls_bytes(np.zeros((200,4),dtype=np.float32)));m['files'][target]={'role':'target'}
    fixture('unreferenced-target-file',groot,add_target)
    def bad_png(p,m,rows):
        frame=next(k for k,v in m['files'].items() if v['role']=='frame');path_in(p,frame).write_bytes(b'bad png')
        # Update the clip's embedded reference too, so corruption reaches the image decoder.
        for name,spec in m['files'].items():
            if spec['role']=='video':
                clip=parse_json(path_in(p,name).read_bytes())
                for ref in clip['frames']:
                    if ref['path']==frame:ref['sha256']=sha(b'bad png')
                path_in(p,name).write_bytes(canonical(clip))
    fixture('rehashed-invalid-PNG',groot,bad_png,load=True)
    def bad_wav(p,m,rows):path_in(p,rows[0]['inputs']['audio']).write_bytes(b'bad wav')
    fixture('rehashed-invalid-WAV',eroot,bad_wav,load=True)
    def negative_duration(p,m,rows):rows[0]['seconds']=-4;(p/'requests.jsonl').write_bytes(jsonl_bytes(rows))
    fixture('negative-duration',groot,negative_duration)
    for name in ['../x','C:/Windows/x','inputs\\x']:
        try:path_in(out,name)
        except ProtocolError:check('unsafe path '+name,True)
        else:check('unsafe path '+name,False)
    for v in [g,e]:
        try:v.load(next(iter(v.cases)),with_target=True)
        except ProtocolError:check(v.family+' target read rejected',True)
        else:check(v.family+' target read rejected',False)
    result={'passed':True,'checks':checks,'check_count':len(checks),'valid_requests_loaded':len(g.cases)+len(e.cases),'rehashed_fixture_count':14,'model_forward':0,'scope':'strict views and fixed public catalog, not a general security sandbox','original_views_unchanged':True};write_json(out/'results.json',result);print(json.dumps({k:result[k] for k in ['passed','check_count','valid_requests_loaded','rehashed_fixture_count']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--G',required=True);p.add_argument('--E',required=True);p.add_argument('--output',required=True);a=p.parse_args();verify(a.G,a.E,a.output)
