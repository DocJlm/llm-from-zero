"""Independent non-primary-fixture checks; never construct or score main candidates."""
import argparse
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction as F
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'labs/57-model-merging/mechanisms.py'
SOURCE_SHA = '2fb3df4f6343fb3e198d42f48eeba655d86750dae38b76cc2694a446995c2432'

# These private arithmetic examples are fixed before importing or executing Lab functions.
PRIVATE = {
    'network': ['2','-1','1','3','1/2','-1/3','3/2','-2','1/7'],
    'inputs': [['2/3','-4/5'],['-3/2','7/6'],['0','0']],
    'base3': ['11','-5','2'],
    'sources3': [['14','-4','0'],['8','-7','5'],['12','-1','-2']],
    'ties': [['4','-4','3','0','2','-1'],['-4','3','-2','0','0','1'],['0','1','0','0','-2','-1']],
    'disjoint': [['7','0','2','-2'],['-2','4','4','1'],['-1','2','-3','1']],
    'dare_delta': ['3','-2','1/2'], 'dare_drop': '2/5', 'dare_input': ['-1','1/2','2'],
    'hash_seed': 9927,
    'provenance_input': 'research/reading/merging-lab-design-fixture.json',
    'scope': 'Only provenance metadata from main fixture. No main parameter forward, merge, probability, metric, ranking, or selection.'
}


def fv(xs):
    return tuple(F(x) for x in xs)


