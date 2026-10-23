"""Actual G samples and V critiques, with separate exact offline teaching labels."""
import argparse
from pathlib import Path
import torch
from runtime import require,write,write_lines,new_output,file_sha,source_identity,digest
from corpus import data_bundle,example
from checkpointing import inference
from model import sample
from proposal import materialize,VARIANTS
from kernel import verify
import codec
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--stage',choices=['V','F'],required=True);p.add_argument('--source',required=True);p.add_argument('--verifier');p.add_argument('--accept',choices=['strict','minor_gaps'],default='strict');p.add_argument('--limit',type=int,default=384);p.add_argument('--dev-limit',type=int,default=64);p.add_argument('--sample-tokens',type=int,default=512);p.add_argument('--seed',type=int,default=144);p.add_argument('--out',required=True);a=p.parse_args()
 require(not Path(a.out).exists(),'Output already exists');require(1<=a.limit<=384 and 0<=a.dev_limit<=64,'Invalid corpus limits');require((a.stage=='F')==bool(a.verifier),'Only F requires verifier');torch.set_num_threads(1)
 problems,metadata,refs,identity=data_bundle(a.data);g,g_dep=inference(a.source,identity,['G','G-RL']);v=v_dep=None
 if a.verifier:v,v_dep=inference(a.verifier,identity,['V'])
 out=new_output(a.out);rows=[];records=[];counts={'train':0,'dev':0};generator=torch.Generator().manual_seed(a.seed)
 for p,m in zip(problems,metadata):
  split=m['split']
  if split not in counts or counts[split]>=({'train':a.limit,'dev':a.dev_limit}[split]):continue
  counts[split]+=1;raw=sample(g,codec.prompt('G',p),a.sample_tokens,generator=generator)
  try:candidate=codec.decode_response(raw['tokens'],'G');parse_error=None
  except (ValueError,UnicodeError) as e:candidate={'unparsed_token_ids':raw['tokens']};parse_error=str(e)
  candidates=[('actual_G_sample',candidate,raw)]+[('controlled_'+variant,materialize(p,variant),None) for variant in VARIANTS]
  for origin,candidate,sampling in candidates:
   truth=verify(p,candidate);extra={'candidate':candidate,'exact_label':truth,'G_sampling':sampling,'G_parse_error':parse_error if sampling else None}
   if a.stage=='V':target={'verdict':truth['verdict'],'errors':truth['errors']};prefix=codec.prompt('V',p,candidate)
   else:
    vraw=sample(v,codec.prompt('V',p,candidate),a.sample_tokens,generator=generator)
    try:critique=codec.decode_response(vraw['tokens'],'V');v_error=None
    except (ValueError,UnicodeError) as e:critique={'unparsed_token_ids':vraw['tokens']};v_error=str(e)
    # Offline reference teacher is explicit; it is never claimed to be an F prediction.
    target=refs[p['id']]
    if a.accept=='minor_gaps' and origin=='controlled_missing_conclusion':target=materialize(p,'missing_conclusion')
    repaired_truth=verify(p,target);accepted=repaired_truth['accepted'] or a.accept=='minor_gaps' and repaired_truth['verdict']=='minor_gaps'
    extra.update(V_sampling=vraw,V_parse_error=v_error,teacher='private reference certificate; explicit offline supervision',teacher_truth=repaired_truth,accepted=accepted)
    if not accepted:records.append({'problem_id':p['id'],'split':split,'origin':origin,**extra});continue
    prefix=codec.prompt('F',p,candidate,critique,'REWRITE',[])
   rows.append(example(p['id'],split,origin,prefix,target,a.stage,extra));records.append({'problem_id':p['id'],'split':split,'origin':origin,**extra})
 write_lines(out/'examples.jsonl',rows);write_lines(out/'generation-records.jsonl',records)
 manifest={'version':'proof-supervision-v1','stage':a.stage,'data_identity':identity,'tokenizer_sha256':codec.IDENTITY,'source_sha256':source_identity(),'dependencies':{'G':g_dep,'V':v_dep},'accept':a.accept,'seed':a.seed,'sample_tokens':a.sample_tokens,'problem_counts':counts,'examples':len(rows),'examples_sha256':file_sha(out/'examples.jsonl'),'records_sha256':file_sha(out/'generation-records.jsonl'),'scope':'Actual model samples plus explicitly labeled controlled examples; F targets are offline reference supervision, not successful neural repairs'}
 write(out/'MANIFEST.json',manifest);print({k:manifest[k] for k in ['stage','problem_counts','examples']})
if __name__=='__main__':main()
