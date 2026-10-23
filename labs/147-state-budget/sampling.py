"""Standard-library sampling protocol/identity replay; does not read answer files."""
import math
from common import require,integer,digest
import codec
from resources import cache_bytes,layer_counts
MODES=['short','trace','auto'];FORBIDDEN={codec.PAD,codec.BOS,codec.USER,codec.ASSISTANT}
def allowed(t):return integer(t,0,codec.VOCAB-1) and t not in FORBIDDEN
def validate_settings(s):
 fields={'split','limit','modes','max_new','short_max','budget_policy','seed','temperature','device','threads'};require(isinstance(s,dict) and set(s)==fields,'Generation settings');require(s['split'] in ['validation','test','unseen'] and s['modes'] in ['all']+MODES and s['budget_policy'] in ['equal','split'],'Generation selection');require(integer(s['limit'],1,100000) and integer(s['max_new'],1,1024) and integer(s['short_max'],1,s['max_new']) and integer(s['seed'],0,2**31-1) and integer(s['threads'],1,32),'Generation bounds');require(type(s['temperature']) in [int,float] and math.isfinite(s['temperature']) and s['temperature']>=0 and s['device'] in ['cpu','cuda'],'Sampling/device')
def requests(rows,limit,modes):
 require(integer(limit,1) and modes in ['all']+MODES,'Request selection');return [{**r,'mode':m,'request_id':r['id']+'/'+m} for r in rows[:limit] for m in (MODES if modes=='all' else [modes])]
def prompt_ids(row):return codec.prefix(row['prompt'],row['mode'])
def cap(row,tokens,s):
 short=row['mode']=='short' or (row['mode']=='auto' and tokens and tokens[0]==codec.SHORT)
 return s['short_max'] if s['budget_policy']=='split' and short else s['max_new']
def parser_state(row,tokens):return codec.Parser(row['mode']).feed(tokens).state()
def validate_completed(sample,row,s,config):
 keys={'id','world_id','split','task','mode','request_id','prompt_sha256','tokens','text','parse','selected_mode','termination','input_tokens','output_tokens','output_cap','cache'}
 require(isinstance(sample,dict) and set(sample)==keys,'Completed sample fields');require(all(sample[k]==row[k] for k in ['id','world_id','split','task','mode','request_id']) and sample['prompt_sha256']==digest(row['prompt']),'Completed identity');tokens=sample['tokens'];require(isinstance(tokens,list) and tokens and all(allowed(t) for t in tokens) and codec.EOS not in tokens[:-1],'Completed token IDs')
 budget=cap(row,tokens,s);require(len(tokens)<=budget and (tokens[-1]==codec.EOS or len(tokens)==budget),'Completed termination boundary');p=codec.Parser(row['mode']).feed(tokens);require(sample['text']==codec.display(tokens) and sample['parse']==p.finish() and sample['selected_mode']==p.mode,'Completed protocol replay');require(sample['termination']==('eos' if tokens[-1]==codec.EOS else 'length') and sample['input_tokens']==len(prompt_ids(row)) and sample['output_tokens']==len(tokens) and sample['output_cap']==budget,'Completed counters')
 length=sample['input_tokens']+len(tokens)-1;ns,na=layer_counts(config);total=cache_bytes(config,length)['total_bytes'];expected={'length':length,'cursor':length,'segment':0,'logical_bytes':total,'unique_storage_bytes':total,'unique_storages':2*(ns+na),'tensor_count':2*(ns+na),'nonempty_tensor_count':2*(ns+na)};require(sample['cache']==expected,'Completed cache geometry')
 return p.finish()
