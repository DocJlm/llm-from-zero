"""Compare saved calculations with authored references and independent identities."""
import math
from fractions import Fraction

REFERENCE_FIELDS = {
    'one_step_moments':'mean variance wrong_variance_if_beta_multiplier',
    'forward_path':'path signal_terms noise_terms',
    'marginal':'alpha_bar signal_coefficient conditional_variance path_combined_noise standard_noise_sign standard_noise_squared',
    'cross_time_covariance':'markov_covariance shared_noise_covariance_squared shared_noise_covariance_sign independent_marginals_covariance',
    'known_x0_posterior':'coef_x0 coef_xt variance mean',
    'symmetric_binary_posterior':'probabilities x0_values corresponding_noise x0_mean noise_mean minimum_noise_mse',
    'stationary_gaussian_reverse':'mean reverse_variance marginal_variance_correct marginal_variance_wrong_posterior marginal_variance_no_noise',
    'reverse_mean_clip':'array_index x0_unclipped x0_clipped mean_unclipped mean_clipped added_noise_term',
    'noise_mse':'squared_error_sum per_sample_mse mse prediction_gradient',
    'discrete_decoder':'bins sum_probabilities symmetry all_probabilities_positive selected_intervals selected_probabilities scope',
    'image_forward_display':'unclipped display_pixels input_unchanged',
    'noise_loss_weight':'noise_squared_error posterior_weight posterior_mean_kl_term beta_weight beta_mean_kl_term not_full_kl_for_beta',
}


def validate_reference(row, op):
    # This version compares the declared A1 schema. It does not silently accept a weaker reference.
    from schema import fail, number, matrix, vector
    if set(row) != set(REFERENCE_FIELDS[op].split()) | {'id'}:
        fail('reference_schema','Missing or unknown reference fields')
    vector_fields={'path','signal_terms','noise_terms','probabilities','x0_values','corresponding_noise','per_sample_mse'}
    matrix_fields={'prediction_gradient','unclipped','display_pixels'}
    ints={'standard_noise_sign','shared_noise_covariance_sign','array_index','bins'}
    booleans={'all_probabilities_positive','input_unchanged','not_full_kl_for_beta'}
    annotations={'id','symmetry','selected_intervals','selected_probabilities','scope'}
    for key,value in row.items():
        if key in annotations:continue
        if key in booleans:
            if type(value) is not bool:fail('reference_schema','Expected Boolean reference')
        elif key in ints:
            if type(value) is not int:fail('reference_schema','Expected integer reference')
        elif key in vector_fields:vector(value)
        elif key in matrix_fields:
            matrix(value)
            if key=='display_pixels' and any(type(x) is not int or not 0<=x<=255 for r in value for x in r):
                fail('reference_schema','Expected uint8 display pixels')
        else:number(value)
    if op=='discrete_decoder':
        if row['symmetry']!='p[i] = p[255-i] for all i' or not isinstance(row['scope'],str):
            fail('reference_schema','Unsupported decoder annotation')
        if row['selected_probabilities']!={'0':'Phi(-254/255)','128':'Phi(2/255)-1/2','255':'1-Phi(254/255)'}:
            fail('reference_schema','Unsupported analytic decoder reference')
        intervals=row['selected_intervals']
        if not isinstance(intervals,dict) or set(intervals)!={'0','127','128','255'}:
            fail('reference_schema','Expected four selected intervals')
        for i,pair in intervals.items():
            if not isinstance(pair,list) or len(pair)!=2:fail('reference_schema','Expected boundary pair')
            for j,value in enumerate(pair):
                if (i,j)==('0',0):
                    if value!='-inf':fail('reference_schema','Lower tail marker required')
                elif (i,j)==('255',1):
                    if value!='+inf':fail('reference_schema','Upper tail marker required')
                else:number(value)