def matrix_oracle(parameters, inputs):
    p, x = fv(parameters), fv(inputs)
    W, bias, v, out = ((p[:2],p[2:4]), p[4:6], p[6:8], p[8])
    hidden = [max(F(0), sum((weight*value for weight,value in zip(row,x)), offset)) for row,offset in zip(W,bias)]
    return sum((weight*value for weight,value in zip(v,hidden)), out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError('Preserve previous independent result')
    assert sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA, 'Source changed: re-read before testing'
    spec = importlib.util.spec_from_file_location('lab57_independent_target', SOURCE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    checks, observations = [], {}

    def check(name, condition, detail=None):
        if not condition:
            raise AssertionError(name)
        checks.append({'name':name,'passed':True,'detail':detail})

    def rejects(name, callback):
        try:
            callback()
        except ValueError:
            check(name, True)
        else:
            raise AssertionError('Expected rejection: '+name)

    p = PRIVATE['network']
    swapped = [p[i] for i in (2,3,0,1,5,4,7,6,8)]
    means = tuple((a+b)/2 for a,b in zip(fv(p),fv(swapped)))
    rows = []
    for index,x in enumerate(PRIVATE['inputs']):
        expected = matrix_oracle(p,x)
        check(f'nine_coordinate_named_matrix_{index}', m.forward(p,x) == expected)
        check(f'hidden_permutation_same_function_{index}', m.forward(swapped,x) == expected)
        rows.append({'x':x,'original':str(expected),'permuted':str(m.forward(swapped,x)),
                     'parameter_mean':str(m.forward(means,x))})
    check('same_function_not_equal_parameter_mean', any(r['original'] != r['parameter_mean'] for r in rows))
    observations['private_network'] = rows
    check('mean_TA_reciprocal_identity_private', m.task_arithmetic(PRIVATE['base3'],PRIVATE['sources3'],'1/3') == m.mean(PRIVATE['sources3']) == fv(['34/3','-4','1']))
    check('TA_scales_delta_not_base_private', m.task_arithmetic(PRIVATE['base3'],PRIVATE['sources3'],1) == fv(['12','-2','-1']))

    # A separate simple nonlinear example; neither endpoint is a main fixture model.
    pa = [2,0,0,0,0,0,3,0,0]
    pb = [-2,0,0,0,0,0,-3,0,0]
    sample = [{'id':'private','group':'g','x':['1','0'],'label':1}]
    result = m.evaluate(None,sample,ensemble=[pa,pb])
    check('ensemble_averages_logits_then_sigmoid', result['rows'][0]['logits'] == ['0','3']
          and m.forward(m.mean([pa,pb]),sample[0]['x']) == 0)
    probs = [m.probability_and_ce(m.forward(v,['1','0']),1)[0] for v in (pa,pb)]
    check('logit_ensemble_not_probability_average', abs(result['rows'][0]['probability_class1']-sum(probs)/2) > .1)
    check('exact_zero_margin_predicts_class_zero', m.evaluate([0]*9,[dict(sample[0],label=0)])['rows'][0]['prediction'] == 0)
    for z in (-1200,-2,0,2,1200):
        with localcontext() as ctx:
            ctx.prec=80
            for y in (0,1):
                # Decimal direct partition function, distinct from max/log1p implementation.
                expected = ((Decimal(1)+Decimal(z).exp()).ln()-Decimal(y*z))
                _, actual = m.probability_and_ce(z,y)
                check(f'stable_CE_decimal_z{z}_y{y}', abs(actual-float(expected)) < 1e-13)

    merged, trace = m.ties(PRIVATE['ties'],'1/2')
    check('TIES_private_six_coords_masks', trace['trim_masks'] == [[1,1,1,0,0,0],[1,1,1,0,0,0],[0,1,0,0,1,1]])
    check('TIES_private_zero_mass_and_denominators', merged == fv(['0','0','3','0','-2','-1'])
          and [c['denominator'] for c in trace['columns']] == [0,0,1,0,1,1])
    for keep in (0,1):
        values,mask = m.trim(PRIVATE['ties'][0],keep)
        check(f'trim_endpoint_{keep}', sum(mask) == 6*keep and values == (fv(PRIVATE['ties'][0]) if keep else (F(0),)*6))
    check('trim_floor_and_index_tie', m.trim(PRIVATE['ties'][0],'1/4')[1] == [1,0,0,0,0,0])
    values,columns=m.disjoint_mean(PRIVATE['disjoint'])
    check('minority_magnitude_wins_zeros_excluded', values == fv(['7','3','3','0']) and [c['denominator'] for c in columns] == [1,2,2,0])

    delta,drop,x=fv(PRIVATE['dare_delta']),F(PRIVATE['dare_drop']),fv(PRIVATE['dare_input'])
    distribution=[]
    for bits in product((0,1),repeat=3):
        probability=(1-drop)**sum(bits)*drop**(3-sum(bits))
        actual=m.dare(delta,drop,list(bits))
        expected=tuple(v*bit/(1-drop) for v,bit in zip(delta,bits))
        check('DARE_exact_mask_'+''.join(map(str,bits)), actual == expected)
        distribution.append((probability,actual,sum((a*b for a,b in zip(actual,x)),F(0))))
    expected_delta=tuple(sum((w*v[i] for w,v,_ in distribution),F(0)) for i in range(3))
    mean_z=sum((w*z for w,_,z in distribution),F(0))
    var_z=sum((w*(z-mean_z)**2 for w,_,z in distribution),F(0))
    check('DARE_weighted_expectation_not_uniform_mask_mean', sum(w for w,_,_ in distribution)==1 and expected_delta==delta and mean_z == -3)
    check('DARE_linear_variance_private', var_z == F(22,3))
    check('DARE_nonlinear_expectation_failure', drop*max(F(0),F(1))+(1-drop)*max(F(0),1-F(1)/(1-drop)) == F(2,5)
          and max(F(0),F(1)-1)==0)
    check('DARE_zero_drop_identity', m.dare(delta,0,[1,1,1])==delta)
    rejects('DARE_p1_rejected',lambda:m.dare(delta,1,[1,1,1]))
    rejects('DARE_p0_dropped_coordinate_rejected',lambda:m.dare(delta,0,[1,0,1]))
    masks={}
    for source in ('a','b','c'):
        keys=[f'lab57-dare-v1|{PRIVATE["hash_seed"]}|{source}|{coord}' for coord in m.COORDINATES]
        independent=[int(int(sha256(key.encode()).hexdigest()[:16],16) < (1<<63)) for key in keys]
        masks[source]=m.mask_for(PRIVATE['hash_seed'],source)
        check('private_hash_mask_'+source,masks[source]==independent and len(masks[source])==9)
    observations['DARE_private']={'drop':str(drop),'mean_delta':list(map(str,expected_delta)), 'linear_mean':str(mean_z),'linear_variance':str(var_z),'private_masks':masks}

    # Validate only loaded provenance; never pass main parameters to arithmetic or forward.
    provenance=json.loads((ROOT/PRIVATE['provenance_input']).read_text(encoding='utf-8'))
    m.validate_models(provenance)
    changed=deepcopy(provenance)
    changed['source_models'][0]['base_identity_sha256']='0'*64
    rejects('wrong_base_identity_rejected',lambda:m.validate_models(changed))
    changed=deepcopy(provenance)
    changed['source_models'][0]['coordinate_order'][0]='not_W00'
    rejects('wrong_coordinate_semantics_rejected',lambda:m.validate_models(changed))
    changed=deepcopy(provenance)
    changed['source_models'][0]['training_performed']=True
    rejects('false_training_claim_rejected',lambda:m.validate_models(changed))
    changed=deepcopy(provenance)
    changed['source_models'][0]['origin']='externally_trained_claim'
    changed['source_models'][0]['unexpected']='accepted_by_partial_helper'
    m.validate_models(changed)
    observations['helper_boundary']={'validate_models_accepts_changed_origin_and_extra_field':True,
       'full_fixture_SHA_would_change':m.digest(changed)!=m.digest(provenance),
       'interpretation':'Partial helper only; load_fixture exact byte SHA protects approved main input. Saved external records must independently bind/check schema and identity. Not proof of current protocol vulnerability.'}
    for value in (True,.5,'1/0','NaN'):
        rejects('non_rational_or_boolean_'+repr(value),lambda v=value:m.q(v))
    payload={'status':'passed','check_count':len(checks),'checks':checks,'private_inputs':PRIVATE,'observations':observations,
       'source':{'path':SOURCE.relative_to(ROOT).as_posix(),'sha256':SOURCE_SHA},
       'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),
       'scope':'No main-fixture candidate construction, forward, score, ranking, selection or holdout evaluation. Only independent private arithmetic/forward examples and main provenance metadata validation.'}
    if args.output:
        with args.output.open('x',encoding='utf-8') as handle:
            json.dump(payload,handle,ensure_ascii=False,indent=2)
            handle.write('\n')
    print(json.dumps({'status':'passed','checks':len(checks),'source_sha256':SOURCE_SHA}))


if __name__=='__main__':
    main()
