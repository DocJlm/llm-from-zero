"""Execute the two printed snippets and independently check chapter arithmetic."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
CHAPTER=ROOT/'research/reading/preference-drafts/preferences-and-reward-models.md'
OUT=ROOT/'research/reading/reward-intro-author-checks.json'

def digest(path): return sha256(path.read_bytes()).hexdigest()

def main():
    raw=CHAPTER.read_text(encoding='utf-8')
    result_path=ROOT/'research/reading/reward-intro-results.json'
    result=json.loads(result_path.read_text(encoding='utf-8'))
    checks=[]
    def check(name,condition,value=None):
        assert condition,name
        checks.append({'name':name,'passed':True,'value':value})
    def near(a,b,tolerance=1e-12): return math.isclose(a,b,rel_tol=0,abs_tol=tolerance)
    check('fixture_identity',digest(ROOT/'research/reading/reward-intro-fixture.json')==result['fixture_sha256'])
    check('experiment_identity',digest(ROOT/'research/reward-intro-experiment.py')==result['experiment_sha256'])
    check('recorded_experiment_scope',result['passed'] and len(result['checks'])==20 and all(c['passed'] for c in result['checks']) and len(result['finite_differences'])==13)
    blocks=re.findall(r'^```python\n(.*?)^```',raw,re.S|re.M)
    check('two_printed_python_blocks',len(blocks)==2)
    printed=[]
    expected=[['0.622459 0.474077','[-0.755081, -0.377541]','[-0.075508, -0.037754]','[0.075508, 0.037754]'],
              ['0.527603 0.478731','[0.247246, 0.153516]']]
    for i,code in enumerate(blocks):
        namespace={'__name__':'__printed_example__'}
        output=io.StringIO()
        with redirect_stdout(output): exec(compile(code,f'chapter-block-{i+1}','exec'),namespace)
        lines=output.getvalue().strip().splitlines()
        check(f'printed_block_{i+1}_output',lines==expected[i],lines)
        printed.append({'index':i+1,'code_sha256':sha256(code.encode()).hexdigest(),'stdout':output.getvalue()})
        if i==0:
            check('single_block_matches_frozen_result',near(namespace['loss'],result['single_A_B']['loss']) and all(near(a,b) for a,b in zip(namespace['grad_w'],result['single_A_B']['gradients']['w'])))
        else:
            check('grouped_block_matches_frozen_result',near(namespace['before'],result['grouped_before']['loss']) and near(namespace['after'],result['grouped_after']['loss']) and all(near(a,b) for a,b in zip(namespace['w'],result['after_state']['w'])))
    check('six_answers',len(re.findall(r'<summary>查看解答</summary>',raw))==6 and len(re.findall(r'^### [1-6]\. ',raw,re.M))==6)
    # Exercises are recomputed without importing the author's reward implementation.
    probability=lambda z: 1/(1+math.exp(-z))
    nll=lambda z: math.log1p(math.exp(-z))
    check('exercise_2_translation_and_scale',round(probability(1),6)==.731059 and round(nll(1),6)==.313262 and (102-101)==1 and round(probability(2),6)==.880797 and round(nll(2),6)==.126928)
    e=probability(.5)-1
    check('exercise_3_full_gradients', [round(e*2,6),round(e,6)]==[-.755081,-.377541] and [round(e*.2,6),round(e*.1,6)]==[-.075508,-.037754] and e-e==0 and [round(probability(.5)*2,6),round(probability(.5),6)]==[1.244919,.622459])
    check('exercise_4_group_weighting',(1+3)/2==2 and (1+1+1+3)/4==1.5 and math.comb(9,2)==36)
    q=.75; z=math.log(q/(1-q))
    p=.63
    four=(-3*math.log(p)-math.log1p(-p))/4
    soft=-q*math.log(p)-(1-q)*math.log1p(-p)
    check('exercise_5_soft_labels',round(z,6)==1.098612 and near(probability(z),q) and near(four,soft),{'optimal_log_odds':z,'four_equals_soft_at_p':p})
    calibration=[]
    for p in [.8,.99]:
        calibration.append({'nll':-(8*math.log(p)+2*math.log1p(-p))/10,'brier':(8*(p-1)**2+2*p*p)/10})
    check('exercise_6_calibration',[round(r['nll'],6) for r in calibration]==[.500402,.929074] and [round(r['brier'],4) for r in calibration]==[.16,.1961],calibration)
    check('candidate_center',near(sum(result['grouped_before']['rewards'].values())/5,.7))
    check('documented_probe_rounded_values',round(result['length_probe']['before']['probability_left'],4)==.4256 and round(result['length_probe']['after']['probability_left'],4)==.3589 and round(result['length_probe']['before']['loss'],4)==.8544 and round(result['length_probe']['after']['loss'],4)==1.0247)
    check('existing_prerequisite_paths',all((ROOT/f'docs/zh-cn/course/10-finetuning/{name}.md').is_file() for name in ['choosing-adaptation','chat-templates-and-labels']))
    check('stable_metadata_and_no_unassigned_lab','id: course-preferences-reward-models' in raw and 'order: 1006' in raw and 'Lab54' not in raw and 'labs/' not in raw)
    report={'schema':'reward-intro-author-checks-v1','passed':True,'check_count':len(checks),'checks':checks,'printed_blocks':printed,
            'chapter_sha256':digest(CHAPTER),'experiment_result_sha256':digest(result_path),'checker_sha256':digest(Path(__file__)),
            'scope':'Two printed Python blocks executed; six answer structures and numerical answers 2-6 independently checked. Answer 1 and qualitative limits read manually. Original 20-check/13-FD suite not rerun. No LLM, website or GPU acceptance.'}
    encoded=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if OUT.exists(): assert OUT.read_text(encoding='utf-8')==encoded,'Preserve existing differing author report'
    else: OUT.write_text(encoded,encoding='utf-8')
    print(json.dumps({'passed':True,'checks':len(checks),'printed_python_blocks':len(blocks),'chapter_sha256':digest(CHAPTER)},ensure_ascii=False))

if __name__=='__main__': main()
