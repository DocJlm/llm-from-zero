"""Original paired-marker materials and finite scorers. No model, weights, network, or GPU."""
from pathlib import Path
from collections import deque
from datetime import datetime,timezone
import hashlib
import json
import math
import shutil
import traceback
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SPEC=HERE/'b-inputs-v1.json'

def identity(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

def enumerate_cases(spec):
    cases=[]
    for o in range(4):
        for s in range(2):
            for c in range(2):
                for g in range(2):
                    cid=8*o+4*s+2*c+g
                    hold=s==o%2 and c==(g^(o//2))
                    for j in range(4):
                        for r in range(2):
                            for w in range(2):
                                vid=4*j+2*r+w
                                split='combination_holdout' if hold else ('dev' if (j+2*r+w)%4==0 else 'train')
                                cases.append({'id':f'c{cid:02d}-v{vid:02d}','condition_id':cid,'condition':[o,s,c,g],
                                              'variant_id':vid,'jitter_index':j,'radius_index':r,'brush_index':w,'split':split})
    return cases

def centerline(a,b):
    x,y=a;xe,ye=b;dx=abs(xe-x);dy=-abs(ye-y);sx=1 if x<xe else -1;sy=1 if y<ye else -1
    error=dx+dy;points=[]
    while True:
        points.append((x,y))
        if x==xe and y==ye:return points
        twice=2*error
        if twice>=dy:error+=dy;x+=sx
        if twice<=dx:error+=dx;y+=sy

def render(spec,case,erase_a=False):
    o,s,c,g=case['condition'];dx,dy=spec['jitter_xy'][case['jitter_index']]
    anchors=[(a[0]+dx,a[1]+dy) for a in spec['orientations'][o]['anchors_xy']]
    radius=spec['marker_radii'][case['radius_index']];brush=spec['line_brush_radii'][case['brush_index']]
    mid=((anchors[0][0]+anchors[1][0])//2,(anchors[0][1]+anchors[1][1])//2)
    line=np.zeros((32,32),dtype=bool)
    for x,y in centerline(*anchors):
        for v in range(-brush,brush+1):
            for u in range(-brush,brush+1):
                xx,yy=x+u,y+v
                assert 0<=xx<32 and 0<=yy<32
                if not (g==1 and max(abs(xx-mid[0]),abs(yy-mid[1]))<=2):line[yy,xx]=True
    pixels=np.empty((32,32,3),dtype=np.uint8);pixels[:]=spec['image']['background']
    pixels[line]=spec['palette']['connector']
    masks=[]
    colors=['red','blue'] if c==0 else ['blue','red']
    for (x,y),color in zip(anchors,colors):
        mask=np.zeros((32,32),dtype=bool)
        for v in range(-radius,radius+1):
            for u in range(-radius,radius+1):
                if s==1 or u*u+v*v<=radius*radius:
                    xx,yy=x+u,y+v;assert 0<=xx<32 and 0<=yy<32
                    mask[yy,xx]=True
        masks.append(mask);pixels[mask]=spec['palette'][color]
    if erase_a:pixels[masks[0]]=spec['image']['background']
    return pixels,masks

def components(mask):
    seen=np.zeros(mask.shape,dtype=bool);count=0
    for y,x in zip(*np.where(mask)):
        if seen[y,x]:continue
        count+=1;seen[y,x]=True;q=deque([(int(y),int(x))])
        while q:
            yy,xx=q.popleft()
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    if dx==dy==0:continue
                    y2,x2=yy+dy,xx+dx
                    if 0<=y2<32 and 0<=x2<32 and mask[y2,x2] and not seen[y2,x2]:
                        seen[y2,x2]=True;q.append((y2,x2))
    return count

def pairwise_min_raw(rows):
    a=rows.astype(np.float64).reshape(len(rows),-1)
    squared=(a*a).sum(1)
    distances=squared[:,None]+squared[None,:]-2*a@a.T
    # All operands/sums are exactly representable integers at this small scale.
    assert np.all(distances>=0) and np.all(distances==np.rint(distances))
    np.fill_diagonal(distances,np.inf)
    i,j=np.unravel_index(np.argmin(distances),distances.shape)
    d2=float(distances[i,j]);assert d2>0
    return math.sqrt(d2/(a.shape[1]*255**2)),[int(i),int(j)],int(d2)

class Scorer:
    def __init__(self,spec,library,cases):
        self.spec=spec;self.library=library;self.cases=cases
        self.flat=library.astype(np.float64).reshape(len(library),-1)/255
        self.norms=(self.flat*self.flat).sum(1)
        self.delta,self.min_pair,self.min_squared=pairwise_min_raw(library)
        self.radius=self.delta/4
        self.endpoint=[]
        for o in range(4):
            mask=np.zeros((32,32),dtype=bool)
            for x,y in spec['orientations'][o]['anchors_xy']:mask[y-4:y+5,x-4:x+5]=True
            assert int(mask.sum())==162
            projections={}
            for idx,case in enumerate(cases):
                if case['condition'][0]!=o:continue
                data=library[idx][mask].tobytes()
                projections.setdefault(data,[]).append(idx)
            values=np.stack([np.frombuffer(k,dtype=np.uint8).reshape(162,3) for k in projections])
            groups=list(projections.values())
            for group in groups:
                semantic={(cases[idx]['condition'][1],cases[idx]['condition'][2]) for idx in group}
                assert len(semantic)==1
            delta,pair,d2=pairwise_min_raw(values)
            flat=values.astype(np.float64).reshape(len(values),-1)/255
            self.endpoint.append({'mask':mask,'flat':flat,'norms':(flat*flat).sum(1),'groups':groups,
                                  'delta':delta,'radius':delta/4,'min_pair':pair,'min_squared':d2})

    @staticmethod
    def nearest(flat,norms,x,radius):
        d=np.sqrt(np.maximum(0,norms+float(x@x)-2*(flat@x))/x.size)
        i=int(np.argmin(d));tie=int(np.count_nonzero(np.abs(d-d[i])<=1e-12))>1
        return i,float(d[i]),not tie and float(d[i])<=radius,d

    def score(self,image,condition):
        invalid={'valid_input':False,'template_valid':False,'full_condition_success':False,
                 'endpoint_success':False,'relation_diagnostic':False,'global_rmse':None,
                 'requested_condition_rmse':None,'endpoint_rmse':None,'matched_mode':None,'components':None}
        if not isinstance(condition,(list,tuple)) or len(condition)!=4 or any(type(v) is not int or not 0<=v<n for v,n in zip(condition,[4,2,2,2])):
            return dict(invalid,reason='invalid_condition')
        try:a=np.asarray(image,dtype=np.float64)
        except (ValueError,TypeError):return dict(invalid,reason='invalid_numeric_input')
        if a.shape!=(32,32,3):return dict(invalid,reason='invalid_shape')
        if not np.isfinite(a).all():return dict(invalid,reason='nonfinite')
        if (a<0).any() or (a>1).any():return dict(invalid,reason='outside_0_1')
        idx,dist,accepted,all_dist=self.nearest(self.flat,self.norms,a.reshape(-1),self.radius)
        requested=[i for i,c in enumerate(self.cases) if c['condition']==list(condition)]
        ep=self.endpoint[condition[0]]
        ei,ed,ea,_=self.nearest(ep['flat'],ep['norms'],a[ep['mask']].reshape(-1),ep['radius'])
        representative=self.cases[ep['groups'][ei][0]]
        endpoint_ok=ea and representative['condition'][1:3]==list(condition[1:3])
        background=np.array(self.spec['image']['background'],dtype=np.float64)/255
        count=components(np.max(np.abs(a-background),axis=2)>.25)
        return {'valid_input':True,'template_valid':accepted,
                'full_condition_success':accepted and self.cases[idx]['condition']==list(condition),
                'endpoint_success':bool(endpoint_ok),'relation_diagnostic':bool(ea and count==(1 if condition[3]==0 else 2)),
                'global_rmse':dist,'requested_condition_rmse':float(np.min(all_dist[requested])),
                'endpoint_rmse':ed,'matched_mode':self.cases[idx]['id'] if accepted else None,
                'endpoint_equivalent_modes':[self.cases[k]['id'] for k in ep['groups'][ei]] if ea else [],
                'components':count,'reason':None}

def draw_contact(path,images,cases,title,columns=4):
    from PIL import Image,ImageDraw,ImageFont
    font_path=Path('C:/Windows/Fonts/consola.ttf')
    font=ImageFont.truetype(str(font_path),12) if font_path.exists() else ImageFont.load_default()
    tile_w,tile_h,header=192,172,40
    canvas=Image.new('RGB',(tile_w*columns,header+tile_h*math.ceil(len(images)/columns)),(245,245,245))
    draw=ImageDraw.Draw(canvas);draw.text((12,12),title,fill=(20,20,20),font=font)
    for i,(im,case) in enumerate(zip(images,cases)):
        x=(i%columns)*tile_w;y=header+(i//columns)*tile_h
        canvas.paste(Image.fromarray(im).resize((128,128),Image.Resampling.NEAREST),(x+32,y))
        o,s,c,g=case['condition'];short=['H','V','D+','D-'][o]
        line=f'{short} {"disk" if s==0 else "square"} {"R>B" if c==0 else "B>R"} {"link" if g==0 else "gap"}'
        draw.text((x+10,y+132),line,fill=(20,20,20),font=font)
        draw.text((x+10,y+147),case.get('display',f'{case["id"]} {case["split"]}'),fill=(60,60,60),font=font)
    canvas.save(path,format='PNG')

def main():
    spec=json.loads(SPEC.read_text(encoding='utf-8'))
    out=HERE/'results/materials-first-v1';assert not out.exists(),'Preserve existing material evidence'
    out.mkdir(parents=True)
    report={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'original templates and scorer checks only',
            'sources':[],'checks':[],'model_runs':0,'training_updates':0,'gpu_used':False,'passed':False}
    for name in ['b-inputs-v1.json','B_INPUTS_V1.md','b_materials.py']:
        p=HERE/name;report['sources'].append(identity(p));shutil.copyfile(p,out/('source-'+name))
    def checkpoint():
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def record(name,result):
        report['checks'].append({'name':name,'passed':True,'result':result});checkpoint()
        print(json.dumps({'check':name,'passed':True},ensure_ascii=False),flush=True)
    try:
        cases=enumerate_cases(spec);renders=[render(spec,c) for c in cases];library=np.stack([r[0] for r in renders])
        assert library.shape==(512,32,32,3) and library.dtype==np.uint8
        assert len({hashlib.sha256(a.tobytes()).hexdigest() for a in library})==512
        split_counts={k:sum(c['split']==k for c in cases) for k in ['train','dev','combination_holdout']}
        assert split_counts=={'train':288,'dev':96,'combination_holdout':128}
        bycond={k:[c for c in cases if c['condition_id']==k] for k in range(32)}
        assert all(len(v)==16 for v in bycond.values())
        train_conditions={c['condition_id'] for c in cases if c['split']=='train'}
        hold_conditions={c['condition_id'] for c in cases if c['split']=='combination_holdout'}
        assert len(train_conditions)==24 and len(hold_conditions)==8 and not train_conditions&hold_conditions
        for k in range(4):assert {c['condition'][k] for c in cases if c['split']=='train'}==set(range([4,2,2,2][k]))
        record('unique_materials_and_fixed_factor_split',{'images':512,'counts':split_counts,'seen_conditions':24,'holdout_conditions':sorted(hold_conditions)})

        palette={tuple(v) for v in [spec['image']['background'],*spec['palette'].values()]}
        cc=[]
        for case,(im,masks) in zip(cases,renders):
            assert {tuple(v) for v in np.unique(im.reshape(-1,3),axis=0)}==palette
            expected=([13,29] if case['condition'][1]==0 else [25,49])[case['radius_index']]
            assert [int(m.sum()) for m in masks]==[expected,expected]
            foreground=np.any(im!=np.array(spec['image']['background']),axis=2)
            count=components(foreground);assert count==(1 if case['condition'][3]==0 else 2)
            cc.append(count)
        record('palette_marker_areas_and_independent_connectivity',{'checked_images':512,'linked':cc.count(1),'gap':cc.count(2)})

        scorer=Scorer(spec,library,cases)
        assert all(len(ep['groups'])==64 and all(len(g)==2 for g in ep['groups']) for ep in scorer.endpoint)
        record('global_separation_and_endpoint_equivalence',
               {'minimum_global_rmse':scorer.delta,'radius':scorer.radius,'minimum_pair':[cases[i]['id'] for i in scorer.min_pair],
                'minimum_raw_squared_distance':scorer.min_squared,
                'endpoint_unique_projections':[len(ep['groups']) for ep in scorer.endpoint],
                'endpoint_min_rmse':[ep['delta'] for ep in scorer.endpoint]})

        good=[]
        for case,im in zip(cases,library):
            score=scorer.score(im.astype(np.float64)/255,case['condition'])
            assert all(score[k] for k in ['valid_input','template_valid','full_condition_success','endpoint_success','relation_diagnostic']),case['id']
            assert score['matched_mode']==case['id'];good.append(score['global_rmse'])
        record('all512_self_matches_and_condition_diagnostics',{'checked':512,'max_self_rmse':max(good)})

        # All conditions/variants are checked; these are renderer counterexamples, not model outputs.
        for mode in ['relation','color','erase_A']:
            for case in cases:
                changed=dict(case,condition=list(case['condition']))
                if mode=='relation':changed['condition'][3]^=1
                elif mode=='color':changed['condition'][2]^=1
                im=render(spec,changed,erase_a=mode=='erase_A')[0]
                score=scorer.score(im.astype(np.float64)/255,case['condition'])
                assert not score['full_condition_success'],(mode,case['id'])
                if mode=='relation':assert score['template_valid'] and score['endpoint_success'] and not score['relation_diagnostic']
                if mode=='color':assert score['template_valid'] and not score['endpoint_success'] and score['relation_diagnostic']
                if mode=='erase_A':assert not score['template_valid'] and not score['endpoint_success'] and not score['relation_diagnostic']
            record('negative_control_'+mode,{'checked':512,'full_condition_success':0})

        # One offset has distance radius/2, another 2*radius; triangle inequality prevents another template accepting the latter.
        for factor,expected in [(.5,True),(2,False)]:
            for case,im in zip(cases,library):
                a=im.astype(np.float64)/255+factor*scorer.radius
                assert a.max()<1
                score=scorer.score(a,case['condition'])
                assert score['template_valid']==expected,(case['id'],factor,score)
            record('uniform_offset_'+str(factor),{'checked':512,'accepted':512 if expected else 0})

        base=library[0].astype(np.float64)/255
        bad_nan=base.copy();bad_nan[0,0,0]=np.nan
        bad_high=base.copy();bad_high[0,0,0]=1.01
        bad_low=base.copy();bad_low[0,0,0]=-.01
        bads=[(base[:,:,0],cases[0]['condition'],'invalid_shape'),(bad_nan,cases[0]['condition'],'nonfinite'),
              (bad_high,cases[0]['condition'],'outside_0_1'),(bad_low,cases[0]['condition'],'outside_0_1'),
              (base,[4,0,0,0],'invalid_condition'),(base,[True,0,0,0],'invalid_condition')]
        for a,c,reason in bads:
            score=scorer.score(a,c);assert not score['valid_input'] and score['reason']==reason and score['global_rmse'] is None
        record('invalid_inputs_retain_failure_and_null_distance',{'rejections':len(bads)})

        exported=[]
        for split in ['train','dev','combination_holdout','evaluation-library']:
            indices=[i for i,c in enumerate(cases) if split=='evaluation-library' or c['split']==split]
            array=library[indices]
            np.save(out/(split+'.npy'),array,allow_pickle=False)
            rows=[]
            for j,i in enumerate(indices):
                row=dict(cases[i],row=j,pixel_sha256=hashlib.sha256(library[i].tobytes()).hexdigest())
                rows.append(json.dumps(row,ensure_ascii=False,separators=(',',':')))
            (out/(split+'.jsonl')).write_text('\n'.join(rows)+'\n',encoding='utf-8')
            assert np.array_equal(np.load(out/(split+'.npy'),allow_pickle=False),array)
            exported.extend([identity(out/(split+'.npy')),identity(out/(split+'.jsonl'))])
        contract={'input_version':spec['version'],'global_min_rmse':scorer.delta,'global_radius':scorer.radius,
                  'tie_tolerance':1e-12,'source':identity(HERE/'b_materials.py'),
                  'endpoint':[{'orientation':i,'projection_count':len(ep['groups']),'minimum_rmse':ep['delta'],'radius':ep['radius'],
                               'equivalence_groups':[[cases[k]['id'] for k in g] for g in ep['groups']]} for i,ep in enumerate(scorer.endpoint)]}
        (out/'scorer-contract.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        representatives=[next(i for i,c in enumerate(cases) if c['condition_id']==cid and c['split']!='dev') for cid in range(32)]
        draw_contact(out/'contact.png',library[representatives],[cases[i] for i in representatives],'32 CONDITIONS - ORIGINAL INPUTS, NOT MODEL OUTPUTS')
        selected=[i for i,c in enumerate(cases) if c['condition_id']==23]
        display_cases=[dict(cases[i],display=f'j{cases[i]["jitter_index"]} radius{spec["marker_radii"][cases[i]["radius_index"]]} brush{spec["line_brush_radii"][cases[i]["brush_index"]]} {cases[i]["split"]}') for i in selected]
        draw_contact(out/'variants.png',library[selected],display_cases,'ONE CONDITION - 16 DECLARED VARIANTS')
        original=next(c for c in cases if c['condition']==[2,1,0,0] and c['variant_id']==0)
        controls=[original,dict(original,condition=[2,1,0,1]),dict(original,condition=[2,1,1,0]),original]
        pictures=[render(spec,c,erase_a=i==3)[0] for i,c in enumerate(controls)]
        display=[dict(c,display=v) for c,v in zip(controls,['requested baseline','relation flipped','colors swapped','endpoint A erased'])]
        draw_contact(out/'controls.png',pictures,display,'CONTROL MATERIALS - SAME REQUEST AS FIRST CELL')
        report['artifacts']=exported+[identity(out/n) for n in ['scorer-contract.json','contact.png','variants.png','controls.png']]
        record('saved_arrays_and_metadata_roundtrip',{'files':8,'total_rows_across_splits':512,'evaluation_rows':512})
        report['passed']=True
    except Exception as exc:
        report['failure']={'error':repr(exc),'traceback':traceback.format_exc()}
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat();checkpoint()
    print(json.dumps({'passed':report['passed'],'checks':len(report['checks']),'out':out.relative_to(ROOT).as_posix()},ensure_ascii=False),flush=True)
    if not report['passed']:raise SystemExit(1)

if __name__=='__main__':main()
