from fractions import Fraction as F
from itertools import product
import math
def distance(a,b):
    row=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        new=[i]
        for j,d in enumerate(b,1):new.append(min(new[-1]+1,row[j]+1,row[j-1]+(c!=d)))
        row=new
    return row[-1]
def edits(case):
    initial=case['initial'];current=initial;trace=[]
    for op in case['operations']:
        before=current;p=op['position'];t=op['text'];kind=op['kind']
        if type(p) is not int or not isinstance(t,str) or len(t)!=1:raise ValueError('one-codepoint operation required')
        if kind=='insert' and 0<=p<=len(current):current=current[:p]+t+current[p:]
        elif kind=='delete' and 0<=p<len(current) and current[p]==t:current=current[:p]+current[p+1:]
        elif kind=='replace' and 0<=p<len(current):current=current[:p]+t+current[p+1:]
        else:raise ValueError('invalid edit')
        trace.append({'before':before,'operation':op,'after':current,'distance_from_start':distance(initial,current)})
    return {'initial':initial,'trace':trace,'operations':len(trace),'endpoint_distance':distance(initial,current)}
def run(fixture):
    if fixture['schema']!='seed-code-companion-fixtures-v1':raise ValueError('fixture schema')
    splits=0;fim=[]
    for source in fixture['fim_strings']:
        for i in range(len(source)+1):
            for j in range(i,len(source)+1):
                p,m,s=source[:i],source[i:j],source[j:];assert p+m+s==source;splits+=1
        i=source.index('temperature')+4 if 'temperature' in source else source.index('price')+2;j=i+2
        fim.append({'source':source,'prefix':source[:i],'middle':source[i:j],'suffix':source[j:],'prompt':'<[fim-suffix]>'+source[j:]+'<[fim-prefix]>'+source[:i]+'<[fim-middle]>'})
    transitions=0
    for gs in [F(0),F(1,4),F(1,2),F(3,4)]:
        for gt in [F(0),F(1,4),F(1,2),F(3,4),F(1)]:
            if gt<=gs:continue
            keep=(1-gt)/(1-gs);mask=(gt-gs)/(1-gs);assert keep+mask==1
            for target in product([0,1],repeat=3):
                p=F(0)
                for state in product([0,1],repeat=3):
                    term=F(1)
                    for s,t in zip(state,target):term*= (gs if s else 1-gs)*(F(t==1) if s else mask if t else keep)
                    p+=term
                expected=F(1)
                for t in target:expected*=gt if t else 1-gt
                assert p==expected;transitions+=1
    costs=[]
    for c in fixture['cost_cases']:
        if any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in c.values()):raise ValueError('finite nonnegative numeric costs required')
        n,b,k=c['output_positions'],c['block_size'],c['rounds']
        if type(n) is not int or type(b) is not int or type(k) is not int or n<=0 or b<=0 or k<=0 or n%b:raise ValueError('whole positive blocks required')
        blocks=n//b;generation=blocks*k*c['ms_per_round'];total=generation+c['prefill_ms']+c['verification_ms'];ar=n*c['ar_ms_per_position']+c['prefill_ms']+c['verification_ms']
        costs.append({'assumptions':c,'generation_ms':generation,'total_ms':total,'ar_total_ms':ar,'relative_end_to_end':ar/total if total else None,'predicted_positions':n*k,'final_positions':n,'measured':False})
    truth=[0]+[8]*9;prediction=[4]+[8]*9;errors=[abs(t-p) for t,p in zip(truth,prediction)]
    classes=sorted(set(truth));macro=sum(sum(e for t,e in zip(truth,errors) if t==c)/truth.count(c) for c in classes)/len(classes)
    y=[4,6];predictions=[[5,5],[3,7]];trajectory=['ab','ab','ac'];distances=[distance(a,b) for a in trajectory for b in trajectory]
    return {'character_split_pairs':splits,'fim_examples':fim,'edits':[edits(c) for c in fixture['edit_cases']],'mask_three_position_cases':transitions,'mae_example':{'truth':truth,'prediction':prediction,'sample_mean':sum(errors)/len(errors),'mean_over_observed_two_classes':macro,'eleven_class_mean':None,'reason':'nine declared classes absent'},'same_mae':{'truth':y,'predictions':predictions,'mae':[sum(abs(t-q) for t,q in zip(y,p))/len(y) for p in predictions],'inclusive_threshold':5,'decision_errors':[sum((t>=5)!=(q>=5) for t,q in zip(y,p)) for p in predictions]},'reciprocal_distance':{'trajectory':trajectory,'zero_pairs':distances.count(0),'pairs':len(distances),'mean_reciprocal':None if 0 in distances else sum(1/d for d in distances)/len(distances),'reason':'zero distance; source smoothing unspecified'},'costs':costs}
