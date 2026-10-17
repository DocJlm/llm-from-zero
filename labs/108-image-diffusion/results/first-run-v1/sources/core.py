"""Original finite scalar/array arithmetic. Never reads a reference or calls a model."""
import math

VERSION = 'image-diffusion-arithmetic-v1'


def schedule(betas):
    logs = [0.0]
    for b in betas:
        logs.append(logs[-1] + math.log1p(-b))
    return [math.exp(x) for x in logs], [-math.expm1(x) for x in logs], logs


def posterior(betas, t):
    abar, variance, logs = schedule(betas)
    b = betas[t-1]
    c0 = math.exp(logs[t-1]/2) * b / variance[t]
    ct = math.sqrt(1-b) * variance[t-1] / variance[t]
    return c0, ct, b * variance[t-1] / variance[t]


def normal_interval(lo, hi):
    root2 = math.sqrt(2)
    if lo >= 0:
        return .5 * (math.erfc(lo/root2) - math.erfc(hi/root2))
    if hi <= 0:
        return .5 * (math.erfc(-hi/root2) - math.erfc(-lo/root2))
    return .5 * (math.erf(hi/root2) - math.erf(lo/root2))


def calculate(c):
    op = c['op']
    if 'betas' in c:
        betas = c['betas']
        abar, variance, logs = schedule(betas)
    if op == 'one_step_moments':
        b = c['beta']
        return {'mean': math.sqrt(1-b)*c['x_previous'], 'variance': b,
                'wrong_variance_if_beta_multiplier': b*b}
    if op == 'forward_path':
        path, signal, noise = [c['x0']], [], []
        for b, z in zip(betas, c['noise']):
            signal.append(math.sqrt(1-b)*path[-1]); noise.append(math.sqrt(b)*z)
            path.append(signal[-1]+noise[-1])
        return {'path': path, 'signal_terms': signal, 'noise_terms': noise, 'supplied_noise': list(c['noise'])}
    if op == 'marginal':
        t = c['t']; coefficient = math.exp(logs[t]/2)
        result = {'array_index': t-1, 'alpha_bar': abar[t], 'signal_coefficient': coefficient,
                  'conditional_mean': coefficient*c['x0'], 'conditional_variance': variance[t]}
        if 'path_noise' in c:
            combined = 0.0
            for b, z in zip(betas[:t], c['path_noise']):
                combined = math.sqrt(1-b)*combined + math.sqrt(b)*z
            result.update(path_combined_noise=combined, standard_noise=combined/math.sqrt(variance[t]),
                          standard_noise_sign=0 if combined == 0 else (1 if combined>0 else -1),
                          standard_noise_squared=combined*combined/variance[t])
        return result
    if op == 'cross_time_covariance':
        s,t = c['times']
        covariance = math.exp((logs[t]-logs[s])/2)*variance[s]
        shared = math.sqrt(variance[s]*variance[t])
        return {'markov_covariance': covariance, 'shared_noise_covariance': shared,
                'shared_noise_covariance_squared': shared*shared, 'shared_noise_covariance_sign': 1,
                'independent_marginals_covariance': 0.0}
    if op == 'known_x0_posterior':
        a,b,v = posterior(betas,c['t'])
        return {'coef_x0':a, 'coef_xt':b, 'variance':v, 'mean':a*c['x0']+b*c['xt'], 'array_index':c['t']-1}
    if op == 'symmetric_binary_posterior':
        a,s,y = c['signal_coefficient'],c['noise_std'],c['observation']
        # Log odds for equally likely x0=-1/+1; stable logistic preserves tiny nonzero tails.
        odds = 2*(a/s)*(y/s)
        tail = math.exp(-abs(odds))
        if odds >= 0: probabilities=[tail/(1+tail), 1/(1+tail)]
        else: probabilities=[1/(1+tail), tail/(1+tail)]
        values = [-1.0,1.0]; noise = [(y-a*x)/s for x in values]
        mean = math.fsum(p*e for p,e in zip(probabilities,noise))
        return {'probabilities':probabilities,'x0_values':values,'corresponding_noise':noise,
                'x0_mean':math.fsum(p*x for p,x in zip(probabilities,values)), 'noise_mean':mean,
                'minimum_noise_mse':math.fsum(p*(e-mean)**2 for p,e in zip(probabilities,noise))}
    if op == 'stationary_gaussian_reverse':
        t=c['t']; b=betas[t-1]; pv=posterior(betas,t)[2]
        return {'mean':math.sqrt(1-b)*c['xt'],'reverse_variance':b,'marginal_variance_correct':(1-b)+b,
                'marginal_variance_wrong_posterior':(1-b)+pv,'marginal_variance_no_noise':1-b}
    if op == 'reverse_mean_clip':
        t=c['t']; x0=(c['xt']-math.sqrt(variance[t])*c['epsilon_prediction'])/math.exp(logs[t]/2)
        clipped=min(c['clip_range'][1],max(c['clip_range'][0],x0))
        a,b,v=posterior(betas,t)
        added=0.0 if t==1 else math.sqrt(v)*c['extra_noise']
        return {'array_index':t-1,'x0_unclipped':x0,'x0_clipped':clipped,
                'mean_unclipped':a*x0+b*c['xt'],'mean_clipped':a*clipped+b*c['xt'],
                'added_noise_term':added,'variance_policy':'known_x0_posterior_with_last_step_noise_mask'}
    if op == 'noise_mse':
        target,prediction=c['target'],c['prediction']; batch,width=len(target),len(target[0])
        diffs=[[p-e for p,e in zip(pr,tr)] for pr,tr in zip(prediction,target)]
        row_sums=[math.fsum(x*x for x in row) for row in diffs]; total=math.fsum(row_sums)
        return {'shape':[batch,width],'squared_error_sum':total,'per_sample_mse':[x/width for x in row_sums],
                'mse':total/(batch*width),'prediction_gradient':[[2*x/(batch*width) for x in row] for row in diffs]}
    if op == 'discrete_decoder':
        n=c['levels']; bins=[]
        for i in range(n):
            lo=-math.inf if i==0 else (2*i-n)/(n-1)
            hi=math.inf if i==n-1 else (2*i-n+2)/(n-1)
            prob=normal_interval((lo-c['mean'])/c['std'],(hi-c['mean'])/c['std'])
            bins.append({'pixel':i,'lower':'-inf' if i==0 else lo,'upper':'+inf' if i==n-1 else hi,'probability':prob})
        return {'bins':bins,'bin_count':n,'sum_probabilities':math.fsum(b['probability'] for b in bins),
                'all_probabilities_positive':all(b['probability']>0 for b in bins),
                'underflow_bins':[b['pixel'] for b in bins if b['probability']==0], 'cdf_method':'math_erf_erfc'}
    if op == 'image_forward_display':
        x,z=c['x0'],c['noise']; a,s=math.sqrt(1-c['beta']),math.sqrt(c['beta'])
        original_x=[row[:] for row in x]; original_z=[row[:] for row in z]
        y=[[a*v+s*n for v,n in zip(row,noises)] for row,noises in zip(x,z)]
        pixels=[[math.floor((min(1,max(-1,v))+1)*127.5) for v in row] for row in y]
        return {'unclipped':y,'display_pixels':pixels,'input_unchanged':x==original_x and z==original_z,'display_rule':c['display_rule']}
    if op == 'noise_loss_weight':
        t=c['t']; b=betas[t-1]; alpha=1-b; v=variance[t]; pv=posterior(betas,t)[2]
        target_x0=(c['xt']-math.sqrt(v)*c['epsilon'])/math.exp(logs[t]/2)
        predicted_x0=(c['xt']-math.sqrt(v)*c['epsilon_prediction'])/math.exp(logs[t]/2)
        a,d,_=posterior(betas,t)
        true_mean=a*target_x0+d*c['xt']; predicted_mean=a*predicted_x0+d*c['xt']
        error=(c['epsilon']-c['epsilon_prediction'])**2
        result={'noise_squared_error':error,'true_mean':true_mean,'predicted_mean':predicted_mean,'clip_denoised':False}
        for name in c['variance_choices']:
            sigma2=pv if name=='posterior' else b
            result[name+'_weight']=b*b/(2*sigma2*alpha*v)
            result[name+'_mean_kl_term']=(true_mean-predicted_mean)**2/(2*sigma2)
            result[name+'_variance_kl_term']=.5*(pv/sigma2-1-math.log(pv/sigma2))
        result['not_full_kl_for_beta']='beta' in c['variance_choices'] and result['beta_variance_kl_term'] != 0
        return result
    raise ValueError('Unknown prepared operation')
