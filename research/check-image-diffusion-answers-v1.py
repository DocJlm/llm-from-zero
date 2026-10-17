"""Read back accepted arithmetic and check new worked-answer calculations only."""
from pathlib import Path
from fractions import Fraction as F
from datetime import datetime, timezone
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/image-diffusion-answers-arithmetic-v1.json'
assert not OUT.exists()
sources = {}
checks = []


def identity(path):
    b = (ROOT / path).read_bytes()
    r = {'path': path, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    sources[path] = r
    return r


def read(path):
    identity(path)
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def eq(name, actual, expected, tolerance=1e-12):
    passed = abs(float(actual) - float(expected)) <= tolerance
    checks.append({'name': name, 'actual': float(actual), 'expected': float(expected), 'absolute_tolerance': tolerance, 'passed': passed})


candidate = identity('research/reading/multimodal-image-diffusion-course-candidate.md')
static = read('research/image-diffusion-candidate-static-v7.json')
assert candidate == static['candidate']
a = {k: read(f'labs/108-image-diffusion/results/first-run-v1/cases/{k}.json')['actual'] for k in ['A03','A04','A10','A12']}
eq('E1 combined noise from saved A03', a['A03']['path_combined_noise'], F(-9,50))
eq('E1 standardized noise from saved A03', a['A03']['standard_noise'], -3/(2*math.sqrt(41)))
eq('E1 Markov covariance from saved A04', a['A04']['markov_covariance'], F(36,125))
eq('E1 shared-noise covariance from saved A04', a['A04']['shared_noise_covariance'], 9*math.sqrt(41)/125)
eq('E1 independent covariance from saved A04', a['A04']['independent_marginals_covariance'], 0)

# New exercise: compute posterior by normalizing the two likelihoods, not tanh.
posterior = []
for v in [0, 9/20, -9/20]:
    likelihood = [math.exp(-((v-0.8*x)/0.6)**2/2) for x in [-1,1]]
    weights = [q/sum(likelihood) for q in likelihood]
    eps = [(v-0.8*x)/0.6 for x in [-1,1]]
    xmean = sum(w*x for w,x in zip(weights,[-1,1]))
    emean = sum(w*z for w,z in zip(weights,eps))
    risk = sum(w*(z-emean)**2 for w,z in zip(weights,eps))
    t = math.tanh(20*v/9)
    eq(f'E2 posterior x mean v={v}', xmean, t)
    eq(f'E2 posterior noise mean v={v}', emean, (v-0.8*t)/0.6)
    eq(f'E2 minimum conditional MSE v={v}', risk, 16/9*(1-t*t))
    shifted_risk = sum(w*(z-(emean+0.2))**2 for w,z in zip(weights,eps))
    eq(f'E2 excess risk v={v}', shifted_risk-risk, 0.04)
    posterior.append({'observation':v,'p_plus_one':weights[1],'x_conditional_mean':xmean,'noise_conditional_mean':emean,'minimum_noise_MSE':risk})

eq('E3 small-variance KL saved A12', a['A12']['posterior_mean_kl_term'], F(25,128))
eq('E3 large-variance mean term saved A12', a['A12']['beta_mean_kl_term'], F(625,5248))
eq('E3 large-variance constant saved A12', a['A12']['beta_variance_kl_term'], (math.log(41/25)+25/41-1)/2)
# Two independent coordinates: derive mean differences then sum Gaussian KL.
beta, alpha, abar, variance = F(9,25), F(16,25), F(256,625), F(9,41)
coefficient_squared = beta**2 / (alpha*(1-abar))
coordinate_kl = [coefficient_squared*e*e/(2*variance) for e in [F(1,2), F(-1)]]
assert sum(coordinate_kl) == F(125,128)
eq('E3 two-coordinate KL sum', sum(coordinate_kl), F(125,128), 0)
eq('E3 mean differs by D', sum(coordinate_kl)/2, F(125,256), 0)

bins = a['A10']['bins']
selected_bins = [bins[i] for i in [0,127,128,255]]
for i, expected in [(0,0.159606019),(127,0.003128927),(128,0.003128927),(255,0.159606019)]:
    eq(f'E4 saved bin {i} versus printed approximation', bins[i]['probability'], expected, 5e-10)
display_input = [F(-6,5), F(-1,255), F(1,255), F(6,5)]
display = [round(min(F(1),max(F(0),(x+1)/2))*255) for x in display_input]
assert display == [0,127,128,255]
eq('E4 narrow normal density', 1/(0.001*math.sqrt(2*math.pi)), 398.9, 0.05)

ddim = read('labs/108-image-diffusion/results/ddim-arithmetic-first-v1/result.json')
updates = {r['id']:r for r in ddim['scalar_updates']}
for key, expected in [('deterministic',0.55),('posterior_noise',31/64+math.sqrt(63)/32),
                      ('clipped_original_epsilon',0.2),('clipped_rederived_epsilon',1.1)]:
    eq('E5 saved '+key, updates[key]['result'], expected)
eq('E5 saved stochastic variance', updates['posterior_noise']['sigma_squared'], F(63,256), 0)
eq('E5 saved stochastic direction', updates['posterior_noise']['direction'], F(27,80))

design = read('labs/108-image-diffusion/results/d-design-first-v1/result.json')
dchecks = {c['name']:c for c in design['checks']}
eq('E6 saved correct gradient', F(dchecks['weighted-DDP-equals-flat-target']['flat']), F(21,5), 0)
eq('E6 saved rank-mean error', F(dchecks['unweighted-rank-means-differ']['wrong']), F(19,4), 0)
eq('E6 saved micro-mean error', F(dchecks['unweighted-micro-means-differ']['wrong']), F(41,8), 0)
raw = ema = F(1,2)
history = []
for g in [F(21,5), F(-2)]:
    clipped = max(F(-1),min(F(1),g))
    raw -= F(1,10)*clipped
    ema = F(9,10)*ema+F(1,10)*raw
    history.append({'gradient_given':str(g),'clipped':str(clipped),'raw':str(raw),'EMA':str(ema)})
assert [(x['raw'],x['EMA']) for x in history] == [('2/5','49/100'),('1/2','491/1000')]
eq('E6 five dense states per rank', design['memory_formulas']['B2']['five_dense_states_bytes'], 20*50929, 0)
bplan = read('labs/108-image-diffusion/b-plan-v1.json')
training = [j for j in bplan['jobs'] if j['group']=='B01' and j['task']=='B2']
eq('E6 B2 all training presentations', sum(j['optimizer_updates']*j['batch'] for j in training), 384000, 0)
# Read the exact sampler field rather than inferring the subset from IDs.
generation = [j for j in bplan['jobs'] if j['group']=='B03' and j['task']=='B2']
assert len(generation) == 18
subset = [j for j in generation if j['sampler']=='ddim16']
assert len(subset) == 6
eq('E6 planned DDIM16 subset slots', sum(j['sample_count'] for j in subset), 5760, 0)
eq('E6 planned DDIM16 subset NFE', sum(j['sample_count']*j['nfe_per_sample'] for j in subset), 92160, 0)

report = {'scope':'selected worked-answer arithmetic and readback; not model runs, all-prose proof or chapter/site acceptance',
          'created_at':datetime.now(timezone.utc).isoformat(),'candidate':candidate,
          'checks':checks,'checks_count':len(checks),'passed':all(c['passed'] for c in checks),
          'posterior_density_route':posterior,'two_coordinate_KL_terms':[str(x) for x in coordinate_kl],
          'saved_decoder_bins':selected_bins,'display_input':[str(x) for x in display_input],'display_uint8':display,
          'new_given_SGD_EMA_history':history,'sources':list(sources.values()),
          'script':identity('research/check-image-diffusion-answers-v1.py'),
          'old_verifiers_reexecuted':False,'random_samples_models_training_GPU':False}
with OUT.open('x',encoding='utf-8') as f:
    json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
assert report['passed']
print(json.dumps({'checks':len(checks),'passed':report['passed'],'posterior':posterior,'SGD_EMA':history},ensure_ascii=False))
