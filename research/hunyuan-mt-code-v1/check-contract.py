from pathlib import Path
import json,math
from protocol_contract import ContractError,align,compose,summarize,check_json_contract
D=Path(__file__).parent;checks=[]
def check(name,condition):assert condition,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except ContractError:checks.append(name)
    else:raise AssertionError(name)
expected=[{'id':'a','instruction_lang':'zh'},{'id':'a','instruction_lang':'en'}]
aligned=align(expected,[{'id':'a','instruction_lang':'zh','response':'answer'}]);check('missing_language_not_filled',aligned[1][1] is None)
rejects('duplicate_response',lambda:align(expected,[{'id':'a','instruction_lang':'zh','response':'x'}]*2))
rejects('unknown_response',lambda:align(expected,[{'id':'b','instruction_lang':'zh','response':'x'}]))
rejects('missing_language',lambda:align(expected,[{'id':'a','response':'x'}]))
rejects('duplicate_expected',lambda:align(expected*2,[]))
check('all_missing_keeps_uncertainty',compose({'style':'continuous','terms':'gate'},{'style':None,'terms':None})=={'lower':0.0,'upper':1.0,'score':None,'missing_dimensions':['style','terms'],'complete':False})
check('zero_gate_bounds_decisive',compose({'style':'continuous','terms':'gate'},{'style':None,'terms':0})['upper']==0)
check('partial_continuous_bounds',compose({'a':'continuous','b':'continuous'},{'a':.6,'b':None})['lower']==.3 and compose({'a':'continuous','b':'continuous'},{'a':.6,'b':None})['upper']==.8)
rejects('unknown_dimension',lambda:compose({'x':'unknown'},{'x':1}))
rejects('missing_dimension',lambda:compose({'x':'gate'},{}))
for name,v in [('above',2),('negative',-1),('boolean',True),('nan',math.nan),('inf',math.inf)]:rejects('invalid_'+name,lambda v=v:compose({'x':'continuous'},{'x':v}))
rejects('nonbinary_gate',lambda:compose({'x':'gate'},{'x':.5}))
s=summarize([{'required':{'x':'gate'},'dimensions':{'x':1}},{'output_missing':True},{'required':{'x':'gate'},'dimensions':{'x':None}}])
check('fixed_denominator_and_unknown_interval',s['lower_mean']==1/3 and s['upper_mean']==2/3 and s['conditional_scored_mean']==1 and not s['complete'])
source='{"id":8,"allowed":false,"text":"Pass {id} for {id}","other":"Keep"}'
check('valid_translation',check_json_contract(source,'{"id":8,"allowed":false,"text":"通行证{id}，编号{id}","other":"Keep"}',{('text',)})['valid'])
for name,out in [('null','null'),('number','{"id":9,"allowed":false,"text":"通行证{id}，编号{id}","other":"Keep"}'),('bool','{"id":8,"allowed":true,"text":"通行证{id}，编号{id}","other":"Keep"}'),('placeholder','{"id":8,"allowed":false,"text":"通行证{id}","other":"Keep"}'),('immutable','{"id":8,"allowed":false,"text":"通行证{id}，编号{id}","other":"Changed"}')]:check('reject_'+name,not check_json_contract(source,out,{('text',)})['valid'])
rejects('json_duplicate_keys',lambda:check_json_contract('{"x":1}','{"x":1,"x":2}',set()))
rejects('json_NaN',lambda:check_json_contract('{"x":1}','{"x":NaN}',set()))
result={'passed':True,'checks':len(checks),'cases':checks,'scope':'original alignment/score bounds/JSON structure contract; not semantic translator or IFMTBench replacement','model_API_calls':0,'model_forward':0,'autograd':0,'optimizer_updates':0}
with (D/'contract-checks.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
