"""Independently inspect saved outputs; do not rerun the calculator or alter inputs."""
from pathlib import Path
import hashlib,json,math

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'labs/108-image-diffusion/results/first-run-v1'
report=json.loads((OUT/'report.json').read_text(encoding='utf-8'))
for row in report['files']:
 b=(OUT/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
cases={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (OUT/'cases').glob('*.json')}
assert len(cases)==12 and all(r['status']=='computed' and r['verification']['passed'] for r in cases.values())
bins=cases['A10']['actual']['bins']
errors=[]
for row in bins[1:-1]:
 a,b=row['lower'],row['upper'];n=8;h=(b-a)/n
 density=lambda x:math.exp(-x*x/2)/math.sqrt(2*math.pi)
 integral=h/3*(density(a)+density(b)+math.fsum((4 if k%2 else 2)*density(a+k*h) for k in range(1,n)))
 error=abs(integral-row['probability']);assert error<1e-12
 errors.append(error)
assert abs(bins[0]['probability']-.5*math.erfc((254/255)/math.sqrt(2)))<1e-12
assert abs(bins[255]['probability']-bins[0]['probability'])<1e-12
freeze=json.loads((ROOT/'research/image-diffusion-a-implementation-freeze-v1.json').read_text(encoding='utf-8'))
for row in freeze['files']:
 b=(ROOT/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
result={'scope':'Read-only saved-result inspection;254 interior Gaussian bin probabilities checked by composite Simpson integration independently of erf/erfc calculation; tails checked separately',
 'first_run_files_verified':len(report['files'])+1,'normal_cases_inspected':len(cases),'quadrature_bins':len(errors),
 'quadrature_max_absolute_difference':max(errors),'tail_checks':2,'frozen_files_unchanged':len(freeze['files']),
 'passed':True,'calculator_rerun':False,'model_execution':False,
 'actual_report':{'path':'labs/108-image-diffusion/results/first-run-v1/report.json','sha256':hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest()}}
target=ROOT/'research/image-diffusion-a-saved-validation-v1.json';assert not target.exists()
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
