"""Offline PATCH/RANK supervision; exact truth stays in this builder."""
import argparse
from pathlib import Path
from copy import deepcopy
from runtime import require,read,read_lines,write,write_lines,new_output,file_sha
from corpus import data_bundle,example
from kernel import verify
from online_common import online_identity
import online_contracts as contract
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--data',required=True);parser.add_argument('--candidate-corpus',required=True);parser.add_argument('--out',required=True);a=parser.parse_args();require(not Path(a.out).exists(),'Output exists')
 problems,metadata,refs,identity=data_bundle(a.data);byid={p['id']:p for p in problems};split={p['id']:m['split'] for p,m in zip(problems,metadata)};directory=Path(a.candidate_corpus);manifest=read(directory/'MANIFEST.json');require(manifest['stage']=='V' and manifest['data_identity']==identity,'Use recorded V candidate corpus');require(file_sha(directory/'generation-records.jsonl')==manifest['records_sha256'],'Candidate record SHA changed');records=read_lines(directory/'generation-records.jsonl');byproblem={};patch_rows=[];rank_rows=[];audits=[]
 for row in records:
  p=byid[row['problem_id']];require(row['split']==split[p['id']] and row['split'] in ['train','dev'],'Heldout/split mismatch');candidate=row['candidate'];truth=verify(p,candidate);require(truth==row['exact_label'],'Offline truth mismatch');byproblem.setdefault(p['id'],[]).append(row)
  critique={'decoded':{'verdict':truth['verdict'],'errors':truth['errors']},'score':contract.SCORES[truth['verdict']],'status':'parsed','error':None}
  if not isinstance(candidate.get('steps'),list):audits.append({'problem_id':p['id'],'origin':row['origin'],'PATCH':'no_parsed_parent'});continue
  edits=contract.allowed_edits(candidate,critique);gold=refs[p['id']];accepted=False
  for edit in edits:
   if edit['field']=='problem_sha256':continue
   i=edit['step'];value=gold[edit['field']] if i is None else gold['steps'][i][edit['field']];operation={**edit,'value':deepcopy(value)}
   try:patched=contract.patch(candidate,operation,critique,p);check=verify(p,patched)
   except (ValueError,IndexError,KeyError):continue
   if not check['accepted']:continue
   inp={'problem':p,'candidate':candidate,'critique':critique['decoded'],'allowed_edits':edits,'siblings':[]};patch_rows.append(example(p['id'],row['split'],row['origin'],contract.prompt('patch',inp),operation,'PATCH',{'input':inp,'teacher':'one exact checked reference field; offline only','before_truth':truth,'after_truth':check}));accepted=True;break
  audits.append({'problem_id':p['id'],'origin':row['origin'],'PATCH':'teacher_accepted' if accepted else 'no_single_authorized_repair'})
 for pid,rows in byproblem.items():
  p=byid[pid]
  for i,left in enumerate(rows):
   for j,right in enumerate(rows):
    if i==j:continue
    ls=contract.SCORES[left['exact_label']['verdict']];rs=contract.SCORES[right['exact_label']['verdict']];label=0 if ls>rs else 1 if rs>ls else 2;inp={'problem':p,'left':left['candidate'],'right':right['candidate']}
    rank_rows.append(example(pid,split[pid],left['origin']+' versus '+right['origin'],contract.prompt('rank',inp),label,'RANK',{'input':inp,'left_verdict':left['exact_label']['verdict'],'right_verdict':right['exact_label']['verdict'],'teacher':'offline exact-verdict score comparison, 0left/1right/2tie'}))
 out=new_output(a.out);write_lines(out/'patch.jsonl',patch_rows);write_lines(out/'rank.jsonl',rank_rows);write_lines(out/'audit.jsonl',audits)
 result={'version':'proof-online-role-data-v1','online_source_sha256':online_identity(),'data_identity':identity,'candidate_corpus_manifest_sha256':file_sha(directory/'MANIFEST.json'),'PATCH_examples':len(patch_rows),'RANK_examples':len(rank_rows),'files':{name:file_sha(out/name) for name in ['patch.jsonl','rank.jsonl','audit.jsonl']},'scope':'Explicit offline supervision, not successful neural PATCH/ranking predictions'};write(out/'MANIFEST.json',result);print(result)
if __name__=='__main__':main()
