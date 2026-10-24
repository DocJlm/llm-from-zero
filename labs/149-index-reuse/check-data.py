import argparse,collections,re,random
from pathlib import Path
import codec,oracle
from common import read_json,read_jsonl,write_json,output_dir,require,digest,file_record
def main(data,out):
 data=Path(data);out=output_dir(out);manifest=read_json(data/'manifest.json')
 for r in manifest['files']:require(file_record(data/r['path'],data)==r,'File identity')
 worlds=read_jsonl(data/'worlds.jsonl');wmap={w['world_id']:w for w in worlds};require(len(wmap)==1024,'World IDs');require(len({digest(w['edges']) for w in worlds})==1024,'Unique semantics')
 seen_semantics={};seen_prompts={};groups=collections.defaultdict(list);counts=collections.Counter();query_coverage=collections.defaultdict(collections.Counter);lengths=collections.Counter();base=0
 answers=read_jsonl(data/'answers.jsonl');amap={r['id']:r for r in answers};require(len(amap)==len(answers)==13824,'Answer IDs');samples={n:read_jsonl(data/(n+'.jsonl')) for n in ['train','validation','public']};cases=0;controls=[]
 for name,rows in samples.items():
  require(len({r['id'] for r in rows})==len(rows),'Unique sample IDs')
  for row in rows:
   w=wmap[row['world_id']];require(row['world_identity']==w['identity']==digest(w['edges']) and row['split']==w['split'],'World/split identity')
   old=seen_semantics.setdefault(w['identity'],row['split']);require(old==row['split'],'Cross-split semantic world')
   graph,ids,spans,q=oracle.parse(row['prompt']);require(graph==w['edges'] and ids==w['ids'],'Rendered graph matches world');require(spans==row['record_byte_spans'],'Byte spans')
   gold=oracle.solve(row['prompt']);label=row if name!='public' else amap[row['id']];require((gold['answer'],gold['evidence'])==(label['answer'],label['evidence']),'Independent answer')
   if name=='public':require('answer' not in row and 'evidence' not in row,'Public labels absent')
   require(row['split']==name if name!='public' else row['split'] in ['test','transfer'],'File split');key=digest([row['prompt'],row['mode']]);require(key not in seen_prompts,'Duplicate exact prompt/mode');seen_prompts[key]=row['split']
   pi=codec.prompt(row['prompt'],row['mode']);ti=codec.target(gold['answer'],gold['evidence'],row['mode']);parsed=codec.parse(ti,row['mode']);require(parsed['answer']==gold['answer'] and parsed['evidence']==(gold['evidence'] if row['mode']=='evidence' else None),'Target roundtrip');require(len(pi)+len(ti)<=2048 and len(ti)<=128,'Budget')
   for eid,(a,b) in spans.items():require(row['prompt'].encode()[a:b].decode().startswith(eid+': '),'Evidence span string')
   lengths['prompt']=max(lengths['prompt'],len(pi));lengths['target']=max(lengths['target'],len(ti));lengths['combined']=max(lengths['combined'],len(pi)+len(ti));counts[row['split']]+=1;base+=row['base_variant'];cases+=1
   qid=row['id'].rsplit('-',1)[0];groups[qid].append(row['mode'])
   if q[0]=='color' and '.P' in q[1]:query_coverage[row['split']][q[1]+(':absent' if gold['answer']=='NA' else ':known')]+=1;require('MISSING' not in row['prompt'] and 'NA' not in row['prompt'],'Missing query shortcut')
 require(all(m==['direct','evidence'] for m in groups.values()),'Mode pairs');require(base==12288 and counts==manifest['counts'],'Counts')
 for split,cv in query_coverage.items():require(len(cv)==24 and min(cv.values())>0,'Queried known/absent name coverage')
 # Metamorphic cases use only the independent parser, never generator evaluation.
 selected_controls=[next(r for r in samples['train'] if r['kind']==kind and r['mode']=='direct') for kind in ['box','box_color','package_color','compare','path','absent']]
 selected_controls+=random.Random(149).sample([r for r in samples['train'] if r['mode']=='direct'],18)
 require(len({r['kind'] for r in selected_controls})==6,'Metamorphic task coverage')
 for row in selected_controls:
  g=oracle.solve(row['prompt']);header,tail=row['prompt'].split('ARCHIVE\n');body,query=tail.split('\nEND\n');lines=body.splitlines();perm=lines[::-1];s=header+'ARCHIVE\n'+'\n'.join(perm)+'\nEND\n'+query;h=oracle.solve(s);require((g['answer'],g['evidence'])==(h['answer'],h['evidence']),'Record order invariant with IDs');controls.append('record_permutation')
  # Swap every book name including query; equal query remains paired U then V, which changes evidence order.
  # A consistent numeric permutation is independent of the generator's arrays.
  def relabel(match):
   kind,digit=match.groups();return kind+str((int(digit)+1)%(6 if kind=='P' else 4))
  renamed=re.sub(r'([PTC])([0-5])',relabel,row['prompt']);h=oracle.solve(renamed);expected=re.sub(r'([PTC])([0-5])',relabel,g['answer']);require(h['answer']==expected and h['evidence']==g['evidence'],'Consistent identifier renaming');controls.append('identifier_permutation')
  if query.startswith('ASK equal'):continue
  s=row['prompt'].replace('U.','Z.').replace('V.','U.').replace('Z.','V.');h=oracle.solve(s);expected=g['answer'].replace('U.','Z.').replace('V.','U.').replace('Z.','V.');require(h['answer']==expected and h['evidence']==g['evidence'],'Book renaming equivariance');controls.append('book_swap')
 row=samples['train'][0];text=row['prompt'];graph,ids,spans,q=oracle.parse(text);first=next(iter(graph));other=next(k for k in graph if k!=first);bad=[]
 a,b=spans[ids[first]];bad.append(('duplicate_node',text[:a]+f'{ids[first]}: {other} -> {graph[other]}'+text[b:]));bad.append(('cycle',text[:a]+f'{ids[first]}: {first} -> {first}'+text[b:]));bad.append(('cross_book',text[:a]+f'{ids[first]}: {first} -> '+('V.T0' if first.startswith('U.') else 'U.T0')+text[b:]));bad.append(('missing_eid',text[:a]+text[b:]));bad.append(('invalid_query',text.rsplit('\n',1)[0]+'\nASK color U.P6'))
 for label,s in bad:
  try:oracle.solve(s)
  except ValueError:controls.append(label+'_rejected')
  else:raise AssertionError(label)
 report={'passed':True,'dataset_manifest':digest(manifest),'worlds':1024,'verified_mode_samples_including_eval_sweeps':cases,'base_mode_samples':base,'oracle_solves':cases,'counts':dict(counts),'max_tokens':dict(lengths),'known_absent_query_coverage':{k:dict(v) for k,v in query_coverage.items()},'cross_split_semantic_world_duplicates':0,'duplicate_exact_prompt_modes':0,'mode_pairs':len(groups),'metamorphic_and_rejection_controls':controls,'neural_model_calls':0};write_json(out/'results.json',report);print({k:report[k] for k in ['passed','worlds','verified_mode_samples_including_eval_sweeps','base_mode_samples','max_tokens','mode_pairs']})
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--data',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();main(a.data,a.out)
