"""Freeze exact B model layouts and a complete unstarted job DAG; do not build or train models."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import math

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

class Layout:
    def __init__(self):self.variables=[];self.macs=0;self.operations=[]
    def var(self,name,shape,init,trainable=True):
        self.variables.append({'name':name,'shape':list(shape),'elements':math.prod(shape),'trainable':trainable,'init':init})
    def linear(self,name,ni,no,positions=1,zero=False,normal=False):
        self.var(name+'.weight',[no,ni],'zero' if zero else ('normal_std_0.02' if normal else 'xavier_flat'))
        self.var(name+'.bias',[no],'zero');self.macs+=positions*ni*no
    def conv(self,name,ci,co,k,side,zero=False):
        self.var(name+'.weight',[co,ci,k,k],'zero' if zero else 'xavier_flat')
        self.var(name+'.bias',[co],'zero');self.macs+=side*side*ci*co*k*k
    def gn(self,name,c):self.var(name+'.weight',[c],'one');self.var(name+'.bias',[c],'zero')
    def conditions(self,d):
        self.linear('time.fc1',256,d,normal=True);self.linear('time.fc2',d,d,normal=True)
        for name,k in [('orientation',5),('shape',3),('color',3),('connection',3)]:self.var('condition.'+name+'.weight',[k,d],'normal_std_0.02')
    def attention(self,name,d,T,M=None,zero_out=False):
        if M is None:
            self.linear(name+'.qkv',d,3*d,T);M=T
        else:
            self.linear(name+'.q',d,d,T);self.linear(name+'.kv',d,2*d,M)
        self.macs+=2*T*M*d;self.linear(name+'.out',d,d,T,zero=zero_out)
    def result(self):
        names=[r['name'] for r in self.variables];assert len(names)==len(set(names))
        return {'trainable_parameters':sum(r['elements'] for r in self.variables if r['trainable']),
                'fixed_state_values':sum(r['elements'] for r in self.variables if not r['trainable']),
                'principal_forward_macs_per_sample':self.macs,'variables':self.variables,'operations':self.operations}

def make_ae():
    l=Layout()
    def residual(name,c,side):
        l.gn(name+'.norm1',c);l.conv(name+'.conv1',c,c,3,side)
        l.gn(name+'.norm2',c);l.conv(name+'.conv2',c,c,3,side)
    l.conv('encoder.in',3,32,3,32);residual('encoder.r0',32,32)
    l.conv('encoder.down0',32,64,3,16);residual('encoder.r1',64,16)
    l.conv('encoder.down1',64,64,3,8);residual('encoder.r2',64,8)
    l.gn('encoder.norm',64);l.conv('encoder.out',64,4,1,8)
    l.conv('decoder.in',4,64,3,8);residual('decoder.r0',64,8)
    l.conv('decoder.up0',64,64,3,16);residual('decoder.r1',64,16)
    l.conv('decoder.up1',64,32,3,32);residual('decoder.r2',32,32)
    l.gn('decoder.norm',32);l.conv('decoder.out',32,3,3,32)
    l.operations=['encoder:Conv3-R32-Down3/R64-Down3/R64-GN/SiLU/Conv1 ->4x8x8',
                  'decoder:Conv3/R64-nearest2/Conv3/R64-nearest2/Conv3/R32-GN/SiLU/Conv3/tanh ->3x32x32']
    r=l.result();assert r['trainable_parameters']==449095
    return r

def make_dit(d=64,depth=4,patch=2,side=8,channels=4,block='adaln_zero',random_mod=False,random_head=False):
    l=Layout();T=(side//patch)**2;assert side%patch==0 and d%4==0
    l.conv('patch',channels,d,patch,side//patch)
    l.var('position',[1,T,d],'fixed_2d_sincos_width_first',False);l.conditions(d)
    length=T+5 if block=='in_context' else T
    for i in range(depth):
        prefix=f'blocks.{i}'
        if block in ['adaln_zero','adaln']:
            l.linear(prefix+'.modulation',d,(6 if block=='adaln_zero' else 4)*d,
                     zero=block=='adaln_zero' and not random_mod)
        l.attention(prefix+'.self_attention',d,length)
        if block=='cross_attention':l.attention(prefix+'.cross_attention',d,T,5)
        l.linear(prefix+'.mlp.fc1',d,4*d,length);l.linear(prefix+'.mlp.fc2',4*d,d,length)
    if block in ['adaln_zero','adaln']:l.linear('final.modulation',d,2*d,zero=True)
    l.linear('final.head',d,patch*patch*channels,T,zero=not random_head)
    l.operations=['patch conv kernel=stride=p; fixed image-only positions',
                  'shared time MLP and four factor embeddings; no random drop inside model',
                  f'{depth} blocks={block}; all LN affine=false eps1e-6; attention heads4; MLP ratio4/tanh-GELU',
                  'final norm (adaptive only for adaLN variants), linear, unpatchify NCHW; epsilon only']
    return l.result()

def make_unet(side=8,channels=4):
    l=Layout();l.conditions(64)
    def residual(name,ci,co,n):
        l.gn(name+'.norm1',ci);l.conv(name+'.conv1',ci,co,3,n)
        l.linear(name+'.time',64,co)
        l.gn(name+'.norm2',co);l.conv(name+'.conv2',co,co,3,n,zero=True)
        if ci!=co:l.conv(name+'.skip',ci,co,1,n)
    l.conv('stem',channels,32,3,side);residual('high',32,32,side)
    l.conv('down',32,64,3,side//2);residual('low',64,64,side//2)
    l.gn('cross.norm',64);l.attention('cross.attention',64,(side//2)**2,4,zero_out=True)
    residual('middle',64,64,side//2)
    l.conv('up',64,32,3,side);residual('decode',64,32,side)
    l.gn('final.norm',32);l.conv('final.head',32,channels,3,side,zero=True)
    l.operations=['stem Conv3(C,32),Rt32 save skip; down Conv3 stride2 to64,Rt64',
                  'GN64/cross attention over four factor tokens,Rt64',
                  'nearest2/Conv3(64,32),concat(up,skip),Rt(64,32),GN/SiLU/Conv3(32,C)',
                  'Rt:GN/SiLU/Conv3 + broadcast Linear(SiLU(time)),GN/SiLU/Conv3 + shortcut; no dropout']
    r=l.result();assert r['trainable_parameters']==(286948 if channels==4 else 286371)
    return r

def main():
    layout_path=HERE/'b-layout-v1.json';plan_path=HERE/'b-plan-v1.json'
    assert not layout_path.exists() and not plan_path.exists()
    materials=HERE/'results/materials-first-v1/report.json'
    result=json.loads(materials.read_text(encoding='utf-8'));assert result['passed'] and len(result['checks'])==11
    models=[]
    definitions=[
      ('D64-L4-P2',dict()),('D64-L4-P1',dict(patch=1)),('D64-L4-P4',dict(patch=4)),
      ('D32-L2-P2',dict(d=32,depth=2)),('D64-L8-P2',dict(depth=8)),('D128-L4-P2',dict(d=128)),
      ('D64-L4-P2-adaLN',dict(block='adaln')),('D64-L4-P2-cross',dict(block='cross_attention')),
      ('D64-L4-P2-context',dict(block='in_context')),('D64-L4-P2-random-mod',dict(random_mod=True)),
      ('D64-L4-P2-random-head',dict(random_head=True)),('D64-L4-P2-random-both',dict(random_mod=True,random_head=True))]
    for name,kw in definitions:
        config={'d':64,'depth':4,'patch':2,'side':8,'channels':4,'block':'adaln_zero','random_mod':False,'random_head':False}|kw
        models.append({'id':name,'family':'DiT','representation':'LAT','config':config,'layout':make_dit(**config)})
    models.append({'id':'U32-LAT','family':'U-Net','representation':'LAT','config':{'side':8,'channels':4},'layout':make_unet()})
    pix={'d':64,'depth':4,'patch':4,'side':32,'channels':3,'block':'adaln_zero','random_mod':False,'random_head':False}
    models.append({'id':'D64-L4-P4-PIX','family':'DiT','representation':'PIX','config':pix,'layout':make_dit(**pix)})
    models.append({'id':'U32-PIX','family':'U-Net','representation':'PIX','config':{'side':32,'channels':3},'layout':make_unet(32,3)})
    assert len(models)==15 and models[0]['layout']['trainable_parameters']==330704
    base=models[0]['layout']['principal_forward_macs_per_sample'];assert base==3436544
    layout={'version':'lab110-b-layout-v1','scope':'exact parameter shapes and principal matrix MAC design; no models instantiated',
            'first_stage':make_ae(),'models':models,'base_macs':base,
            'omitted_compute':['bias/norm/activation/softmax/elementwise operations','data/lookup/memory traffic','backward','VAE for denoiser budgets'],
            'runtime_construct_and_forward_verified':False}
    layout_path.write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    jobs=[];aliases=[]
    def add(jobid,kind,deps,**details):
        jobs.append({'id':jobid,'kind':kind,'depends_on':deps,'status':'not_started','actual_results':None,**details});return jobid
    seeds=[101,202,303];training=[]
    for seed in seeds:
        ae=add(f'ae-{seed}','first_stage_train',[],seed=seed,updates=3000,batch=24)
        add(f'recon-{seed}','first_stage_reconstruct',[ae],seed=seed,images=512)
        add(f'cache-{seed}','latent_cache',[ae],seed=seed,training_images=288,statistics_dtype='float64',cache_dtype='float32')
    primary=[m['id'] for m in models[:6]]+['U32-LAT']
    for model in models:
        mid=model['id'];mac=model['layout']['principal_forward_macs_per_sample']
        for seed in seeds:
            deps=[f'cache-{seed}'] if model['representation']=='LAT' else []
            job=add(f'train-fixed-{mid}-{seed}','denoiser_train',deps,model=mid,seed=seed,regime='fixed_updates',updates=4000,batch=24,
                    principal_forward_macs=mac,representation=model['representation'],first_stage_seed=seed if deps else None)
            training.append(jobs[-1])
            if mid in primary:
                n=base*4000//mac;assert n>=1
                alias_id=f'train-budget-{mid}-{seed}'
                if n==4000 and mac==base:
                    aliases.append({'id':alias_id,'target':job,'reason':'identical model/seed/update count at the declared base budget'})
                else:
                    add(alias_id,'denoiser_train',deps,model=mid,seed=seed,regime='fixed_principal_compute',updates=n,batch=24,
                        principal_forward_macs=mac,unused_forward_macs_per_sample=base*4000-n*mac,
                        representation=model['representation'],first_stage_seed=seed if deps else None)
                    training.append(jobs[-1])
    assert len(training)==63 and len(aliases)==3
    for train in training:
        key=train['id']
        add('diagnose-'+key,'denoising_diagnostic',[key],model=train['model'],seed=train['seed'],
            times=[1,2,8,32,64,128,192,256],splits=['train','dev','combination_holdout'],weights=['raw','ema'],conditions=['given','null'],fixed_noise_seed=404)
        for scale in [1,3]:
            for sample_seed in [11,22]:
                add(f'sample-{key}-S64-g{scale}-n{sample_seed}','sample',[key],model=train['model'],training_seed=train['seed'],
                    representation=train['representation'],steps=64,cfg=scale,sampling_seed=sample_seed,conditions=32,samples_per_condition=32,
                    images=1024,batch=32,first_stage_seed=train['first_stage_seed'])
    for mid in ['D64-L4-P2','U32-LAT']:
        for seed in seeds:
            for scale in [1,3]:
                for sample_seed in [11,22]:
                    add(f'sample-short-{mid}-{seed}-g{scale}-n{sample_seed}','sample',[f'train-fixed-{mid}-{seed}'],
                        model=mid,training_seed=seed,representation='LAT',steps=16,cfg=scale,sampling_seed=sample_seed,
                        conditions=32,samples_per_condition=32,images=1024,batch=32,first_stage_seed=seed)
    for mid,rep in [('D64-L4-P2','LAT'),('U32-LAT','LAT'),('D64-L4-P4-PIX','PIX'),('U32-PIX','PIX')]:
        add(f'initial-{mid}','initial_denoiser_control',['cache-101'] if rep=='LAT' else [],
            model=mid,training_seed=101,representation=rep,steps=64,cfg=1,sampling_seed=11,conditions=32,
            samples_per_condition=32,images=1024,batch=32,first_stage_seed=101 if rep=='LAT' else None)
    for mid,rep in [('D64-L4-P2','LAT'),('U32-LAT','LAT'),('D64-L4-P4-PIX','PIX'),('U32-PIX','PIX')]:
        add(f'resume-{mid}','resume_diagnostic',['cache-101'] if rep=='LAT' else [],model=mid,seed=101,
            representation=rep,uninterrupted_updates=20,interrupted_updates=[7,13],total_updates=40,compare='bitwise within the same resolved CPU FP32 environment')
    names={j['id'] for j in jobs};assert len(names)==len(jobs)
    assert all(d in names for j in jobs for d in j['depends_on'])
    sample_jobs=[j for j in jobs if j['kind'] in ['sample','initial_denoiser_control']]
    totals={'first_stage_updates':9000,'unique_denoiser_trainings':len(training),
            'denoiser_updates':sum(j['updates'] for j in training),'resume_diagnostic_updates':160,
            'sampling_jobs':len(sample_jobs),'planned_sample_slots':sum(j['images'] for j in sample_jobs),
            'branch_sample_evaluations':sum(j['images']*j['steps']*(1 if j['cfg']==1 else 2) for j in sample_jobs),
            'network_api_calls':sum((j['images']//j['batch'])*j['steps'] for j in sample_jobs),
            'latent_decoder_images':sum(j['images'] for j in sample_jobs if j['representation']=='LAT'),
            'first_stage_reconstruction_images':3*512,'all_status_not_started':True}
    plan={'version':'lab110-b-plan-v1','created_at':datetime.now(timezone.utc).isoformat(),
          'scope':'complete experimental design, execution not started','materials_report_sha256':hashlib.sha256(materials.read_bytes()).hexdigest(),
          'layout_sha256':hashlib.sha256(layout_path.read_bytes()).hexdigest(),
          'training_seeds':seeds,'global_batch':24,'fixed_updates':4000,'equal_budget_macs_per_sample':base*4000,
          'jobs':jobs,'aliases':aliases,'totals':totals,'runtime_gate_satisfied':False}
    plan_path.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'models':len(models),'jobs':len(jobs),'aliases':len(aliases),'totals':totals},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
