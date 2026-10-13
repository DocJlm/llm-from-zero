"""Author Lab99 finite inputs before the tested NumPy implementation exists."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/99-image-text-alignment'


def write(path, value, raw=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = value if raw else json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n'
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(data)


def doc(images, texts, positives=None, ignored=None):
    return dict(schema_version=1,
                images=[dict(id=f'i{n}', vector=v) for n,v in enumerate(images)],
                texts=[dict(id=f't{n}', vector=v) for n,v in enumerate(texts)],
                positives=positives if positives is not None else [[f'i{n}', f't{n}'] for n in range(min(len(images),len(texts)))],
                ignored_pairs=ignored or [])


def main():
    if (LAB/'cases.json').exists() or (LAB/'fixtures').exists():
        raise RuntimeError('preserve existing inputs')
    fixtures = {}
    fixtures['orthogonal'] = doc([[1,0],[0,1]], [[1,0],[0,1]])
    asym = fixtures['asymmetric'] = doc([[1,0],[0,1],[-1,0]], [[1,0],[0.6,0.8],[-1,0]])
    perm = deepcopy(asym)
    perm['texts'] = [perm['texts'][i] for i in [2,0,1]]
    fixtures['permuted'] = perm
    scaled = deepcopy(asym)
    for key, scales in [('images',[3,2,7]),('texts',[5,3,2])]:
        for item, scale in zip(scaled[key],scales):
            item['vector'] = [float(v)*scale for v in item['vector']]
    fixtures['scaled'] = scaled
    fixtures['duplicate-texts'] = doc([[1,0],[0,1]], [[1,0],[1,0]])
    fixtures['single'] = doc([[3,4]], [[4,3]])
    fixtures['large'] = doc([[1e300,1e300],[1e300,-1e300]], [[1,0],[0,1]])
    fixtures['small'] = doc([[3e-10,4e-10],[4e-10,-3e-10]], [[1,0],[0,1]])
    fixtures['threshold'] = doc([[1e-12,0]], [[1,0]])
    multi = doc([[1,0],[1,0],[0,1]], [[1,0],[0.6,0.8],[0,1]],
                [['i0','t0'],['i0','t1'],['i1','t0'],['i1','t1'],['i2','t2']])
    fixtures['multi'] = multi
    fixtures['all-positive'] = doc([[1,0],[0,1]],[[1,0],[0.6,0.8]],
                                   [['i0','t0'],['i0','t1'],['i1','t0'],['i1','t1']])
    fixtures['rectangular'] = doc([[1,0],[0,1]],[[1,0],[0,1],[0.6,0.8]],
                                 [['i0','t0'],['i1','t1'],['i0','t2']])
    ignored = deepcopy(asym)
    ignored['ignored_pairs'] = [['i0','t1'],['i1','t2']]
    fixtures['ignored'] = ignored
    fixtures['zero-cosine'] = doc([[1,0]]*3, [[0,1]]*3)
    fixtures['no-positive'] = doc([[1,0],[0,1]], [[1,0],[0,1]], positives=[])
    fixtures['candidates-two'] = doc([[1,0]], [[1,0],[0,1]])
    fixtures['candidates-three'] = doc([[1,0]], [[1,0],[0,1],[1,0]], [['i0','t0'],['i0','t2']])
    cases = []
    def case(cid, fixture, objective, description, scale=2.0, bias=0.0, block=(2,2), error=None, stage=None):
        c = dict(case_id=cid, input=f'fixtures/{fixture}.json', objective=objective,
                 scale=scale, bias=bias, block_shape=list(block), description=description)
        c['expected_status'] = 'rejected' if error else 'complete'
        if error:
            c.update(expected_error=error,expected_stage=stage or 'validate')
        cases.append(c)
    ln3 = math.log(3)
    case('C01','orthogonal','clip_single','正交闭式；行列概率3/4、loss近ln(4/3)',scale=ln3,block=(1,1))
    case('C02','asymmetric','clip_single','两个方向不同；2×2尾块')
    case('C03','permuted','clip_single','文本顺序改变，ID关系保持；正对不在数组对角线',block=(2,1))
    case('C04','scaled','clip_single','原始行向量乘正数，归一化后方向相同',block=(3,3))
    case('C05','asymmetric','clip_single','公共bias1000平移不改softmax目标',bias=1000,block=(1,2))
    case('C06','asymmetric','clip_single','倍率1000；检验稳定LSE与下溢概率',scale=1000,block=(2,2))
    case('C07','duplicate-texts','clip_single','不同pair ID但两段表示相同，不能按向量内容去重',block=(1,1))
    case('C08','single','clip_single','单个配对softmax退化为零loss',block=(16,16))
    case('C09','large','clip_single','1e300分量：稳定范数不能先平方',block=(1,1))
    case('C10','small','clip_single','小但合法向量及大尺度原始梯度',block=(1,2))
    case('C11','threshold','clip_single','范数等于1e-12允许',block=(1,1))
    case('M01','multi','clip_mass','多正对总概率目标',block=(2,2))
    case('M02','multi','clip_mean','相同数据平均正对CE，必须与mass区分',block=(2,2))
    case('M03','all-positive','clip_mass','全部候选正对：mass为零',block=(1,1))
    case('M04','all-positive','clip_mean','全部正对：mean仍要求概率分配',block=(1,1))
    case('M05','rectangular','clip_mass','M=2,N=3，两方向分母不同',block=(1,2))
    case('M06','rectangular','clip_mean','矩形多正对均匀Q',block=(2,1))
    case('M07','ignored','clip_mass','已知不确定pair不参加候选与loss',block=(2,2))
    case('M08','orthogonal','clip_mass','单正对mass与single闭式一致',scale=ln3,block=(2,1))
    case('M09','orthogonal','clip_mean','单正对mean与single闭式一致',scale=ln3,block=(1,2))
    case('S01','orthogonal','sigmoid','逐对闭式四项除2',scale=2*ln3,bias=-ln3,block=(1,1))
    case('S02','asymmetric','sigmoid','非对称单正对，解析梯度和偏置',bias=-1,block=(2,2))
    case('S03','ignored','sigmoid','忽略pair loss/gradient为零，分母仍M',bias=-1,block=(2,1))
    case('S04','multi','sigmoid','多正对是显式标签扩展',bias=-1,block=(1,2))
    case('S05','rectangular','sigmoid','矩形教学扩展，分母M而非M*N',bias=-1,block=(2,2))
    case('S06','zero-cosine','sigmoid','N=3常数logit0，bias梯度1/2',block=(2,2))
    case('S07','zero-cosine','sigmoid','N=3常数最优bias近-ln2',bias=-math.log(2),block=(2,2))
    case('S08','single','sigmoid','N=1仅正对仍有非零loss',bias=-1,block=(1,1))
    case('S09','orthogonal','sigmoid','极端负logit稳定softplus',scale=1000,bias=-1000,block=(1,1))
    case('S10','no-positive','sigmoid','全负标签可计算，但不宣称能学会配对',block=(2,2))
    case('R01','candidates-two','retrieval','两候选分母3+1',scale=ln3,block=(1,1))
    case('R02','candidates-three','retrieval','加重复候选分母3+1+3；sigmoid单pair不变',scale=ln3,block=(1,2))
    case('R03','rectangular','retrieval','矩形检索双向概率；无虚构检索指标',block=(16,16))

    def bad(cid, name, edit, error, stage='validate'):
        f = deepcopy(fixtures['orthogonal']);edit(f);fixtures[name] = f
        case(cid,name,'clip_single',name,error=error,stage=stage)
    bad('E01','zero-vector',lambda f:f['images'][0].update(vector=[0,0]),'norm_too_small','normalize')
    bad('E02','below-threshold',lambda f:f['images'][0].update(vector=[9e-13,0]),'norm_too_small','normalize')
    bad('E03','boolean-vector',lambda f:f['images'][0].update(vector=[True,0]),'invalid_number')
    bad('E04','string-vector',lambda f:f['images'][0].update(vector=['1',0]),'invalid_number')
    bad('E05','ragged',lambda f:f['images'][0].update(vector=[1]),'invalid_shape')
    bad('E06','empty-vector',lambda f:f['images'][0].update(vector=[]),'invalid_shape')
    bad('E07','empty-images',lambda f:f.update(images=[]),'invalid_shape')
    bad('E08','different-widths',lambda f:f.update(texts=[{'id':'t0','vector':[1,0,0]},{'id':'t1','vector':[0,1,0]}]),'invalid_shape')
    bad('E09','empty-id',lambda f:f['images'][0].update(id=''),'invalid_id')
    bad('E10','duplicate-id',lambda f:f['images'][1].update(id='i0'),'duplicate_id')
    bad('E11','unknown-positive',lambda f:f.update(positives=[['missing','t0'],['i1','t1']]),'invalid_relation')
    bad('E12','duplicate-relation',lambda f:f['positives'].append(['i0','t0']),'duplicate_relation')
    bad('E13','relation-overlap',lambda f:f.update(ignored_pairs=[['i0','t0']]),'relation_overlap')
    bad('E14','ignored-row',lambda f:f.update(positives=[['i1','t1']],ignored_pairs=[['i0','t0'],['i0','t1']]),'empty_candidates')
    bad('E15','ignored-column',lambda f:f.update(positives=[['i1','t1']],ignored_pairs=[['i0','t0'],['i1','t0']]),'empty_candidates')
    bad('E16','number-range',lambda f:f['images'][0].update(vector=[1e301,0]),'number_range')
    bad('E17','boolean-version',lambda f:f.update(schema_version=True),'invalid_document')
    bad('E18','extra-key',lambda f:f.update(semantic_prediction='not accepted'),'invalid_document')
    raw = json.dumps(fixtures['orthogonal'],ensure_ascii=False)
    for cid, name, text, error, stage in [
        ('E19','duplicate-key',raw.replace('"schema_version": 1','"schema_version": 1, "schema_version": 1'),'duplicate_key','decode'),
        ('E20','nan',raw.replace('[1, 0]','[NaN, 0]',1),'nonfinite_json','decode'),
        ('E21','overflow-number',raw.replace('[1, 0]','[1e309, 0]',1),'invalid_number','validate'),
    ]:
        fixtures[name]=text+'\n';case(cid,name,'clip_single',name,error=error,stage=stage)
    case('E22','no-positive','clip_mass','clip目标缺正对',error='positive_coverage',stage='objective')
    case('E23','rectangular','clip_single','单正方阵目标拒绝矩形',error='single_positive_required',stage='objective')
    case('E24','multi','clip_single','单正目标拒绝多正标签',error='single_positive_required',stage='objective')
    for cid, kw in [
        ('E25',dict(scale=0)),('E26',dict(scale=-1)),('E27',dict(scale=True)),
        ('E28',dict(scale=1001)),('E29',dict(bias=1001)),('E30',dict(block=(0,2))),
        ('E31',dict(block=(True,2))),
    ]:
        case(cid,'orthogonal','clip_single','非法病例参数',error='invalid_case',**kw)
    case('E32','orthogonal','unknown','未知目标',error='invalid_case')

    for name, f in fixtures.items():
        write(LAB/'fixtures'/f'{name}.json',f,raw=isinstance(f,str))
    write(LAB/'cases.json',dict(schema_version=1,cases=cases))
    vector={'type':'array','minItems':1,'maxItems':16,'items':{'type':'number','minimum':-1e300,'maximum':1e300}}
    item={'type':'object','additionalProperties':False,'required':['id','vector'],'properties':{'id':{'type':'string','minLength':1},'vector':vector}}
    relation={'type':'array','items':{'type':'array','minItems':2,'maxItems':2,'prefixItems':[{'type':'string','minLength':1},{'type':'string','minLength':1}],'items':False},'uniqueItems':True}
    schema={'$schema':'https://json-schema.org/draft/2020-12/schema','title':'Lab99 authored vectors and pair relations','type':'object','additionalProperties':False,'required':['schema_version','images','texts','positives','ignored_pairs'],'properties':{'schema_version':{'type':'integer','const':1},'images':{'type':'array','minItems':1,'maxItems':16,'items':item},'texts':{'type':'array','minItems':1,'maxItems':16,'items':item},'positives':relation,'ignored_pairs':relation},'$comment':'Runtime additionally checks strict JSON duplicates/nonfinite, matching dimensions, unique IDs, cross references, relation overlap, candidate coverage, stable norm threshold and objective preconditions. The schema alone is not complete validation.'}
    write(LAB/'input.schema.json',schema)
    script=Path(__file__).read_bytes()
    write(LAB/'input-origin.json',dict(status='authored_inputs_not_model_outputs',generator='research/build-alignment-inputs-v1.py',generator_sha256=hashlib.sha256(script).hexdigest(),ln3=ln3,ln2=math.log(2),number_policy='JSON finite literals. Transcendental parameters are saved float64 approximations; reference interprets saved decimal literals.',fixtures=len(fixtures),cases=len(cases),complete=sum(c['expected_status']=='complete' for c in cases),rejected=sum(c['expected_status']=='rejected' for c in cases)))
    print(json.dumps(dict(fixtures=len(fixtures),cases=len(cases),complete=sum(c['expected_status']=='complete' for c in cases),rejected=sum(c['expected_status']=='rejected' for c in cases)),ensure_ascii=False))


if __name__ == '__main__':
    main()