def verify_result(actual, expected, raw_input, tolerance):
    checks=[]
    def check(ok, label):
        checks.append({'check':label,'passed':bool(ok)})
    def close(a,b,label):
        ok=type(a) in (int,float) and math.isfinite(a) and math.isclose(a,float(b),rel_tol=tolerance['relative'],abs_tol=tolerance['absolute'])
        check(ok,label)
    def walk(a,e,path):
        if isinstance(e,dict):
            check(isinstance(a,dict),path+':object')
            if not isinstance(a,dict):return
            for k,v in e.items():
                check(k in a,path+'.'+k+':present')
                if k in a:walk(a[k],v,path+'.'+k)
        elif isinstance(e,list):
            check(isinstance(a,list) and len(a)==len(e),path+':length')
            if isinstance(a,list) and len(a)==len(e):
                for i,(x,y) in enumerate(zip(a,e)):walk(x,y,f'{path}[{i}]')
        elif type(e) in (bool,int):
            check(type(a) is type(e) and a==e,path+':exact')
        elif isinstance(e,str) and e not in ('-inf','+inf'):
            try:b=Fraction(e)
            except ValueError:check(a==e,path+':text')
            else:close(a,b,path)
        else:check(a==e,path+':exact')
    e={k:v for k,v in expected.items() if k!='id'}
    if expected['id']=='A10':
        annotations={'scope','symmetry','selected_intervals','selected_probabilities'}
        basic={k:v for k,v in e.items() if k not in annotations}
        view=dict(actual);view['bins']=len(actual.get('bins',[]))
        walk(view,basic,'A10')
        bins=actual.get('bins',[])
        if len(bins)==256:
            for i,b in enumerate(bins):
                check(b['pixel']==i,'A10.pixel_order.'+str(i))
                close(b['probability'],bins[255-i]['probability'],'A10.symmetry.'+str(i))
                check(0<b['probability']<1,'A10.positive_probability.'+str(i))
                if i:
                    close(b['lower'],bins[i-1]['upper'],'A10.adjacent_edges.'+str(i))
            for i,interval in e['selected_intervals'].items():
                walk([bins[int(i)]['lower'],bins[int(i)]['upper']],interval,'A10.interval.'+i)
            # Frozen formulas use standard normal mean0/std1; no lookup in the calculator.
            value0=.5*(1+math.erf(float(Fraction(-254,255))/math.sqrt(2)))
            value128=.5*math.erf(float(Fraction(2,255))/math.sqrt(2))
            for i,v in [(0,value0),(128,value128),(255,value0)]:close(bins[i]['probability'],v,'A10.analytic_probability.'+str(i))
    else:
        walk(actual,e,expected['id'])

    if expected['id']=='A05':
        # Conditional bivariate normal via covariance/innovation, distinct from posterior coefficient implementation.
        bs=[float(Fraction(b)) for b in raw_input['betas']]; t=raw_input['t']
        a_prev=math.prod(1-b for b in bs[:t-1]); a=1-bs[t-1]
        mean1=math.sqrt(a_prev)*float(Fraction(raw_input['x0'])); var1=1-a_prev
        mean2=math.sqrt(a)*mean1; var2=a*var1+bs[t-1]; covariance=math.sqrt(a)*var1
        mean=mean1+covariance/var2*(float(Fraction(raw_input['xt']))-mean2)
        var=var1-covariance**2/var2
        close(actual['mean'],mean,'A05.independent_joint_gaussian_mean')
        close(actual['variance'],var,'A05.independent_joint_gaussian_variance')
    if expected['id']=='A09':
        y=[[float(Fraction(x)) for x in r] for r in raw_input['target']]
        p=[[float(Fraction(x)) for x in r] for r in raw_input['prediction']]
        count=sum(len(r) for r in p); h=1e-5
        def loss(matrix):return math.fsum((x-y[i][j])**2 for i,row in enumerate(matrix) for j,x in enumerate(row))/count
        for i,row in enumerate(p):
            for j,value in enumerate(row):
                p[i][j]=value+h; plus=loss(p);p[i][j]=value-h;minus=loss(p);p[i][j]=value
                check(abs((plus-minus)/(2*h)-actual['prediction_gradient'][i][j])<1e-9,f'A09.finite_difference.{i}.{j}')
    if expected['id']=='A12':
        for name in ('posterior','beta'):
            close(actual[name+'_mean_kl_term'],actual[name+'_weight']*actual['noise_squared_error'],'A12.mean_and_noise_routes.'+name)
        close(actual['posterior_variance_kl_term'],0,'A12.equal_variance_constant')
        check(actual['beta_variance_kl_term']>0,'A12.beta_full_KL_requires_variance_term')
    return {'passed':all(c['passed'] for c in checks),'count':len(checks),'checks':checks}
