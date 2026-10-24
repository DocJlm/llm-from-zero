"""Primary-paper arithmetic and authored counterexamples, no model execution."""
from pathlib import Path
from fractions import Fraction as F
from math import prod,exp,isclose
import json,hashlib
D=Path(__file__).resolve().parent
checks=[]
def check(name,actual,expected,scope):
    ok=isclose(float(actual),float(expected),rel_tol=1e-12,abs_tol=1e-12) if isinstance(actual,(int,float,F)) and isinstance(expected,(int,float,F)) else actual==expected
    checks.append({'name':name,'actual':str(actual) if isinstance(actual,F) else actual,'expected':str(expected) if isinstance(expected,F) else expected,'scope':scope,'passed':ok})
    assert ok,name
paper='paper/config arithmetic, not measured performance'
toy='original teaching counterexample, not author data or trained model'
check('AuK stride product',prod([2,2,2,3,4,5]),480,paper)
check('AuK latent rate',24000//480,50,paper)
check('AuK 8s waveform samples mono',8*24000,192000,paper)
check('AuK 8s latent positions',8*50,400,paper)
check('AuK one bf16 latent 8s bytes',400*64*2,51200,paper)
check('Foley 8s waveform samples per channel',8*48000,384000,paper)
check('Foley one bf16 latent 8s bytes',400*128*2,102400,paper)
check('AuK three frame lookahead ms',F(3,50)*1000,60,paper)
for n,expected in [(1,0),(4,12),(10,90)]:check(f'ordered distinct utterance pairs n={n}',n*(n-1),expected,paper)
ac=F(3,10);un=F(1,5)
check('full conditioning', (1-ac)*(1-un),F(14,25),paper)
check('acoustic dropped only',ac*(1-un),F(6,25),paper)
check('unconditional override',un,F(1,5),paper)
check('dropout partition', (1-ac)*(1-un)+ac*(1-un)+un,1,paper)
check('task mixture sum',sum(map(F,['28.10','23.02','23.17','21.75','3.96'])),100,paper)
check('utterance batch upper bound',256*24,6144,paper)
check('latent frame ceiling hours',F(256*10000,50*3600),F(128,9),paper)
check('fine-tune 2700 frames seconds',F(2700,50),54,paper)
check('VCTK test cases',500*8,4000,paper)
check('AuK head size',1536//24,64,paper)
check('Foley XXL head size',1536//12,128,paper)
check('Foley XL head size',1408//11,128,paper)
check('AuK FF width',1536*2,3072,paper)
check('NFE ratio, not wall clock',F(32,4),8,paper)
check('stage2 fake updates',2500*5,12500,paper)
check('speed 6s to 1.5x',F(6,1)/F(3,2),4,toy)
source='船停了';target='船又停了'
check('source utf8 byte count',len(source.encode()),9,toy)
check('target utf8 duration ratio',F(len(target.encode()),len(source.encode())),F(4,3),toy)
check('mixed script disproves character ratio',F(len('A船'.encode()),len('AB'.encode()))==F(len('A船'),len('AB')),False,toy)
# Original ordinal losses: relation means before weighting, then equal group weight.
relation_losses=[[1],[3,3,3],[5]];weights=[F(1,2),F(1),F(1,2)]
balanced=sum(w*F(sum(v),len(v)) for w,v in zip(weights,relation_losses))/sum(weights)
flat=sum(w*x for w,v in zip(weights,relation_losses) for x in v)/sum(w*len(v) for w,v in zip(weights,relation_losses))
check('relation balanced loss',balanced,3,toy)
# A non-symmetric example exposes the failure of averaging every pair directly.
relation_losses=[[1],[4,4,4],[5]]
balanced=sum(w*F(sum(v),len(v)) for w,v in zip(weights,relation_losses))/sum(weights)
flat=sum(w*x for w,v in zip(weights,relation_losses) for x in v)/sum(w*len(v) for w,v in zip(weights,relation_losses))
check('unequal relation balanced loss',balanced,F(7,2),toy)
check('unequal relation flat loss',flat,F(15,4),toy)
check('pair flattening changes intended loss',balanced!=flat,True,toy)
# Five rows: equal marginal means, different all-rubrics-pass rates.
a=[[1,1],[1,1],[0,0],[0,0]];b=[[1,0],[1,0],[0,1],[0,1]]
check('same rubric marginals',[sum(x[i] for x in a) for i in range(2)],[sum(x[i] for x in b) for i in range(2)],toy)
check('joint pass A',F(sum(all(x) for x in a),len(a)),F(1,2),toy)
check('joint pass B',F(sum(all(x) for x in b),len(b)),0,toy)
check('marginal product fails',F(1,2)*F(1,2) in [F(1,2),F(0)],False,toy)
# Re-evaluate recorded tables using arrows, never boldface or radar area.
names=['FoleyCrafter','V-AURA','Frieren','MMAudio','ThinkSound','HunyuanVideo-Foley']
tables={
'Kling':{'directions':[-1,-1,-1,1,1,-1,1,1,1,-1,1],'rows':[
[22.30,322.63,2.47,7.08,6.05,2.91,3.28,5.44,.22,1.23,.22],
[33.15,474.56,3.24,5.80,5.69,3.98,3.13,4.83,.25,.86,.13],
[16.86,293.57,2.95,7.32,5.72,2.55,2.88,5.10,.21,.86,.16],
[9.01,205.85,2.17,9.59,5.94,2.91,3.30,5.39,.30,.56,.27],
[9.92,228.68,2.39,6.86,5.78,3.23,3.12,5.11,.22,.67,.22],
[6.07,202.12,1.89,8.30,6.12,2.76,3.22,5.53,.38,.54,.24]]},
'VGGSound':{'directions':[-1,-1,-1,1,1,-1,1,1,1,-1,1],'rows':[
[20.65,171.43,2.26,14.58,6.33,2.87,3.60,5.74,.26,1.22,.19],
[18.91,291.72,2.40,8.58,5.70,4.19,3.49,4.87,.27,.72,.12],
[11.69,83.17,2.75,12.23,5.87,2.99,3.54,5.32,.23,.85,.11],
[7.42,116.92,1.77,21.00,6.18,3.17,4.03,5.61,.33,.47,.25],
[8.46,67.18,1.90,11.11,5.98,3.61,3.81,5.33,.24,.57,.16],
[11.34,145.22,2.14,16.14,6.40,2.78,3.99,5.79,.36,.53,.24]]},
'MovieGen':{'directions':[1,-1,1,1,1,-1,1,1,1,1],'rows':[
[6.27,2.72,3.34,5.68,.17,1.29,.14,3.36,3.54,3.46],
[5.82,4.30,3.63,5.11,.23,1.38,.14,2.55,2.60,2.70],
[5.71,2.81,3.47,5.31,.18,1.39,.16,2.92,2.76,2.94],
[6.17,2.84,3.59,5.62,.27,.80,.35,3.58,3.63,3.47],
[6.04,3.73,3.81,5.59,.18,.91,.20,3.20,3.01,3.02],
[6.59,2.74,3.88,6.13,.35,.74,.33,4.14,4.12,4.15]]}}
for key,expected in [('Kling',7),('VGGSound',4),('MovieGen',8)]:
 t=tables[key];wins=[i for i,d in enumerate(t['directions']) if t['rows'][-1][i]*d==max(row[i]*d for row in t['rows'])]
 t['foley_best_columns_zero_based']=wins
 check(key+' best columns, not significance test',len(wins),expected,paper)
check('AuK ZH plain CER lower baseline exists',.97<1.02,True,paper)
check('AuK ZH speed target error worse',10.57>6.36,True,paper)
check('AuK EN speed target error worse',11.96>5.92,True,paper)
check('AuK ZH volume target error worse',32.89>14.90,True,paper)
check('AuK EN volume target error worse',25.40>11.70,True,paper)
# Constant velocity exactly integrates across an uneven grid; reverse sign is essential.
grid=[F(0),F(1,10),F(1,3),F(1)];noise=F(-2);data=F(3);v=data-noise
forward=noise+sum((b-a)*v for a,b in zip(grid,grid[1:]))
reverse_grid=[1-t for t in grid]
reverse=noise+sum((b-a)*(-v) for a,b in zip(reverse_grid,reverse_grid[1:]))
check('authored forward path endpoint',forward,data,toy)
check('authored reversed coordinate endpoint',reverse,data,toy)
check('reverse time without velocity sign fails',noise+sum((b-a)*v for a,b in zip(reverse_grid,reverse_grid[1:])),-7,toy)
out={'scope':'standard-library arithmetic only','model_forward':0,'backward':0,'updates':0,'audio_listening':False,'checks':checks,'total':len(checks),'passed':all(c['passed'] for c in checks),'table_source':'Foley v1 p6 Tables1-3; visually cross-checked; MovieGen means ranked without asserting significance','table_model_order':names,'tables':tables,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
with (D/'arithmetic-results.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:out[k] for k in ['total','passed','model_forward','updates']}))
