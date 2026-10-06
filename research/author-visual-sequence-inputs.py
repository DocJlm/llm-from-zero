"""Declare and check Lab98 fixtures before any NumPy processor exists.

All expected rows are computed in memory first. The target must not exist; only
after literal arithmetic and metamorphic checks pass are the declarations saved.
"""
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

from visual_sequence_scalar_reference import expected

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/98-visual-sequence'


def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
def sha(raw):return hashlib.sha256(raw).hexdigest()


def image(height,width,style):
    return [[([i,10*i,100-i] if style=='base' else [2*i,3*i,150-i])
             for i in range(y*width+1,(y+1)*width+1)] for y in range(height)]


def dense(rows,cols,salt,denominator):
    return [[((7*r+3*c+salt)%11-5)/denominator for c in range(cols)] for r in range(rows)]


def layer(salt):
    return dict(norm1=dict(scale=[1,0.75,1.25,1],bias=[0,0.125,-0.125,0.0625]),
                norm2=dict(scale=[0.75,1.25,1,1],bias=[0.0625,0,-0.0625,0.125]),
                q=dict(weight=dense(4,4,salt,16),bias=[0.125,-0.125,0.0625,0]),
                k=dict(weight=dense(4,4,salt+2,16),bias=[0,0.0625,-0.125,0.125]),
                v=dict(weight=dense(4,4,salt+4,8),bias=[0.0625,0,-0.0625,0.125]),
                out=dict(weight=dense(4,4,salt+6,16),bias=[0,0.03125,-0.03125,0]),
                mlp1=dict(weight=dense(4,8,salt+1,16),bias=[0,0.125,0,-0.125,0.0625,0,-0.0625,0.125]),
                mlp2=dict(weight=dense(8,4,salt+3,32),bias=[0.125,0,-0.125,0.0625]))


def projection(ph,pw):
    rows=[]
    for y in range(ph):
        for x in range(pw):
            rows.extend([[1/(ph*pw),(-1/ph if x==0 else 1/ph if x==pw-1 else 0),0,0],
                         [0,0,(-1/pw if y==0 else 1/pw if y==ph-1 else 0),0],
                         [0,0,0,1/(ph*pw)]])
    return dict(weight=rows,bias=[0,1,-1,2])


def numeric_leaves(value):
    if isinstance(value,dict):return sum(numeric_leaves(v) for v in value.values())
    if isinstance(value,list):return sum(numeric_leaves(v) for v in value)
    return 1


