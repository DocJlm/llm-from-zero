"""Original finite/analytic checks of adopted concepts, not Cola model runs.

All examples below are authored for this book. No upstream code or weights run.
Source discussion: Cola v1 A/B (ELBO/CNF), D/E (minima/rate/null), G/H (schedule).
"""
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys

D = Path(__file__).resolve().parent
out = D / sys.argv[1]
assert not out.exists(), 'Refuse overwriting evidence'
results = {}
checks = 0


def close(a, b, tol=1e-11):
    global checks
    assert math.isclose(float(a), float(b), abs_tol=tol, rel_tol=tol), (a, b)
    checks += 1


def kl(q, p):
    return math.fsum(float(a) * math.log(float(a / b)) for a, b in zip(q, p) if a)


def entropy(p):
    return -math.fsum(float(x) * math.log(float(x)) for x in p if x)


# 1. v(z,t)=a*z. z1=exp(a)*z0, so p0=N(0,exp(-2a)).
rows = []
for a in [-1.0, 0.0, .7]:
    for z0 in [-2.0, 0.0, .5]:
        z1 = math.exp(a) * z0
        transported = -.5 * (z1*z1 + math.log(2*math.pi)) + a
        sigma = math.exp(-a)
        direct = -math.log(sigma * math.sqrt(2*math.pi)) - .5 * (z0/sigma)**2
        close(transported, direct)
        rows.append({'a':a, 'z0':z0, 'transport_logp':transported, 'direct_normal_logp':direct})
results['cnf_sign_9_cases'] = rows

# 2. Decoder emits 甲 with probability one for both latents.
# Bad q changes ELBO but leaves the normalized generative marginal unchanged.
pz, qz = [F(99,100), F(1,100)], [F(1,100), F(99,100)]
marginal = sum(pz)
elbo = -kl(qz, pz)
close(marginal, 1)
close(-elbo, kl(qz, pz))
assert elbo < -4 and math.exp(-elbo) > 80
results['perfect_marginal_bad_elbo'] = {'true_probability':1, 'true_ppl':1,
    'elbo':elbo, 'elbo_ppl':math.exp(-elbo), 'inference_gap':kl(qz,pz)}

# 3. Two normalized joint models with X independent of Z and a fixed encoder.
# A fits pdata, B fits the encoder; no model attains both minima.
data, encoder = [F(1,2)]*2, [F(99,100), F(1,100)]
models = [([F(1,2)]*2, [F(1,100), F(99,100)]),
          ([F(99,100), F(1,100)], encoder)]
rows = []
for px, pz in models:
    close(sum(x*z for x in px for z in pz), 1)
    mismatch, gap = kl(data, px), kl(encoder,pz)
    direct_negative_elbo = -math.fsum(float(data[x]*encoder[z]) *
        math.log(float(px[x]*pz[z]/encoder[z])) for x in range(2) for z in range(2))
    close(direct_negative_elbo, entropy(data)+mismatch+gap)
    rows.append({'model_kl':mismatch,'inference_gap':gap,'sum':mismatch+gap,
                 'direct_negative_elbo':direct_negative_elbo})
separate = min(r['model_kl'] for r in rows)+min(r['inference_gap'] for r in rows)
joint = min(r['sum'] for r in rows)
comparison = kl(data,[F(9,10),F(1,10)])
assert separate < comparison < joint
results['infimum_of_sum'] = {'models':rows, 'sum_of_separate_minima':separate,
    'minimum_of_sum':joint, 'comparison_exact_nll_excess':comparison,
    'scope':'Counterexample to the general D.8/D.9 criterion, not a fit to actual Cola.'}

# 4. Erasure channel: reveal X with probability a, else emit one shared symbol.
# Under unrestricted encoder/decoder and full-text log loss, I=a*H and D=(1-a)*H.
rows = []
for data in [[F(1,2),F(1,4),F(1,4)], [F(3,4),F(1,4)]]:
    h = entropy(data)
    for a in [F(0),F(1,4),F(1,2),F(1)]:
        joint_xz = {(x, -1):p*(1-a) for x,p in enumerate(data)}
        joint_xz.update({(x,x):p*a for x,p in enumerate(data)})
        z_mass = {}
        for (_,z), p in joint_xz.items(): z_mass[z] = z_mass.get(z,F(0))+p
        information = math.fsum(float(p)*math.log(float(p/(data[x]*z_mass[z])))
                                 for (x,z),p in joint_xz.items() if p)
        distortion = -math.fsum(float(p)*math.log(float(p/z_mass[z]))
                                for (x,z),p in joint_xz.items() if p)
        close(information, float(a)*h)
        close(distortion, h-information)
        rows.append({'data':[str(p) for p in data], 'reveal':str(a), 'H':h,
                     'I':information, 'D':distortion})
results['unrestricted_logloss_rate_8_cases'] = rows

# 5. Independent Gaussian coordinates Z_i~N(i,1) give local expected loss
# E[(delta-Z_i)^2]=(delta-i)^2+1. No cross-coordinate term or shared factor.
rows=[]
grid = [F(i,2) for i in range(-8,25)]
for d in [1,2,4,8]:
    score = {delta:-sum((delta-i)**2+1 for i in range(d))/d for delta in grid}
    found = max(score,key=score.get)
    close(found,F(d-1,2))
    rows.append({'d':d,'optimal_shift':str(found),'mechanism':'independent heterogeneous local means'})
