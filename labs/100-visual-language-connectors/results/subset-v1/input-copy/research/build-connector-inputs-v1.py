"""Author original Lab100 inputs before the tested processor exists."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/100-visual-language-connectors'


def save(path, obj, raw=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as f:
        f.write(obj if raw else json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)+'\n')


def identity(path):
    p = ROOT / path; b = p.read_bytes()
    return dict(path=path, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def token(identifier, role, number):
    return dict(id=identifier, role=role, token_id=number)


def main():
    assert not (LAB/'fixtures').exists() and not (LAB/'pipeline.py').exists()
    cases, fixtures = [], {}
    def add(cid, route, data, description, error=None, stage='validate', raw=None):
        value = dict(schema_version=1, route=route, data=deepcopy(data))
        fixtures[cid] = raw if raw is not None else value
        case = dict(case_id=cid, input=f'fixtures/{cid}.json', description=description,
                    expected_status='rejected' if error else 'complete')
        if error: case.update(expected_stage=stage, expected_error=error)
        cases.append(case)
        return value
    p = dict(features=[[1,0],[0,1]], weight=[[2,-1],[1,3]], bias=[.5,-.5])
    add('P01','projection',p,'二维投影与偏置的纸面例')
    add('P02','projection',dict(features=[[1,2],[-1,3]],weight=[[1,0,2],[0,-1,1]],bias=[0,.5,-.5]),'非方阵暴露转置错误')
    add('P03','projection',dict(features=[[0,0]],weight=[[2],[-1]],bias=[3]),'零特征保留bias')
    chain = dict(x=3,w=2,a=5,target=7)
    add('C01','chain',chain,'冻结下游的数学链式导数，自动微分另检')
    add('C02','chain',dict(x=0,w=2,a=5,target=7),'dw为零但dx不为零')
    values = [[1,0],[0,1],[2,0],[0,2],[3,4]]
    for k, mode in enumerate(['itc','itg','itm']):
        add(f'Q{k*2+1:02d}','qformer_mask',dict(query_count=2,mode=mode,values=values),f'{mode}信息图与均匀读取')
        changed=deepcopy(values); changed[-1]=[9,-8]
        add(f'Q{k*2+2:02d}','qformer_mask',dict(query_count=2,mode=mode,values=changed),f'{mode}仅改变最后文字')
    res = dict(features=[[1,0],[0,1]], queries=[[0,0]], include_latents=True)
    add('R01','resampler',res,'K/V包含latent得到三位置均匀读取')
    add('R02','resampler',dict(res,include_latents=False),'删除latent的负对照')
    add('R03','resampler',dict(res,queries=[[0,0],[0,0]]),'两个latent改变分母而输出仍K行')
    add('R04','resampler',dict(res,features=[[1,0],[0,1],[-1,0]]),'增加视觉位置但固定K')
    rn=dict(features=[[1,2],[-2,1],[0,-1]],queries=[[1,-1]],include_latents=True)
    add('R05','resampler',rn,'非均匀attention')
    add('R06','resampler',dict(rn,features=list(reversed(rn['features']))),'无额外位置时同时置换视觉K/V')
    add('R07','resampler',dict(features=[[100,100],[-100,-100]],queries=[[100,100]],include_latents=True),'稳定softmax大logit')
    gate=dict(x=2,v=4,theta_cross=3,theta_ffw=0,alpha_cross=0,alpha_ffw=0,a=1,target=5,learning_rate=.01)
    add('G01','gates',gate,'零cross门：分支梯度0而门梯度非0')
    add('G02','gates',dict(gate,alpha_cross=math.atanh(.5)),'半开cross门的手算梯度')
    add('G03','gates',dict(gate,theta_ffw=2),'两个独立零门')
    add('G04','gates',dict(gate,theta_ffw=2,alpha_cross=math.atanh(.5),alpha_ffw=math.atanh(-.25)),'不同正负门的链式梯度')
    add('G05','gates',dict(gate,v=0,theta_ffw=2),'分支值为0时cross门梯度也0')
    add('G06','gates',dict(gate,target=2,theta_ffw=2),'误差为0时全部梯度为0')
    media=dict(length=6,images=[dict(id='A',before=2,value=2),dict(id='B',before=4,value=7)],policy='previous')
    add('M01','media_memory',media,'最近前图直接边与文字历史')
    older=deepcopy(media);older['images'][0]['value']=4
    add('M02','media_memory',older,'只改变旧A，B直接边不变但历史变')
    add('M03','media_memory',dict(media,policy='next'),'整个网页的下一图训练分支')
    add('M04','media_memory',dict(length=4,images=[],policy='previous'),'没有图像的精确零分支')
    add('M05','media_memory',dict(length=3,images=[dict(id='A',before=0,value=-2)],policy='previous'),'图在第一个文字之前')
    add('M06','media_memory',dict(media,images=[dict(id='B',before=2,value=7),dict(id='A',before=4,value=2)]),'交换图像内容与身份顺序')
    tokens=[token('A','condition',0),token('B','condition',1),token('C','target',2),token('D','target',3)]
    logits=[[9,0,0,0],[0,1,2,-1],[2,0,-2,1],[99,-99,0,0]]
    dec=dict(tokens=tokens,logits=logits)
    add('D01','decoder_labels',dec,'文字条件与两个预测目标')
    add('D02','decoder_labels',dict(tokens=[token('v0','visual',None),token('v1','visual',None)]+tokens+[token('pad','padding',None)],logits=[[0]*4,[0]*4]+logits+[[100,-100,0,0]]),'视觉前缀和右padding不增加目标')
    add('D03','decoder_labels',dict(tokens=[token('A','condition',0),token('v','visual',None),token('B','condition',1),token('C','target',2),token('eos','target',3)],logits=[[0]*4]*5),'中途插图与显式EOS目标')
    seq=dict(encoder_tokens=[token('v','visual',None),token('a','condition',0),token('b','condition',1),token('pad','padding',None)],labels=[2,3,None],logits=[[0,1,2,-1],[2,0,-2,1],[99,-99,0,0]],decoder_start_id=0,pad_id=0)
    add('S01','seq2seq_labels',seq,'encoder图文与单独decoder输入右移')
    add('S02','seq2seq_labels',dict(encoder_tokens=[token('a','condition',0)],labels=[3],logits=[[0]*4],decoder_start_id=1,pad_id=0),'单目标encoder-decoder退化边界')
    add('W01','weighted_loss',dict(loss_sums=[2,12],target_counts=[1,3]),'不等目标数的全局均值')
    add('W02','weighted_loss',dict(loss_sums=[2,12,0],target_counts=[1,3,0]),'包含空rank而仍用全部rank的DDP平均')
    add('W03','weighted_loss',dict(loss_sums=[2,12],target_counts=[2,2]),'等目标数时两均值方式一致')
    bad=deepcopy(p);bad['features'][0][0]=True
    add('E01','projection',bad,'bool不是实数','TYPE')
    bad=deepcopy(p);bad['features'][1]=[1]
    add('E02','projection',bad,'不规则矩阵','SHAPE')
    add('E03','projection',dict(p,weight=[[1,2]]),'投影宽度不匹配','SHAPE')
    add('E04','projection',dict(p,unknown=1),'未知字段','KEYS')
    bad=deepcopy(p);bad['features'][0][0]=100.01
    add('E05','projection',bad,'超过数值范围','RANGE')
    add('E06','qformer_mask',dict(query_count=5,mode='itg',values=values),'没有文字位置','SHAPE')
    add('E07','qformer_mask',dict(query_count=2,mode='unknown',values=values),'未知注意力模式','VALUE')
    add('E08','resampler',dict(res,features=[]),'不能把空图送入正常重采样','SHAPE')
    add('E09','resampler',dict(res,include_latents=1),'布尔开关不能用整数','TYPE')
    add('E10','gates',dict(gate,learning_rate=0),'无效学习率','RANGE')
    bad=deepcopy(media);bad['images'][1]['id']='A'
    add('E11','media_memory',bad,'重复图像ID','IMAGE_ID')
    bad=deepcopy(media);bad['images'].reverse()
    add('E12','media_memory',bad,'未按事件位置排序','IMAGE_ORDER')
    bad=deepcopy(media);bad['images'][1]['before']=6
    add('E13','media_memory',bad,'图像事件越界','IMAGE_POSITION')
    bad=deepcopy(dec);bad['tokens'][0]['role']='target'
    add('E14','decoder_labels',bad,'首位置目标没有前一步logit','FIRST_TARGET')
    bad=deepcopy(dec)
    for t in bad['tokens']:t['role']='condition'
    add('E15','decoder_labels',bad,'全忽略目标不能0除0','EMPTY_TARGET')
    bad=deepcopy(dec);bad['tokens'][1]=token('pad','padding',None)
    add('E16','decoder_labels',bad,'padding后又出现有效文字','PADDING_ORDER')
    bad=deepcopy(dec);bad['tokens'][2]['token_id']=4
    add('E17','decoder_labels',bad,'词表目标越界','TOKEN_ID')
    bad=deepcopy(seq);bad['encoder_tokens'][1]['role']='target'
    add('E18','seq2seq_labels',bad,'encoder不能冒充decoder监督','ENCODER_ROLE')
    add('E19','seq2seq_labels',dict(seq,labels=[2,None,3]),'目标右padding合同','PADDING_ORDER')
    add('E20','weighted_loss',dict(loss_sums=[2,1],target_counts=[1,0]),'空rank不能有非0损失和','EMPTY_RANK_SUM')
    add('E21','weighted_loss',dict(loss_sums=[0,0],target_counts=[0,0]),'全局没有目标','EMPTY_TARGET')
    add('E22','chain',chain,'JSON重复键','DUPLICATE_KEY','decode',raw='{"schema_version":1,"schema_version":1,"route":"chain","data":{}}')
    add('E23','chain',chain,'非标准NaN','NONFINITE_JSON','decode',raw='{"schema_version":1,"route":"chain","data":{"x":NaN}}')
    add('E24','chain',chain,'无效JSON','JSON_SYNTAX','decode',raw='{"schema_version":1,')
    add('E25','chain',chain,'版本bool不接受','TYPE',raw='{"schema_version":true,"route":"chain","data":{"x":3,"w":2,"a":5,"target":7}}')
    add('E26','chain',chain,'JSON可解析但float64溢出','RANGE',raw='{"schema_version":1,"route":"chain","data":{"x":1e309,"w":2,"a":5,"target":7}}')
    bad=deepcopy(dec);bad['tokens'][1]['id']='A'
    add('E27','decoder_labels',bad,'重复符号位置ID','TOKEN_IDENTITY')
    add('E28','seq2seq_labels',dict(seq,encoder_tokens=[token('pad','padding',None)]),'encoder全部padding','EMPTY_ENCODER')
    for cid,v in fixtures.items():save(LAB/f'fixtures/{cid}.json',v,raw=isinstance(v,str))
    save(LAB/'cases.json',dict(schema_version=1,cases=cases))
    number=dict(type='number',minimum=-100,maximum=100)
    integer=dict(type='integer',minimum=1,maximum=32)
    vector=dict(type='array',minItems=1,maxItems=16,items=number)
    matrix=dict(type='array',minItems=1,maxItems=32,items=vector)
    tok=dict(type='object',additionalProperties=False,required=['id','role','token_id'],properties={
        'id':dict(type='string',minLength=1),'role':dict(enum=['condition','target','visual','padding']),
        'token_id':dict(type=['integer','null'],minimum=0,maximum=15)})
    toklist=dict(type='array',minItems=1,maxItems=32,items=tok)
    fields={
      'projection':dict(features=matrix,weight=matrix,bias=vector),
      'chain':{k:number for k in chain},
      'qformer_mask':dict(query_count=integer,mode=dict(enum=['itc','itg','itm']),values=matrix),
      'resampler':dict(features=matrix,queries=matrix,include_latents=dict(type='boolean')),
      'gates':{k:number for k in gate},
      'media_memory':dict(length=integer,policy=dict(enum=['previous','next']),images=dict(type='array',maxItems=8,items=dict(type='object',additionalProperties=False,required=['id','before','value'],properties=dict(id=dict(type='string',minLength=1),before=dict(type='integer',minimum=0,maximum=31),value=number)))),
      'decoder_labels':dict(tokens=toklist,logits=matrix),
      'seq2seq_labels':dict(encoder_tokens=toklist,labels=dict(type='array',minItems=1,maxItems=32,items=dict(type=['integer','null'],minimum=0,maximum=15)),logits=matrix,decoder_start_id=dict(type='integer',minimum=0,maximum=15),pad_id=dict(type='integer',minimum=0,maximum=15)),
      'weighted_loss':dict(loss_sums=dict(type='array',minItems=1,maxItems=8,items=dict(type='number',minimum=0,maximum=100)),target_counts=dict(type='array',minItems=1,maxItems=8,items=dict(type='integer',minimum=0,maximum=32)))
    }
    fields['gates']['learning_rate']=dict(type='number',exclusiveMinimum=0,maximum=1)
    for route,keys in [('projection',['features','weight']),('qformer_mask',['values']),('resampler',['features','queries'])]:
        for k in keys:fields[route][k]=dict(matrix,maxItems=16)
    save(LAB/'input.schema.json',{'$schema':'https://json-schema.org/draft/2020-12/schema',
         'title':'Lab100 original mechanism inputs; cross-field rules in CONTRACT.md','oneOf':[
             dict(type='object',additionalProperties=False,required=['schema_version','route','data'],properties={
                 'schema_version':dict(type='integer',const=1),'route':dict(const=r),
                 'data':dict(type='object',additionalProperties=False,required=list(f),properties=f)}) for r,f in fields.items()]})
    save(LAB/'sources.json',dict(status='primary source reading only; not model execution',records=[identity(p) for p in [
        'research/multimodal-llava-source-acceptance-v1.json','research/multimodal-blip2-source-acceptance-v1.json',
        'research/multimodal-flamingo-source-acceptance-v1.json','research/reading/multimodal-connector-intake-design.md']]))
    save(LAB/'input-origin.json',dict(status='authored_before_processor',generator=identity('research/build-connector-inputs-v1.py'),
         authored_inputs='hand specified arrays and symbolic sequences; never pretrained features',
         approximate_constants='atanh(.5) and atanh(-.25) stored as finite JSON float64 approximations; reference uses saved decimal digits',
         source_models_executed=False,case_count=len(cases),valid_cases=sum(c['expected_status']=='complete' for c in cases),
         expected_rejections=sum(c['expected_status']=='rejected' for c in cases)))
    print(json.dumps(dict(cases=len(cases),valid=sum(c['expected_status']=='complete' for c in cases),rejected=28,processor_exists=False)))


if __name__=='__main__':main()
