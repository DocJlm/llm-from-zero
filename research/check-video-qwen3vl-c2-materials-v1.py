"""Validate authored C2 material identities and independent arithmetic; no upstream execution."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import ast

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/107-video-time-evidence'
OUT = ROOT / 'research/video-qwen3vl-c2-material-check-v1.json'


def identity(path):
    b=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main():
    if OUT.exists():
        raise SystemExit('Preserve prior check result.')
    inputs=json.loads((LAB/'qwen3vl-c2-inputs-v1.json').read_text(encoding='utf-8'))
    expected=json.loads((LAB/'qwen3vl-c2-expected-v1.json').read_text(encoding='utf-8'))
    videos={v['id']:v for v in inputs['videos']}
    checks=[]
    def check(name,condition):
        checks.append({'name':name,'passed':bool(condition)})
        if not condition:raise AssertionError(name)
    record={'scope':'Stdlib authored material checks only; no C2 processor/model/tokenizer execution',
            'C2_executed':False,'passed':False,'checks':checks}
    try:
        check('null_actual_results',inputs['actual_results'] is None and expected['actual_results'] is None)
        ids=[x['id'] for key in ['normal_cases','upstream_observations','project_rejections'] for x in inputs[key]]
        check('34_unique_cases',len(ids)==len(set(ids))==34)
        check('17_normal_cases',len(inputs['normal_cases'])==len(expected['expectations'])==17)
        check('3_upstream_observations',len(inputs['upstream_observations'])==3)
        check('14_project_rejections',len(inputs['project_rejections'])==len(expected['project_rejections'])==14)
        check('normal_expected_ids',{x['id'] for x in inputs['normal_cases']}==set(expected['expectations']))
        count=0
        for name,ref in expected['packing_references'].items():
            video=videos['raw16' if name=='raw16-selected' else name]
            selected=ref['selected_input_indices_after_padding']
            t,c,h,w=video['shape_TCHW'];gt,gh,gw=ref['video_grid_thw']
            check(name+'_shape',ref['packed_shape']==[gt*gh*gw,1536] and
                  gt==len(selected)//2 and gh==h//16 and gw==w//16 and
                  ref['llm_visual_positions']==gt*gh*gw//4)
            check(name+'_source_indices',all(0<=i<t for i in selected))
            all_equal=True
            for k,row in enumerate(ref['packed_values']):
                temporal_group=k//(gh*gw)
                spatial=k%(gh*gw)
                block,within=divmod(spatial,4)
                py=(block//(gw//2))*2+within//2
                px=(block%(gw//2))*2+within%2
                all_equal &= len(row)==1536 and ref['patch_coordinates'][k]==[temporal_group,py,px]
                for j,value in enumerate(row):
                    channel=j//512; rem=j%512
                    source_t=selected[temporal_group*2+rem//256]
                    source_y=py*16+(rem%256)//16
                    source_x=px*16+rem%16
                    recipe=video['recipe']
                    if recipe['kind']=='constant_rgb':
                        target=float(Fraction(2*recipe['rgb'][channel],255)-1)
                    else:
                        target=recipe['offset']+100000*source_t+10000*channel+100*source_y+source_x
                        all_equal &= 0<=target<2**24
                    all_equal &= value==target
                    count+=1
            check(name+'_every_scalar_inverse_coordinates',all_equal)
        check('all_172032_scalars',count==172032)
        e=expected['expectations']
        check('V01_48x1536',e['V01']['concatenated_shape']==[48,1536])
        check('V02_reordered_shapes',e['V02']['reference_packs']==['a4','b2','a4b'] and e['V02']['concatenated_shape']==[40,1536])
        check('V05_exact_linspace_arithmetic',[int(Fraction(15*i,3)) for i in range(4)]==e['V05']['sampled_indices'])
        check('P01_37_tokens_12_visual',len(e['P01']['rows'][0]['input_ids'])==37 and e['P01']['rows'][0]['video_token_count']==12)
        check('P02_55_and18',e['P02']['unpadded_row_lengths']==[55,18] and
              all(len(x['input_ids'])==55 for x in e['P02']['rows']) and sum(e['P02']['rows'][1]['attention_mask'])==18)
        special={'<|im_start|>':151644,'<|im_end|>':151645,'<|vision_start|>':151652,
                 '<|vision_end|>':151653,'<|video_pad|>':151656}
        vocab=json.loads((ROOT/'.references/multimodal-video/qwen3vl-contract-v1/model/vocab.json').read_text(encoding='utf-8'))
        inverse={v:k.replace('Ġ',' ').replace('Ċ','\n') for k,v in vocab.items()}
        inverse.update({v:k for k,v in special.items()})
        for case in ['P01','P02','P03','P04']:
            for n,row in enumerate(e[case]['rows']):
                active=[token for token,mask in zip(row['input_ids'],row['attention_mask']) if mask]
                text=''.join(inverse[token] for token in active)
                check(f'{case}_row{n}_declared_ids_decode_from_vocab',text==row['expanded_text'])
                check(f'{case}_row{n}_visual_spans',sum(active.count(token) for token in [151656])==row['video_token_count'] and
                    all(row['input_ids'][s['start']:s['end']]==[151656]*(s['end']-s['start']) for s in row['visual_spans']))
        check('T01_midpoints',[float(Fraction(0+4,20)),float(Fraction(10+10,20))]==e['T01']['timestamps'])
        check('T02_midpoints',[float(Fraction(0+4,40)),float(Fraction(10+14,40))]==e['T02']['timestamps'])
        check('P04_rounding_collision',[format(float(Fraction(202,2000)),'.1f'),format(float(Fraction(208,2000)),'.1f')]==['0.1','0.1'])
        check('I01_deltas',all(len(axis[0])==19 for axis in e['I01']['position_ids']) and
              max(max(axis[0]) for axis in e['I01']['position_ids'])+1-19==-6)
        check('I01_non_square_spatial_grid',e['I01']['position_ids'][1][0][2:8]==[2,2,2,3,3,3] and
              e['I01']['position_ids'][2][0][2:8]==[2,3,4,2,3,4])
        check('I02_left_right',all(e['I02'][s]['rope_deltas']==[[-6],[-14]] and
              all(len(row)==19 for axis in e['I02'][s]['position_ids'] for row in axis) for s in ['left','right']))
        axes=e['I03']['axis_per_frequency']
        check('I03_frequency_axis_counts',[axes.count(i) for i in range(3)]==[24,20,20])
        check('A01_group_means',e['A01']['grouped']==[[2.,3.,4.,5.]]*2+[[25.,35.,45.,55.]]*4)
        check('A01_first_group_invariant',e['A01']['grouped'][:2]==e['A01']['perturbed'][:2])
        d=next(x for x in inputs['normal_cases'] if x['id']=='D01')
        before=e['D01']['hidden_before'];after=e['D01']['hidden_after']
        check('D01_only_four_visual_changes',sum(before[b][p]!=after[b][p] for b in range(2) for p in range(5))==4 and
              all(before[b][p]==after[b][p] for b in range(2) for p in range(5) if not d['visual_mask'][b][p]))
        check('exception_contracts_explicit',all(o['expected_exception'] and o['message_contains'] for o in inputs['upstream_observations']))
        check('reject_operations_explicit',all(r['operation']=='set' and r['path'] and
              expected['project_rejections'][r['id']]['error_code']==r['expected_error_code'] for r in inputs['project_rejections']))
        ast.parse((LAB/'author_qwen3vl_c2_materials_v1.py').read_text(encoding='utf-8'))
        record.update(passed=True,full_reference_scalars_checked=count,
            files=[identity(LAB/name) for name in ['C2_QWEN3VL_SPEC_V1.md','author_qwen3vl_c2_materials_v1.py',
                                                  'qwen3vl-c2-inputs-v1.json','qwen3vl-c2-expected-v1.json']])
    except Exception as exc:
        record['error']=repr(exc)
        raise
    finally:
        OUT.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'checks':len(checks),'passed':record['passed'],'scalars':count,'C2_executed':False}))


if __name__=='__main__':main()
