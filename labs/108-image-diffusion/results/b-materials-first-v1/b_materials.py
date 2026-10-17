"""Build bounded original B materials; never import torch or train/sample a model."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import math
import platform
import sys
import traceback
import numpy as np
from PIL import Image, ImageDraw, __version__ as pillow_version

HERE = Path(__file__).resolve().parent

def digest(p):
    b = p.read_bytes()
    return {'name':p.name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

def write_json(path, obj):
    with path.open('x', encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')

def variables(task):
    rows = []
    def var(name,shape,group):
        rows.append({'name':name,'shape':shape,'parameters':math.prod(shape),'group':group})
    def linear(name,ci,co,group):
        var(name+'.weight',[co,ci],group);var(name+'.bias',[co],group)
    def conv(name,ci,co,k,group):
        var(name+'.weight',[co,ci,k,k],group);var(name+'.bias',[co],group)
    def gn(name,c,group):
        var(name+'.weight',[c],group);var(name+'.bias',[c],group)
    def res(name,ci,co):
        gn(name+'.norm1',ci,name);conv(name+'.conv1',ci,co,3,name)
        linear(name+'.time',64,co,name);gn(name+'.norm2',co,name)
        conv(name+'.conv2',co,co,3,name)
        if ci!=co:conv(name+'.shortcut',ci,co,1,name)
    if task=='B1':
        linear('time.fc1',32,128,'time');linear('time.fc2',128,128,'time')
        linear('state.fc1',130,128,'state');linear('state.fc2',128,128,'state')
        linear('state.out',128,2,'state')
    else:
        linear('time.fc1',32,64,'time');linear('time.fc2',64,64,'time')
        conv('stem',1,16,3,'stem');res('down',16,16)
        conv('downsample',16,32,3,'downsample');res('mid',32,32)
        conv('upsample',32,16,3,'upsample');res('up',32,16)
        gn('out.norm',16,'output');conv('out.conv',16,1,3,'output')
    return rows

def classify(images, masks):
    # This is a fixed 16x16 authored-template evaluator, not a learned classifier.
    x = np.asarray(images,dtype=np.float64).reshape(-1,256)
    if not np.isfinite(x).all():raise ValueError('controls must be finite')
    m = masks.reshape(30,256).astype(np.float64)
    amplitude = x @ m.T / 32
    # SSE = sum(x+1)^2 - 2(a+1)sum_fg(x+1) + 32(a+1)^2.
    # Direct differences are used instead to avoid cancellation for perfect controls.
    rmse = np.empty((len(x),30))
    for j in range(30):
        template = -1 + (amplitude[:,j,None]+1)*m[j]
        rmse[:,j] = np.sqrt(np.mean((x-template)**2,axis=1))
    order = np.argsort(rmse,axis=1,kind='stable')
    best = order[:,0]; row = np.arange(len(x))
    error = rmse[row,best]; margin = rmse[row,order[:,1]]-error
    amp = amplitude[row,best]
    valid = (error<=.10)&(amp>=.45)&(amp<=1.05)&(margin>=.02)
    return {'mode':best,'amplitude':amp,'rmse':error,'margin':margin,'valid':valid}

def oracle(x,a,centers):
    c = a*.01+1-a
    delta = x[None,:]-math.sqrt(a)*centers
    logw = -(delta**2).sum(axis=1)/(2*c)
    w = np.exp(logw-logw.max()); w /= w.sum()
    eps = math.sqrt(1-a)/c*(x-math.sqrt(a)*(w[:,None]*centers).sum(axis=0))
    posterior_x0 = (w[:,None]*(centers+math.sqrt(a)*.01/c*delta)).sum(axis=0)
    via_x0 = (x-math.sqrt(a)*posterior_x0)/math.sqrt(1-a)
    return eps,via_x0

def log_density(x,a,centers):
    c = a*.01+1-a
    vals = -((x[None,:]-math.sqrt(a)*centers)**2).sum(axis=1)/(2*c)
    peak = vals.max()
    return float(peak+np.log(np.exp(vals-peak).sum())-math.log(8)-math.log(2*math.pi*c))

def build(out, design, plan):
    checks = []
    def check(name,passed,**evidence):
        checks.append({'name':name,'passed':bool(passed),**evidence})
    # Copy the exact pre-execution sources, not regenerated approximations.
    for name in ['B_SPEC_V1.md','b-design-v1.json','b-plan-v1.json','b_materials.py']:
        (out/name).write_bytes((HERE/name).read_bytes())
    centers = np.array(design['B1']['centers'],dtype='<f8')
    b1 = {}; pixel_hashes = set(); split_hashes = {}
    for split,(n,seed) in design['B1']['splits'].items():
        noise = np.random.Generator(np.random.PCG64(seed)).standard_normal((8,n,2))
        points = (centers[:,None,:]+.1*noise).reshape(-1,2).astype('<f8')
        labels = np.repeat(np.arange(8,dtype='<i8'),n)
        np.save(out/f'b1-{split}.npy',points,allow_pickle=False)
        np.save(out/f'b1-{split}-labels.npy',labels,allow_pickle=False)
        hashes = {hashlib.sha256(row.tobytes()).hexdigest() for row in points}
        split_hashes[split]=hashes
        distance = np.sqrt(((points[:,None,:]-centers[None,:,:])**2).sum(axis=2))
        nearest = distance.argmin(axis=1); valid = distance.min(axis=1)<=.35
        counts = np.bincount(np.where(valid,nearest,8),minlength=9)
        b1[split]={'shape':list(points.shape),'seed':seed,'per_component':np.bincount(labels).tolist(),
                   'mean':points.mean(axis=0).tolist(),'sample_covariance':np.cov(points,rowvar=False).tolist(),
                   'structural_counts_8_modes_and_invalid':counts.tolist(),
                   'validity':float(valid.mean()),'unique_rows':len(hashes)}
        check('B1-'+split+'-finite-balanced-unique',np.isfinite(points).all() and len(hashes)==8*n
              and np.array_equal(np.bincount(labels),np.full(8,n)))
    check('B1-no-cross-split-identical-row',sum(map(len,split_hashes.values()))==len(set.union(*split_hashes.values())))
    popmean = centers.mean(axis=0); popcov = centers.T@centers/8+.01*np.eye(2)
    check('B1-population-moments',np.allclose(popmean,[0,0],atol=0) and np.allclose(popcov,[[.76,0],[0,.76]],atol=1e-15),
          mean=popmean.tolist(),covariance=popcov.tolist())
    masks = np.zeros((30,16,16),dtype=bool)
    for mode in range(30):
        if mode<15:masks[mode,mode:mode+2,:]=True
        else:masks[mode,:,mode-15:mode-13]=True
    store = {s:[] for s in ['train','dev','test']}; records={s:[] for s in store}
    for mode in range(30):
        for r in range(48):
            amplitude = .5+(r+.5)/96
            split = next(s for s,rem in design['B2']['split_remainders'].items() if r%6 in rem)
            arr = np.where(masks[mode],amplitude,-1).astype('<f4')[None,:,:]
            sha = hashlib.sha256(arr.tobytes()).hexdigest();pixel_hashes.add(sha)
            row = len(store[split]);store[split].append(arr)
            records[split].append({'id':f'B2/{split}/{row:04d}','row':row,'mode':mode,
                                   'orientation':'horizontal' if mode<15 else 'vertical','start':mode%15,
                                   'contrast_index':r,'amplitude':amplitude,'pixel_sha256':sha})
    b2={}
    for split,images in store.items():
        arr = np.stack(images);np.save(out/f'b2-{split}.npy',arr,allow_pickle=False)
        with (out/f'b2-{split}-rows.jsonl').open('x',encoding='utf-8') as f:
            for r in records[split]:f.write(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n')
        truth=np.array([r['mode'] for r in records[split]])
        pred=classify(arr,masks)
        expected={'train':960,'dev':240,'test':240}[split]
        counts=np.bincount(truth,minlength=30)
        check('B2-'+split+'-shape-balanced',list(arr.shape)==[expected,1,16,16] and np.all(counts==expected//30))
        check('B2-'+split+'-all-controls-correct',np.array_equal(pred['mode'],truth) and pred['valid'].all(),
              samples=len(arr),max_rmse=float(pred['rmse'].max()),minimum_margin=float(pred['margin'].min()))
        b2[split]={'shape':list(arr.shape),'mode_counts':counts.tolist(),
                   'mean_squared_length':float(np.mean(np.sum(arr.astype(np.float64)**2,axis=(1,2,3)))),
                   'minimum_positive_margin':float(pred['margin'].min())}
    check('B2-1440-distinct-pixels',len(pixel_hashes)==1440,distinct_pixels=len(pixel_hashes))
    checker = np.where(np.indices((16,16)).sum(axis=0)%2,1.,-1.)
    patch=np.full((16,16),-1.);patch[7:9,7:9]=.75
    negative=np.stack([np.full((16,16),-1.),np.ones((16,16)),checker,patch])
    pred=classify(negative,masks)
    negatives=[{'name':name,**{key:float(pred[key][i]) for key in ['amplitude','rmse','margin']},
                'best_mode':int(pred['mode'][i]),'valid':bool(pred['valid'][i])}
               for i,name in enumerate(['black','white','checkerboard','central_2x2'])]
    check('B2-four-negative-controls',not pred['valid'].any(),controls=negatives)
    # Original-data chart, not a model-generated image. Labels outside source pixels.
    sheet=Image.new('RGB',(1020,222),'#f3f3f3');draw=ImageDraw.Draw(sheet)
    draw.text((10,6),'ORIGINAL INPUTS | r=25 | a=0.765625 | H then V | start 0..14',fill='black')
    for mode in range(30):
        arr=np.where(masks[mode],.765625,-1.)
        pixels=np.rint(255*(arr+1)/2).astype(np.uint8)
        im=Image.fromarray(pixels).resize((64,64),resample=Image.Resampling.NEAREST)
        x=10+(mode%15)*67;y=32+(mode//15)*94
        sheet.paste(im,(x,y));draw.text((x,y+67),f'{"H" if mode<15 else "V"}{mode%15:02d}',fill='black')
    sheet.save(out/'b2-original-contact.png')
    beta=np.linspace(.0001,.06,256,dtype=np.float64)
    abar=np.concatenate([np.ones(1),np.cumprod(1-beta)])
    schedule={'beta':beta.tolist(),'abar_including_clean':abar.tolist(),'times':{}}
    for sampler,steps in design['samplers'].items():
        times=list(range(1,257)) if sampler=='ddpm256' else [1+i*255//(steps-1) for i in range(steps)]
        schedule['times'][sampler]={'ascending':times,'descending_with_clean_endpoint':times[::-1]+[0]}
        check(sampler+'-exact-times',len(times)==steps and len(set(times))==steps and times[0]==1 and times[-1]==256)
    a=float(abar[-1]);kl=lambda d,sq: .5*(a*sq+d*(-a-math.log1p(-a)))
    schedule['terminal']={'abar':a,'B1_population_average_conditional_prior_KL':kl(2,1.52),
                          'B2_train_average_conditional_prior_KL':kl(256,b2['train']['mean_squared_length'])}
    check('schedule-positive-monotone-terminal',np.all((beta>0)&(beta<1)) and np.all(np.diff(abar)<0)
          and a<.001,**schedule['terminal'])
    write_json(out/'schedule.json',schedule)
    layouts={}
    expected_groups={'B1':{'time':20736,'state':33538},
                     'B2':{'time':6272,'stem':160,'down':5744,'downsample':4640,'mid':20704,
                           'upsample':4624,'up':8608,'output':177}}
    for task in ['B1','B2']:
        rows=variables(task);groups={}
        for row in rows:groups[row['group']]=groups.get(row['group'],0)+row['parameters']
        total=sum(r['parameters'] for r in rows)
        check(task+'-parameter-inventory',groups==expected_groups[task] and total==design[task]['parameters']
              and len({r['name'] for r in rows})==len(rows),groups=groups,total=total)
        layouts[task]={'variables':rows,'groups':groups,'total_parameters':total,'float32_weights_bytes':4*total,
                        'five_float32_dense_states_bytes':20*total,'model_built':False}
    layouts['B2']['single_skip_at_batch32_bytes']=32*16*16*16*4
    write_json(out/'parameter-layouts.json',layouts)
    examples=[]
    for a in [.1,.5,.9]:
        for x in [[0.,0.],[-.9,.1],[.2,.4],[1.1,-1.1]]:
            xx=np.array(x);eps,alternate=oracle(xx,a,centers)
            grad=[];h=1e-5
            for axis in [0,1]:
                offset=np.zeros(2);offset[axis]=h
                grad.append((log_density(xx+offset,a,centers)-log_density(xx-offset,a,centers))/(2*h))
            score_eps=-math.sqrt(1-a)*np.array(grad)
            examples.append({'a':a,'x':x,'epsilon_oracle':eps.tolist(),
                             'via_conditional_x0_error':float(np.max(abs(eps-alternate))),
                             'finite_difference_score_error':float(np.max(abs(eps-score_eps)))})
    max_alternate=max(r['via_conditional_x0_error'] for r in examples)
    max_score=max(r['finite_difference_score_error'] for r in examples)
    check('oracle-conditional-mean-and-score',max_alternate<1e-13 and max_score<1e-7,
          examples=12,max_conditional_error=max_alternate,max_finite_difference_error=max_score)
    check('oracle-origin-symmetry',all(max(abs(v) for v in r['epsilon_oracle'])<1e-15 for r in examples if r['x']==[0.,0.]))
    write_json(out/'oracle-controls.json',{'scope':'analytic finite controls, not model predictions','examples':examples})
    jobs=plan['jobs'];counts={g:sum(j['group']==g for j in jobs) for g in ['B00','B01','B02','B03','B04','B05','B06']}
    main=[j for j in jobs if j['group']=='B03']; samples=[j for j in jobs if 'sample_count' in j]
    update_total=sum(j.get('optimizer_updates',0) for j in jobs)
    slots=sum(j['sample_count'] for j in samples)
    calls=sum((j['sample_count']//64)*j['nfe_per_sample'] for j in main)
    nfe=sum(j['sample_count']*j['nfe_per_sample'] for j in main)
    check('plan-counts-and-unexecuted-status',counts=={'B00':2,'B01':6,'B02':6,'B03':36,'B04':6,'B05':2,'B06':2}
          and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
          and update_total==21000 and slots==69440 and calls==94752 and nfe==6064128,
          group_counts=counts,main_updates=update_total,all_sample_slots=slots,main_batch_calls=calls,
          main_equivalent_evaluations=nfe)
    write_json(out/'material-checks.json',{'B1':b1,'B2':b2,'checks':checks,'passed':all(c['passed'] for c in checks),
                                         'actual_model_results':None,'upstream_code_executed':False})
    return checks

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve()
    if out.exists():parser.error('output already exists; choose a new directory')
    if not out.parent.is_dir():parser.error('output parent must exist')
    if np.__version__!='1.26.4' or pillow_version!='12.0.0':parser.error('material environment requires NumPy1.26.4 and Pillow12.0.0')
    design=json.loads((HERE/'b-design-v1.json').read_text(encoding='utf-8'))
    plan=json.loads((HERE/'b-plan-v1.json').read_text(encoding='utf-8'))
    if design['version']!='B-v1' or design['B1']['splits']!={'train':[1024,108101],'dev':[256,108102],'test':[256,108103]}:
        parser.error('unsupported fixed B1 material contract')
    if design['B2']['split_remainders']!={'train':[1,2,4,5],'dev':[0],'test':[3]}:
        parser.error('unsupported fixed B2 material contract')
    started=datetime.now(timezone.utc).isoformat();out.mkdir()
    try:
        checks=build(out,design,plan)
        files=[digest(p) for p in sorted(out.iterdir()) if p.is_file()]
        total=sum(r['bytes'] for r in files)
        if total>8000000:raise ValueError('bounded material output exceeded 8MB')
        passed=all(c['passed'] for c in checks)
        write_json(out/'report.json',{'kind':'original_material_generation_and_finite_checks',
                    'started_at':started,'finished_at':datetime.now(timezone.utc).isoformat(),
                    'environment':{'python':platform.python_version(),'numpy':np.__version__,'pillow':pillow_version,'platform':platform.platform()},
                    'checks':len(checks),'checks_passed':sum(c['passed'] for c in checks),'passed':passed,
                    'files':files,'bytes_before_report':total,'models_constructed':0,'training_updates':0,
                    'model_sample_slots_executed':0,'planned_model_jobs_not_started':60})
        print(json.dumps({'passed':passed,'checks':len(checks),'files':len(files)+1,'bytes_before_report':total,'training_updates':0}))
        return 0 if passed else 1
    except Exception:
        write_json(out/'failure.json',{'started_at':started,'failed_at':datetime.now(timezone.utc).isoformat(),
                                     'traceback':traceback.format_exc(),'partial_files_preserved':True})
        raise

if __name__=='__main__':sys.exit(main())
