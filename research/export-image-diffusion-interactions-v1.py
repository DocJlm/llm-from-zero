"""Export selected saved observations for the browser; never rerun old labs."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
sources=[]
def identity(p):
 b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def read(p):
 sources.append(identity(p));return json.loads((ROOT/p).read_text(encoding='utf-8'))
base='labs/108-image-diffusion/results/'
a={n:read(base+f'first-run-v1/cases/{n}.json')['actual'] for n in ['A03','A04','A10']}
layout=read(base+'unet-layout-first-v1/layout.json')
model=read(base+'c-library-first-v1/model-structure.json')
times=read(base+'c-library-first-v1/scheduler-times.json')
ddim=read(base+'ddim-arithmetic-first-v1/result.json')
evaluation=read(base+'evaluation-arithmetic-first-v1/result.json')
resource=read(base+'d-design-first-v1/result.json')
profiles=read('labs/108-image-diffusion/d-profiles-v1.json')
answers=read('research/image-diffusion-answers-arithmetic-v1.json')
data={'scope':'authored deterministic interactions and selected saved observations; not live model measurements',
 'sources':sources,'forward_reference':a['A03'],'covariance_reference':a['A04'],
 'decoder_reference':a['A10']['bins'],'unet':{'trace':model['trace'],'parameters':layout['parameters'],
 'parameter_tensors':layout['parameter_tensors'],'skips':layout['skips_pushed'],
 'attentions':layout['attentions'],'parameters_by_stage':layout['parameters_by_stage']},
 'schedules':{k:times[k] for k in ['ddim50-trailing','ddim50-linspace','ddim333-trailing']},
 'sampler_reference':ddim['scalar_updates'],'evaluation_reference':{k:v for k,v in evaluation.items() if k not in ['checks','expected_rejections']},
 'models':profiles['models'],'resource_reference':resource['memory_formulas'],
 'posterior_reference':answers['posterior_density_route']}
out='docs/.vitepress/theme/data/image-diffusion-examples.json'
with (ROOT/out).open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
receipt={'scope':data['scope'],'sources':sources,'output':identity(out),'script':identity('research/export-image-diffusion-interactions-v1.py')}
with (ROOT/'research/image-diffusion-interaction-source-v1.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'sources':len(sources),'bytes':identity(out)['bytes'],'old_labs_executed':False}))