def main():
    if LAB.exists():raise RuntimeError('Lab98 target exists; do not overwrite declarations')
    base=image(4,6,'base');odd=image(5,7,'odd')
    second=[[[r+1,g+2,b-1] for r,g,b in row] for row in base]
    nullspace=deepcopy(base);nullspace[0][0][1]+=1;nullspace[0][1][1]-=1
    chw=[[[pixel[c] for pixel in row] for row in base] for c in range(3)]
    inputs={
        'base':dict(layout='HWC',images=[base]),'base-chw':dict(layout='CHW',images=[chw]),
        'base-pair':dict(layout='HWC',images=[base,second]),'odd':dict(layout='HWC',images=[odd]),
        'mixed':dict(layout='HWC',images=[base,odd]),'nullspace':dict(layout='HWC',images=[nullspace]),
        'attention-three':dict(q=[[0,0]]*3,k=[[0,0]]*3,v=[[1,3],[5,7],[9,11]]),
        'attention-two':dict(q=[[1,0],[-1,0]],k=[[1,1],[-1,1]],v=[[2,0],[0,4]])}
    bad_layout=deepcopy(inputs['base']);bad_layout['layout']='WCH';inputs['bad-layout']=bad_layout
    ragged=deepcopy(inputs['base']);ragged['images'][0][1].pop();inputs['ragged']=ragged
    boolean=deepcopy(inputs['base']);boolean['images'][0][0][0][0]=True;inputs['boolean']=boolean
    inputs['empty']=dict(layout='HWC',images=[[]])
    inputs['two-channels']=dict(layout='HWC',images=[[[p[:2] for p in row] for row in base]])
    nonfinite=deepcopy(inputs['base']);nonfinite['images'][0][0][0][0]='NONFINITE';inputs['nonfinite']=nonfinite
    bad_attention=deepcopy(inputs['attention-two']);bad_attention['v'].pop();inputs['bad-attention']=bad_attention
    projections={'p2x2':projection(2,2),'p2x3':projection(2,3),
                 'p1x1':dict(weight=[[1,0,0,0.25],[0,1,0,0.25],[0,0,1,0.25]],bias=[0,1,-1,2])}
    projections['bad-shape']=deepcopy(projections['p2x2']);projections['bad-shape']['weight'].pop()
    model=dict(cls=[1,-1,0.5,-0.5],layers=[layer(1),layer(5)],
               final_norm=dict(scale=[1,0.75,1.25,1],bias=[0,0.125,-0.125,0]),
               classifier=dict(weight=[[0.5,-0.25,0.125],[0.25,0.5,-0.125],[-0.5,0.25,0.5],[0.125,-0.125,0.25]],bias=[0.125,-0.125,0]))
    weights=dict(origin='authored fixed rational-valued parameters, not trained or downloaded',projections=projections,encoder=model)
    # The grid deliberately has a bilinear cross term; channels distinguish rows and columns.
    grid=[[[8*r,8*c,8*r*c,4*(r-c)] for c in range(3)] for r in range(2)]
    positions={'rect2x3':dict(grid=grid,cls=[0.125,-0.125,0.25,-0.25]),
               'wrong3x2':dict(grid=[[[8*r,8*c,8*r*c,4*(r-c)] for c in range(2)] for r in range(3)],cls=[0.125,-0.125,0.25,-0.25]),
               'bad-channels':dict(grid=[[p[:3] for p in row] for row in grid],cls=[0.125,-0.125,0.25])}
    config=dict(version='visual-sequence-v1',dtype='<f8',channels=3,hidden=4,mlp=8,depth=2,classes=3,epsilon=1e-6,
                atol=1e-10,max_images=4,max_side=16,max_sequence=64,max_abs_value=1024,
                gelu='exact_erf',position_coordinates='align endpoints when output length>1; old-grid center when output length=1',
                patch_order='grid_y,grid_x; then pixel_dy,pixel_dx,channel',trained_weights=False)
    cases=[];rejections={}
    default=dict(patch=[2,2],projection='p2x2',boundary='reject',canvas=None,pad_value=0,divide_by=1,
                 storage='contiguous',stop_after='projection',
                 sequence=dict(cls=False,position='none',position_bank='rect2x3',permutation=None,permute='content'),
                 encoder=dict(heads=2,mask='valid',causal=False,pool='valid_mean'))
    def vision(cid,label,input_id='base',**changes):
        p=deepcopy(default)
        for key,value in changes.items():
            if key in ['sequence','encoder']:p[key].update(value)
            else:p[key]=value
        case=dict(case_id=cid,kind='vision',description=label,input_id=input_id,params=p);cases.append(case);return case
    def reject(cid,label,error,input_id='base',**changes):
        case=vision(cid,label,input_id,**changes);rejections[cid]=error;return case
    vision('P01','基础HWC：完整块向量和共享投影')
    vision('P02','相同数字从CHW输入解读','base-chw')
    vision('P03','相同数值的非连续HWC视图',storage='strided')
    vision('P04','两幅不同数值图片保留批对应','base-pair')
    vision('P05','非整除图只取VALID窗口并记录未覆盖条带','odd',boundary='valid')
    vision('P06','非整除图补到整块并保存覆盖比例','odd',boundary='pad')
    vision('P07','异形批共享6×8画布','mixed',boundary='canvas',canvas=[6,8])
    vision('P08','全补边块经过非零bias不再为零',boundary='canvas',canvas=[6,8],pad_value=10)
    vision('P09','明确在投影前除255',divide_by=255)
    vision('P10','输入变化落在投影核空间','nullspace')
    vision('P11','1×1块仍是共享投影',patch=[1,1],projection='p1x1')
    vision('P12','2×3矩形块有自己的块内顺序',patch=[2,3],projection='p2x3')
    reverse=list(reversed(range(6)))
    vision('S01','CLS和二维位置相加',stop_after='sequence',sequence=dict(cls=True,position='exact'))
    vision('S02','无CLS的六块位置序列',stop_after='sequence',sequence=dict(position='exact'))
    vision('S03','移动内容，位置保持固定',stop_after='sequence',sequence=dict(cls=True,position='exact',permutation=reverse))
    vision('S04','同步移动内容、位置和有效标记',stop_after='sequence',sequence=dict(cls=True,position='exact',permutation=reverse,permute='all'))
    vision('S05','没有位置时的块置换',stop_after='sequence',sequence=dict(permutation=reverse))
    vision('S06','异形批同步置换后有效标记跟随内容','mixed',boundary='canvas',canvas=[6,8],stop_after='sequence',
           sequence=dict(cls=True,position='resize',permutation=list(reversed(range(12))),permute='all'))
    def enc(cid,label,input_id='base',seq=None,encoder=None,**kw):
        sequence=dict(cls=True);sequence.update(seq or {})
        e=dict(pool='cls');e.update(encoder or {})
        return vision(cid,label,input_id,stop_after='encoder',sequence=sequence,encoder=e,**kw)
    enc('E01','两层编码器，无位置的CLS')
    enc('E02','两层编码器，加入固定位置',seq=dict(position='exact'))
    enc('E03','无CLS的有效patch平均',seq=dict(cls=False,position='exact'),encoder=dict(pool='valid_mean'))
    enc('E04','位置固定时交换内容',seq=dict(position='exact',permutation=reverse))
    enc('E05','同步置换内容和位置',seq=dict(position='exact',permutation=reverse,permute='all'))
    enc('E06','无位置时置换内容',seq=dict(permutation=reverse))
    enc('E07','全补边块由key mask排除',boundary='canvas',canvas=[6,8])
    enc('E08','显式错误对照：全补边块也作为key',boundary='canvas',canvas=[6,8],encoder=dict(mask='all'))
    enc('E09','改变全补边块数值，valid key mask仍排除它们',boundary='canvas',canvas=[6,8],pad_value=100)
    enc('E10','无CLS无位置的有效平均',seq=dict(cls=False),encoder=dict(pool='valid_mean'))
    enc('E11','画布中的有效平均保持原图结果',boundary='canvas',canvas=[6,8],seq=dict(cls=False),encoder=dict(pool='valid_mean'))
    enc('E12','显式错误对照：平均时把无效query也纳入分母',boundary='canvas',canvas=[6,8],seq=dict(cls=False),encoder=dict(pool='all_mean'))
    enc('E13','显式错误对照：CLS受因果mask限制',encoder=dict(causal=True))
    enc('E14','因果CLS无法区分两幅不同图','base-pair',encoder=dict(causal=True))
    enc('E15','双向CLS能响应这两幅作者输入的数值差','base-pair')
    for cid,label,input_id,mask,causal in [
        ('A01','零得分时三值等权','attention-three',[True]*3,False),
        ('A02','softmax前排除最后一个key','attention-three',[True,True,False],False),
        ('A03','非零得分核sqrt(head_dim)缩放','attention-two',[True,True],False),
        ('A04','同一小矩阵的因果对照','attention-two',[True,True],True)]:
        cases.append(dict(case_id=cid,kind='attention',description=label,input_id=input_id,params=dict(key_valid=mask,causal=causal)))
    for cid,target in [('R01',[2,3]),('R02',[3,5]),('R03',[3,2]),('R04',[1,1]),('R05',[1,5]),('R06',[3,1])]:
        cases.append(dict(case_id=cid,kind='position',description='矩形位置表明确目标网格'+str(target),params=dict(bank='rect2x3',target=target)))
    reject('N01','非整除尺寸不默默丢边','nondivisible','odd')
    reject('N02','零块边长','invalid_patch',patch=[0,2])
    reject('N03','未知输入布局','invalid_layout','bad-layout')
    reject('N04','不规则嵌套数组','invalid_image_shape','ragged')
    reject('N05','布尔值不充当像素','invalid_image_value','boolean')
    reject('N06','空图像','invalid_image_shape','empty')
    reject('N07','未声明的通道数','invalid_channels','two-channels')
    reject('N08','画布小于原图','invalid_canvas',boundary='canvas',canvas=[2,4])
    reject('N09','画布尺寸不能组成完整块','invalid_canvas',boundary='canvas',canvas=[5,7])
    reject('N10','隐藏维不能被头数整除','invalid_heads',stop_after='encoder',encoder=dict(heads=3))
    cases.append(dict(case_id='N11',kind='attention',description='全掩码行必须明确拒绝',input_id='attention-two',params=dict(key_valid=[False,False],causal=False)));rejections['N11']='empty_attention_row'
    reject('N12','投影权重维度不匹配','invalid_projection',projection='bad-shape')
    reject('N13','相同位置总数不能掩盖网格不匹配','position_grid_mismatch',stop_after='sequence',sequence=dict(position='exact',position_bank='wrong3x2'))
    reject('N14','重复索引不是置换','invalid_permutation',stop_after='sequence',sequence=dict(permutation=[0,0,2,3,4,5]))
    reject('N15','除数为零','invalid_scale',divide_by=0)
    reject('N16','没有CLS却要求取CLS','invalid_pool',stop_after='encoder',encoder=dict(pool='cls'))
    cases.append(dict(case_id='N17',kind='position',description='位置表目标零边长',params=dict(bank='rect2x3',target=[0,3])));rejections['N17']='invalid_position_grid'
    cases.append(dict(case_id='N18',kind='attention',description='K和V长度不匹配',input_id='bad-attention',params=dict(key_valid=[True,True],causal=False)));rejections['N18']='invalid_attention_shape'
    reject('N19','合法JSON数值1e400转成非有限值','invalid_image_value','nonfinite')
    cases.append(dict(case_id='N20',kind='position',description='位置向量不是D=4',params=dict(bank='bad-channels',target=[3,5])));rejections['N20']='invalid_position_channels'
    assert len(cases)==len({x['case_id'] for x in cases})
    answers=[]
    for case in cases:
        cid=case['case_id']
        if cid in rejections:answer=dict(case_id=cid,kind=case['kind'],status='rejected',error_code=rejections[cid])
        else:answer=expected(case,inputs,weights,positions,config)
        answers.append(answer)
    lookup={row['case_id']:row for row in answers}
    proofs=[]
    def prove(name,passed,details):
        assert passed,(name,details)
        proofs.append(dict(name=name,passed=bool(passed),details=details))
    first=lookup['P01']['images'][0]
    prove('literal_first_patch',first['patches_rational'][0]==list(map(str,[1,10,99,2,20,98,7,70,93,8,80,92])),first['patches_rational'][0])
    literal=[[4.5,2,59,97.5],[6.5,2,59,95.5],[8.5,2,59,93.5],[16.5,2,59,85.5],[18.5,2,59,83.5],[20.5,2,59,81.5]]
    prove('six_literal_projected_vectors',[[float(Fraction(v)) for v in row] for row in first['projection_rational']]==literal,literal)
    prove('projection_nullspace',lookup['P01']['images'][0]['projection_rational']==lookup['P10']['images'][0]['projection_rational'],dict(changed_input=True,same_projection=True))
    for other in ['P02','P03']:prove(other+'_same_values',lookup[other]['images']==lookup['P01']['images'],other)
    cov=lookup['P07']['images'][0]['coverage_rational']
    prove('mixed_first_coverage',cov==['1','1','1','0','1','1','1','0','0','0','0','0'],cov)
    prove('single_position_center',lookup['R04']['grid_rational']==[[['4','8','4','-2']]],lookup['R04']['grid_rational'])
    prove('uniform_attention',lookup['A01']['values']==[[5,7]]*3 and lookup['A02']['values']==[[3,5]]*3,dict(unmasked=lookup['A01']['values'],masked=lookup['A02']['values']))
    with localcontext() as context:
        context.prec=60;e=Decimal(2).sqrt().exp();s=e/(e+1)
        literal_attention=[[float(2*s),float(4*(1-s))],[float(2*(1-s)),float(4*s)]]
    error=max(abs(x-y) for a,b in zip(lookup['A03']['values'],literal_attention) for x,y in zip(a,b))
    prove('attention_independent_decimal_closed_form',error<1e-14,dict(expected=literal_attention,max_error=error,precision=60))
    def vector(cid,index=0):return lookup[cid]['images'][index]['logits']
    def difference(a,b):return max(abs(x-y) for x,y in zip(a,b))
    for a,b in [('E01','E06'),('E02','E05'),('E01','E07'),('E07','E09'),('E10','E11')]:
        diff=difference(vector(a),vector(b));prove(a+'_'+b+'_invariance',diff<1e-12,dict(max_error=diff))
    for a,b in [('E02','E04'),('E07','E08'),('E11','E12')]:
        diff=difference(vector(a),vector(b));prove(a+'_'+b+'_contrast',diff>1e-8,dict(max_difference=diff))
    prove('causal_CLS_blind_to_image_change',difference(vector('E14',0),vector('E14',1))<1e-12,dict(first=vector('E14',0),second=vector('E14',1)))
    diff=difference(vector('E15',0),vector('E15',1));prove('bidirectional_CLS_responds',diff>1e-8,dict(max_difference=diff))
    for i,stage in enumerate(lookup['E02']['images'][0]['encoder']):
        attention_magnitude=max(abs(x) for row in stage['attention_projected'] for x in row)
        mlp_magnitude=max(abs(x) for row in stage['mlp_output'] for x in row)
        spread=max(max(row)-min(row) for head in stage['heads'] for row in head['probabilities'])
        prove(f'layer_{i}_not_degenerate',min(attention_magnitude,mlp_magnitude,spread)>1e-6,dict(attention=attention_magnitude,mlp=mlp_magnitude,probability_spread=spread))
    count=numeric_leaves(model)+numeric_leaves(projections['p2x2'])+numeric_leaves(positions['rect2x3'])
    prove('declared_parameter_count',count==451,count)
    # No filesystem outputs have been created before all assertions above pass.
    LAB.mkdir(parents=True)
    def put(name,raw):
        path=LAB/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    put('config.json',encoded(config));put('weights.json',encoded(weights));put('positions.json',encoded(positions));put('cases.json',encoded(cases))
    source_rows=[]
    for name,value in inputs.items():
        raw=encoded(value)
        if name=='nonfinite':raw=raw.replace(b'"NONFINITE"',b'1e400')
        path='fixtures/'+name+'.json';put(path,raw)
        source_rows.append(dict(id=name,path=path,bytes=len(raw),sha256=sha(raw)))
    put('sources.json',encoded(source_rows));put('expectations.json',encoded(dict(origin='pre-implementation scalar reference plus literal/Decimal/invariance author checks',cases=answers)))
    put('input-origin.json',encoded(dict(origin='original numeric arrays and fixed untrained parameters authored for1602',
                                        processor_exists=False,actual_pipeline_runs=0,source_count=len(inputs),case_count=len(cases),expected_completed=len(cases)-len(rejections),expected_rejected=len(rejections),
                                        oracle='research/visual_sequence_scalar_reference.py uses standard-library scalar and Fraction calculations; no NumPy/processor outputs',
                                        parameter_count_example=451,new_unique_datawhale_reads=0,trained_weights=False)))
    put('requirements.txt',b'numpy==2.3.5\n')
    # The platform lock reuses the already verified NumPy wheel, not Pillow.
    put('requirements-win-cpu.lock.txt',b'numpy==2.3.5 --hash=sha256:00dc4e846108a382c5869e77c6ed514394bdeb3403461d25a829711041217d5b\n')
    proof=dict(status='declarations_and_reference_checks_passed_not_pipeline_execution',checks=proofs,
               author_source_sha256=sha(Path(__file__).read_bytes()),reference_source_sha256=sha(Path(__file__).with_name('visual_sequence_scalar_reference.py').read_bytes()),
               cases=len(cases),expected_completed=len(cases)-len(rejections),expected_rejected=len(rejections),source_files=len(inputs),
               pipeline_runs=0,model_weights_loaded=False,upstream_code_run=False)
    path=ROOT/'research/visual-sequence-declaration-check-v1.json'
    with path.open('xb') as f:f.write(encoded(proof))
    print(json.dumps(dict(cases=len(cases),expected_completed=len(cases)-len(rejections),expected_rejected=len(rejections),sources=len(inputs),author_checks=len(proofs),lab=str(LAB)),ensure_ascii=False))


if __name__=='__main__':main()
