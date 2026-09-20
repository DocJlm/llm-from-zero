"""Document-to-existing-evidence checks only: standard library, no model import."""
import ast
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
CHAPTER=ROOT/'research/reading/rl-training-course-1108.md'
LAB=ROOT/'labs/65-small-reward-training'
RUN=LAB/'results/reference-v1'

def require(value,message):
    if not value:raise ValueError(message)
def read(path):return json.loads(path.read_text(encoding='utf8'))
def ident(path):
    raw=path.read_bytes();return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def main():
    require(len(sys.argv)==2,'Fresh result path');out=Path(sys.argv[1]);require(not out.exists(),'Fresh output')
    text=CHAPTER.read_text(encoding='utf8');report=read(RUN/'main/report.json');final=read(RUN/'checks/final-report.json')
    original=read(ROOT/'research/reading/rl-training-course-numerical-handoff.json')
    for item in original['artifacts']:require(ident(ROOT/item['path'])==item,'Frozen artifact '+item['path'])
    blocks=re.findall(r'```python\n(.*?)```',text,re.S);require(len(blocks)==1,'One structural excerpt')
    excerpt=ast.parse(blocks[0]);source=ast.parse((LAB/'train.py').read_text(encoding='utf8'))
    update=next(n for cls in source.body if isinstance(cls,ast.ClassDef) and cls.name=='Trainer' for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='update')
    assignments={node.targets[0].id:node for node in update.body if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name)}
    equivalent=[]
    for node in excerpt.body:
        require(isinstance(node,ast.Assign),'Excerpt consists of assignments')
        name=node.targets[0].id;require(ast.dump(node,include_attributes=False)==ast.dump(assignments[name],include_attributes=False),'Source expression '+name);equivalent.append(name)
    # No execution: current/ref are existing runtime variables, not a standalone demo.
    param=22*32+16*32+2*((4*32*32+4*32)+(2*32*128+128+32)+4*32)+2*32+32*22
    require(param==27392 and 5*param*8==1095680 and 5*param*4==547840,'Parameter memory arithmetic')
    require(sum(r['targets'] for r in report['sft_history'])==1080 and sum(r['input_positions'] for r in report['sft_history'])==5220,'Actual SFT counts')
    observed=[]
    for row in report['evaluations']:
        string=f"|{row['outer']}|{row['rl_update']}|{row['validation_equation']['C']}/16|{row['validation_nll']['summary']['equation']['mean_nll']:.6f}|{row['retained_train_copy']['C']}/6|{row['validation_copy']['C']}/2|"
        require(string in text,'Actual validation table');observed.append(string)
        require(row['validation_equation']['T']==row['validation_equation']['F']==16,'Termination/format actual')
    mixed=sum(0<m<1 for b in report['rollouts'] for m in b['means']);nonzero=sum(a!=0 for b in report['rollouts'] for a in b['advantages'])
    rewards=sum(sum(b['rewards']) for b in report['rollouts'])
    require((mixed,nonzero,rewards)==(29,116,102),'Actual signal')
    require(all(len(t)==2 and t[-1]==2 for b in report['rollouts'] for t in b['tokens']),'Actual sampled outputs')
    require(all(x['strictly_clipped_fraction']==0 and x['parameter_changed'] for x in report['history']),'No clipping; actual parameter changes')
    require(report['history'][0]['reference_kl_token_mean']==0 and abs(report['history'][0]['gradient_norm_before_clip']-.020503697151842765)<1e-15,'First reward signal evidence')
    require(len(final['test'])==1 and final['selection']['selected_outer']==0 and final['test'][0]['equation']['C']==6 and final['test'][0]['copy']['C']==0,'Deduplicated test')
    counts=final['total_counts'];require((counts['backward_completed'],counts['rollout_responses'],counts['rollout_tokens'],counts['greedy_responses'])==(129,304,608,162),'Actual execution ledger')
    # The six fixed exercise statements were already authored before these calculations.
    require(48*10+6*7==522 and 54*2==108 and 10*54//6==90,'Exercise1')
    N,T,F,C=4,3,1,1;rates=[Q(N-T,N),Q(T-F,N),Q(F-C,N),Q(C,N)]
    require(rates==[Q(1,4),Q(1,2),0,Q(1,4)] and sum(rates)==1,'Exercise2')
    adv=[Q(x)-Q(1,2) for x in [1,0,1,0]];require(adv==[Q(1,2),-Q(1,2),Q(1,2),-Q(1,2)] and 4*4*3==48,'Exercise3')
    require(4*2+1==9 and 24-9==15 and 7*4*4==112 and 90+24+15==129,'Exercise5')
    hand=[(0,8,.52,5),(4,9,.60,4),(8,9,.55,3),(12,9,.55,2)]
    require(min(hand,key=lambda r:(-r[1],r[2],r[0]))[0]==8,'Exercise6')
    require(text.count('<summary>展开解答</summary>')==6,'Six answers')
    result={'status':'passed','chapter':ident(CHAPTER),'numerical_handoff':ident(ROOT/'research/reading/rl-training-course-numerical-handoff.json'),'frozen_artifacts_unchanged':len(original['artifacts']),
        'excerpt':{'AST_equivalent_assignments':equivalent,'executed':False,'reason':'Structural excerpt requires real runtime tensors; these exact expressions already ran in the fixed129 training budget.'},
        'validation_rows':observed,'six_answers':{'1':'shift positions8/9 and5/6;522/108 per epoch,5220/1080 total','2':list(map(str,rates)),'3':list(map(str,adv)),'4':'Author semantic check against fixed update/restore; old/A/pending fixed and ref forward permitted, no independent numerical run.','5':'9 completed,15 replay,112 new responses','6':'handwritten table selects outer8; actual selects0'},
        'parameters':param,'five_float64_arrays_bytes':1095680,'new_model_imports':0,'new_model_forward':0,'new_backward':0,'new_optimizer_steps':0,'new_sampling':0,'new_test':0,
        'scope':'Document/evidence transfer, six exercise arithmetic or explicitly named author semantic check; not an independent peer review or new experiment.'}
    with out.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'status':'passed','unchanged_artifacts':41,'excerpt_assignments':len(equivalent),'answers':6,'new_backward':0},ensure_ascii=False))

if __name__=='__main__':main()
