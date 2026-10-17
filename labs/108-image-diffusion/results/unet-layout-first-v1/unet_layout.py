"""Original shape and parameter accounting from a declared DDPM architecture, no tensor runtime."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,json,math,platform
from datetime import datetime,timezone

HERE=Path(__file__).resolve().parent


class Layout:
    def __init__(self,c):
        self.c=c;self.variables=[];self.operations=[];self.residuals=[];self.attentions=[];self.skips=[];self.concats=[]
    def var(self,name,shape,kind):
        assert name not in {r['name'] for r in self.variables}
        assert all(type(x) is int and x>0 for x in shape)
        self.variables.append({'name':name,'shape':shape,'parameters':math.prod(shape),'kind':kind})
    def dense(self,name,ci,co,kind='dense'):
        self.var(name+'/weight',[ci,co],kind);self.var(name+'/bias',[co],kind)
    def conv(self,name,shape,co,k=3,stride=1):
        h,w,ci=shape;assert h%stride==0 and w%stride==0
        self.var(name+'/weight',[k,k,ci,co],'conv');self.var(name+'/bias',[co],'conv')
        out=[h//stride,w//stride,co]
        self.operations.append({'name':name,'kind':'conv','input_HWC':shape,'output_HWC':out,'kernel':k,'stride':stride})
        return out
    def norm(self,name,channels):
        assert channels>=self.c['groups'] and channels%self.c['groups']==0
        self.var(name+'/gamma',[channels],'group_norm');self.var(name+'/offset',[channels],'group_norm')
    def residual(self,name,shape,co):
        ci=shape[-1];self.residuals.append({'name':name,'input_HWC':shape,'output_channels':co})
        self.norm(name+'/norm1',ci)
        out=self.conv(name+'/conv1',shape,co)
        self.dense(name+'/time',4*self.c['base_channels'],co,'time_projection')
        self.norm(name+'/norm2',co);out=self.conv(name+'/conv2',out,co)
        if ci!=co:self.dense(name+'/shortcut',ci,co,'channel_projection')
        self.operations.append({'name':name+'/add','kind':'residual_add','input_HWC':[shape,out],'output_HWC':out})
        return out
    def attention(self,name,shape):
        h,w,ch=shape;self.norm(name+'/norm',ch)
        for part in ['q','k','v','output']:self.dense(name+'/'+part,ch,ch,'attention_projection')
        self.attentions.append({'name':name,'shape_HWC':shape,'tokens':h*w,'score_shape_per_sample':[h*w,h*w],
                                'score_elements_per_sample':(h*w)**2})
        return list(shape)
    def build(self):
        c=self.c;ch=c['base_channels'];r=c['residual_blocks_per_down_level'];mults=c['multipliers'];side=c['side']
        assert side%(2**(len(mults)-1))==0
        self.dense('time_mlp/first',ch,4*ch,'time_mlp');self.dense('time_mlp/second',4*ch,4*ch,'time_mlp')
        h=self.conv('input',[side,side,c['input_channels']],ch);stack=[]
        def push(name,shape):
            item={'name':name,'shape_HWC':list(shape),'elements_per_sample':math.prod(shape)}
            stack.append(item);self.skips.append(item)
        push('input',h)
        for level,mult in enumerate(mults):
            for j in range(r):
                name=f'down{level}/block{j}';h=self.residual(name,h,ch*mult)
                if h[0] in c['attention_sides']:h=self.attention(name+'/attention',h)
                push(name,h)
            if level<len(mults)-1:
                h=self.conv(f'down{level}/sample',h,h[-1],stride=2);push(f'down{level}/sample',h)
        h=self.residual('middle/block0',h,h[-1]);h=self.attention('middle/attention',h);h=self.residual('middle/block1',h,h[-1])
        for level in reversed(range(len(mults))):
            for j in range(r+1):
                skip=stack.pop();assert skip['shape_HWC'][:2]==h[:2]
                combined=h[:2]+[h[-1]+skip['shape_HWC'][-1]]
                self.concats.append({'name':f'up{level}/block{j}','current_HWC':h,'skip':skip['name'],'skip_HWC':skip['shape_HWC'],'concat_HWC':combined})
                h=self.residual(f'up{level}/block{j}',combined,ch*mults[level])
                if h[0] in c['attention_sides']:h=self.attention(f'up{level}/block{j}/attention',h)
            if level:
                resized=[2*h[0],2*h[1],h[-1]]
                self.operations.append({'name':f'up{level}/resize','kind':'nearest_resize','input_HWC':h,'output_HWC':resized})
                h=self.conv(f'up{level}/sample',resized,h[-1])
        assert not stack
        self.norm('output_norm',h[-1]);h=self.conv('output',h,c['output_channels'])
        assert h==[side,side,c['output_channels']]
        by_kind=Counter();by_stage=Counter()
        for v in self.variables:
            by_kind[v['kind']]+=v['parameters'];by_stage[v['name'].split('/')[0]]+=v['parameters']
        total=sum(by_kind.values());skip_elements=sum(s['elements_per_sample'] for s in self.skips)
        score_elements=sum(a['score_elements_per_sample'] for a in self.attentions)
        storage=[]
        for b in c['batches_for_storage']:
            storage.append({'batch_of_this_call':b,'saved_skip_bytes':b*skip_elements*c['bytes_per_scalar'],
                            'all_score_matrices_bytes_if_retained':b*score_elements*c['bytes_per_scalar']})
        return {'scope':'Authored integer/shape accounting, not TensorFlow graph or measured peak memory','config':c,
                'output_HWC':h,'variables':self.variables,'parameter_tensors':len(self.variables),'parameters':total,
                'parameters_by_kind':dict(by_kind),'parameters_by_stage':dict(by_stage),'operations':self.operations,
                'residuals':self.residuals,'attentions':self.attentions,'skips_pushed':self.skips,'concatenations':self.concats,
                'skip_elements_per_sample':skip_elements,'score_elements_per_sample':score_elements,'storage_examples':storage,
                'weight_bytes_float32':4*total,'five_states_bytes_float32':20*total,
                'learned_variance_head_extra_parameters':(9*ch+1)*c['output_channels']}


def independent_check(result,reference):
    c=result['config'];ch=c['base_channels'];E=4*ch;checks=[]
    def check(name,ok):checks.append({'check':name,'passed':bool(ok)})
    check('residual topology',[[r['input_HWC'][-1],r['output_channels']] for r in result['residuals']]==reference['residual_channel_pairs_in_order'])
    check('attention topology',[[a['shape_HWC'][0],a['shape_HWC'][-1]] for a in result['attentions']]==reference['attention_side_channels_in_order'])
    check('skip topology',[s['shape_HWC'] for s in result['skips_pushed']]==reference['skip_shapes_HWC_in_push_order'])
    # Closed block formulas plus the independently authored channel lists; no variable-list reuse here.
    def res(ci,co):return 2*ci+(9*ci*co+co)+(E*co+co)+2*co+(9*co*co+co)+(ci*co+co if ci!=co else 0)
    blocks=sum(res(ci,co) for ci,co in reference['residual_channel_pairs_in_order'])
    attention=sum(2*co+4*(co*co+co) for _,co in reference['attention_side_channels_in_order'])
    samplers=sum(9*co*co+co for co in reference['downsample_channels']+reference['upsample_convolution_channels'])
    stem_head=(9*c['input_channels']*ch+ch)+2*ch+(9*ch*c['output_channels']+c['output_channels'])
    time=(ch*E+E)+(E*E+E)
    check('independent block parameter sum',result['parameters']==blocks+attention+samplers+stem_head+time)
    for key in ['skip_elements_per_sample','learned_variance_head_extra_parameters']:
        check(key,result[key]==reference[key])
    check('attention storage sum',result['score_elements_per_sample']==reference['score_elements_all_attention_per_sample'])
    check('time MLP',result['parameters_by_kind']['time_mlp']==time==reference['time_MLP_parameters'])
    check('twelve skip matches',len(result['concatenations'])==12)
    check('parameter names unique',len({v['name'] for v in result['variables']})==result['parameter_tensors'])
    return {'passed':all(x['passed'] for x in checks),'checks':checks,'closed_form_parts':{'residuals':blocks,'attention':attention,'samplers':samplers,'stem_head_norm':stem_head,'time_mlp':time}}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    if args.out.exists() or args.out.is_symlink():ap.error('Output already exists')
    source=HERE/'unet-layout-input-v1.json';raw=source.read_bytes();data=json.loads(raw)
    result=Layout(data['config']).build();check=independent_check(result,data['manual_reference'])
    h=data['config']['base_channels']//2
    frequency=[math.exp(-math.log(10000)*i/(h-1)) for i in range(h)]
    embeddings={str(k):[math.sin(k*f) for f in frequency]+[math.cos(k*f) for f in frequency] for k in data['time_indices']}
    assert embeddings['0']==[0.0]*h+[1.0]*h
    assert math.isclose(frequency[-1],1e-4,rel_tol=1e-14)
    example=data['authored_group_norm'];group_size=len(example['x'])//example['groups'];means=[];variances=[];values=[]
    for j in range(example['groups']):
        x=example['x'][j*group_size:(j+1)*group_size];m=math.fsum(x)/group_size;v=math.fsum((a-m)**2 for a in x)/group_size
        means.append(m);variances.append(v)
        for i,a in enumerate(x,j*group_size):values.append(example['gamma'][i]*(a-m)/math.sqrt(v+example['epsilon'])+example['offset'][i])
    assert means==example['expected_group_means'] and variances==example['expected_group_variances']
    assert all(math.isclose(a,b,abs_tol=1e-14,rel_tol=1e-14) for a,b in zip(values,example['expected_output']))
    result.update(time_embedding={'frequencies':frequency,'embeddings':embeddings,'parameter_count':0,'MLP_executed':False},
                  authored_group_norm={'input':example,'means':means,'variances':variances,'output':values})
    args.out.mkdir(parents=True)
    (args.out/'input.json').write_bytes(raw)
    for name in ['unet_layout.py','UNET_LAYOUT_SPEC_V1.md']:(args.out/name).write_bytes((HERE/name).read_bytes())
    (args.out/'layout.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    report={'scope':result['scope'],'date':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
            'parameters':result['parameters'],'parameter_tensors':result['parameter_tensors'],'verification':check,
            'time_embedding_check':True,'authored_groupnorm_check':True,'passed':check['passed'],
            'files':[{'name':p.name,'bytes':len(p.read_bytes()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(args.out.iterdir())]}
    (args.out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['scope','parameters','parameter_tensors','verification','passed']}))
    return 0 if check['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
