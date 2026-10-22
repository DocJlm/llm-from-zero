from pathlib import Path
import ast,copy,hashlib,importlib.util,json,subprocess,sys
import numpy as np
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/lightning-lab-v1';L=R/'labs/136-lightning-state';P=R/'.references/minimax01-primary-v1/github/evaluation/MR-NIAH/score.py'
spec=importlib.util.spec_from_file_location('adapter',L/'score-responses.py');ad=importlib.util.module_from_spec(spec);spec.loader.exec_module(ad)
parts=ad.load_parts(P);tree=ast.parse(P.read_text(encoding='utf8'));nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'modify_gt','score_response'}];ns={'np':np};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(P),'exec'),ns)
report_rows=[];parity=0;cli=[]
for lang in ['english','chinese']:
 dataset=C/(lang+'-2048.jsonl');rows=ad.jsonl(dataset);results=[]
 assert len(rows)==30 and all(x['length_class']==2048 for x in rows)
 for row in rows:
  assert any(m['role']=='assistant' and m['content']==row['label'] for m in row['messages'][:-1])
  controls=[row['label'],'',('Sorry. ' if lang=='english' else '抱歉。')+row['label']]
  vals=[]
  for response in controls:
   own=ad.literal_recall(response,row['label'],lang,parts);up=float(ns['score_response'](response,row['label'],lang));assert own==up;vals.append(own);parity+=1
  assert vals==[1.0,0.0,0.0]
  results.append({'case_id':ad.case_id(row),'messages':len(row['messages']),'label_sha256':ad.sha(row['label'].encode()),'label_components':len(parts[row['label']]),'label_message_indices':[i for i,m in enumerate(row['messages']) if m['role']=='assistant' and m['content']==row['label']],'control_scores':vals})
 responses=[{'case_id':ad.case_id(row),'response':row['label']} for row in reversed(rows)]
 joined=ad.evaluate(rows,responses,lang,parts,'synthetic_control');assert joined['mean_literal_recall']==1
 p=C/(lang+'-synthetic-responses.jsonl');assert not p.exists();p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in responses),encoding='utf8')
 dest=D/(lang+'-adapter-cli');cmd=[sys.executable,'-B','-X','utf8',str(L/'score-responses.py'),'--dataset',str(dataset),'--responses',str(p),'--upstream-score',str(P),'--language',lang,'--response-kind','synthetic_control','--out',str(dest)]
 run=subprocess.run(cmd,capture_output=True);(D/(lang+'-adapter.stdout')).write_bytes(run.stdout);(D/(lang+'-adapter.stderr')).write_bytes(run.stderr);assert run.returncode==0,run.stderr.decode()
 cli.append({'language':lang,'exit_code':0,'response_kind':'synthetic_control','cases':len(rows),'responses_sha256':ad.sha(p.read_bytes()),'scores_sha256':ad.sha((dest/'scores.json').read_bytes())})
 report_rows.append({'language':lang,'rows':results,'messages_per_record':sorted({len(x['messages']) for x in rows}),'unique_labels':len({x['label'] for x in rows}),'last_roles':sorted({x['messages'][-1]['role'] for x in rows})})
bad=[];base=rows;responses=[{'case_id':ad.case_id(x),'response':x['label']} for x in rows]
cases=[('missing_response',base,responses[:-1]),('extra_response',base,responses+[{'case_id':'0'*64,'response':''}]),('duplicate_response',base,responses+[responses[0]]),('duplicate_dataset',base+[base[0]],responses),('empty_dataset',[],[])]
mut=copy.deepcopy(responses);mut[0]['response']=None;cases.append(('nonstring_response',base,mut))
mut=copy.deepcopy(responses);del mut[0]['response'];cases.append(('missing_response_field',base,mut))
mut=copy.deepcopy(base);mut[0]['messages'][-1]['role']='assistant';cases.append(('invalid_final_role',mut,responses))
mut=copy.deepcopy(base);mut[0]['length_class']=True;cases.append(('boolean_length_class',mut,responses))
mut=copy.deepcopy(base);mut[0]['label']='unknown';rr=copy.deepcopy(responses);rr[0]['case_id']=ad.case_id(mut[0]);cases.append(('unknown_label',mut,rr))
for name,dd,rr in cases:
 try:ad.evaluate(dd,rr,'chinese',parts,'synthetic_control')
 except ValueError as e:bad.append({'name':name,'error':str(e)})
 else:raise AssertionError(name)
report={'script_sha256':ad.sha((D/'check-adapter.py').read_bytes()),'adapter_sha256':ad.sha((L/'score-responses.py').read_bytes()),'upstream_scorer_sha256':ad.sha(P.read_bytes()),'real_dataset_records':60,'upstream_score_calls':parity,'upstream_execution_scope':'two AST-extracted scoring functions only,180score_response calls plus nested modify_gt; no CLI or model','adapter_rejection_cases':bad,'dataset_structure':report_rows,'successful_adapter_CLI_runs':cli,'full_dialogue_records_read_by_assistant':{'english':[1],'chinese':[1]},'other_dialogues':'schema,label positions and response join checked programmatically, not full text reading','new_model_outputs':0,'control_answers_are_copied_labels_not_model_answers':True}
p=D/'adapter-check.json';assert not p.exists();p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'records':60,'parity_calls':parity,'rejections':len(bad),'CLI_runs':len(cli)}))