assert len({r['optimal_shift'] for r in rows})==4
results['separable_heterogeneous_shift'] = rows

# 6. A valid joint-minus-prefix example with length-dependent variational q.
# Latent independent of text: P(prefix)=1/2, P(response|prefix)=1/4.
pz = [F(1,100),F(99,100)]
q_prefix = [F(99,100),F(1,100)]
full_exact, prefix_exact = math.log(1/8),math.log(1/2)
full_bound, prefix_bound = full_exact, prefix_exact-kl(q_prefix,pz)
plug = full_bound-prefix_bound
close(full_exact-prefix_exact,math.log(1/4))
assert full_bound <= full_exact and prefix_bound <= prefix_exact and plug > 0
results['conditional_plugin_not_bound'] = {'true_conditional':.25,
    'joint_elbo':full_bound, 'prefix_elbo':prefix_bound,
    'plugin_log_score':plug,'exp_plugin':math.exp(plug)}

# 7. A one-sample ELBO/IWAE realization need not itself be a lower bound.
q, p = [F(9,10),F(1,10)], [F(1,2)]*2
weights = [F(1,2)*pi/qi for pi,qi in zip(p,q)]
expected_log = math.fsum(float(qi)*math.log(float(w)) for qi,w in zip(q,weights))
close(sum(qi*w for qi,w in zip(q,weights)), F(1,2))
close(expected_log, math.log(.5)-kl(q,p))
assert max(weights)>1 and expected_log<math.log(.5)
results['finite_sample_bound_caution'] = {'K':1,'weights':[str(w) for w in weights],
    'true_probability':.5,'expected_log_weight':expected_log,
    'largest_sample_log_weight':math.log(float(max(weights)))}

# 8. lambda=-t-t^2, original-time error squared=(1+2t)^2.
# After transforming BOTH output velocity and time measure, w_eff=sqrt(1-4lambda).
n=20000
original = math.fsum((1+2*(i+.5)/n)**2 for i in range(n))/n
transformed = math.fsum(math.sqrt(1-4*(-2+2*(i+.5)/n)) for i in range(n))*2/n
close(original,13/3,1e-8)
close(transformed,13/3,1e-8)
close(original,transformed,1e-8)
results['nonlinear_time_reparameterization'] = {'midpoint_intervals':n,
    'original_time_integral':original,'logsnr_time_integral':transformed,
    'analytic':13/3,'wrong_uniform_logsnr_weight':2,
    'wrong_sampling_density_only':1}

# 9. Gaussian KL, covariance orientation, and aggregate logSNR definitions.
same_mean_covariance_kl = .5*(100+F(1,100)-2)
close(same_mean_covariance_kl,49.005)
aggregate = math.log((1+9)/(1+3))
mean_log = (math.log(1/1)+math.log(9/3))/2
assert not math.isclose(aggregate,mean_log)
fixed_t = 1/(1+math.exp(-1))
results['geometry_and_logsnr'] = {'q_covariance_diagonal':[1,100],
    'p_covariance_diagonal':[100,1], 'same_mean_kl':float(same_mean_covariance_kl),
    'log_ratio_of_mean_powers':aggregate,'mean_of_log_ratios':mean_log,
    'logitnormal_mu1_sigma0_point_mass':fixed_t}

# 10. Exact finite Hutchinson trace average, not a trained vector field.
A = [[1,2],[3,4]]
samples=[]
for e0 in [-1,1]:
    for e1 in [-1,1]:
        e=[e0,e1]
        samples.append(sum(e[i]*A[i][j]*e[j] for i in range(2) for j in range(2)))
close(sum(samples)/len(samples),5)
results['hutchinson_four_sign_vectors'] = {'samples':samples,'mean':5,'trace':5}

# 11. Arithmetic of explicitly transcribed source values; no digitized curves.
close(512*1408,720896)
close(100278*2048*2,410738688)
close(100278*1536*2,308054016)
reference_scores=[50.8,19.3,23,10.7,19.3,28.4,30.9,30.77]
average=math.fsum(reference_scores)/8
close(average,26.64625)
low_fixed=math.fsum([29.5,7.8,17.5])/3
low_learned=math.fsum([32.6,7.9,16.2])/3
high_fixed=math.fsum([33.8,8,23.6])/3
high_learned=math.fsum([34.6,10.1,21.6])/3
close(low_learned-low_fixed,19/30)
close(high_learned-high_fixed,.3)
results['source_arithmetic']={'readme_eight_scores':reference_scores,'macro_average':average,
    'rounded':round(average,2),'table3_learned_minus_fixed15_pp':
    [low_learned-low_fixed,high_learned-high_fixed], 'tokens_per_step':512*1408}

payload={'status':'passed','groups':len(results),'numeric_identity_checks':checks,
         'scope':'Original analytic and finite examples; zero neural training/inference.',
         'results':results}
out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'status':'passed','groups':len(results),'numeric_identity_checks':checks},ensure_ascii=False))
