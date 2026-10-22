from pathlib import Path
import ast,hashlib,json,re,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1'
pr=json.loads((C/'vllm-pr19592.json').read_bytes());name='vllm/model_executor/models/minimax_text_01.py';url=f'https://raw.githubusercontent.com/vllm-project/vllm/{pr["merge_commit_sha"]}/{name}';p=C/'vllm-merged-minimax.py';assert not p.exists()
with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read();status=r.status
p.write_bytes(b);mf=R/'research/manifests/minimax-m1-primary-v1.json';m=json.loads(mf.read_bytes());m['sources'].append({'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'});mf.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
snippets=[]
for doc in ['transformers_deployment_guide.md','vllm_deployment_guide.md','function_call_guide.md']:
 source=C/'github/docs'/doc;s=source.read_text(encoding='utf8')
 for i,block in enumerate(re.finditer(r'```python\n(.*?)```',s,re.S),1):
  code=block[1];start=s[:block.start(1)].count('\n')+1
  try:ast.parse(code);result={'parses':True}
  except SyntaxError as e:result={'parses':False,'error':e.msg,'block_line':e.lineno,'source_line':start+e.lineno-1,'text':e.text.strip()}
  snippets.append({'path':source.relative_to(R).as_posix(),'block':i,'first_line':start,**result,'executed':False})
config=json.loads((C/'github/config.json').read_bytes());types=config['attn_type_list'];assert len(types)==80 and types==([0]*7+[1])*10
report={'passed_for_inspected_structure':True,'original_snippets':snippets,'invalid_original_snippets':[x for x in snippets if not x['parses']],'config':{'layers':len(types),'linear_layers':types.count(0),'softmax_layers':types.count(1),'max_position_embeddings':config['max_position_embeddings'],'hidden_size':config['hidden_size'],'heads':config['num_attention_heads'],'head_dim':config['head_dim'],'KV_heads':config['num_key_value_heads'],'rotary_dim':config['rotary_dim'],'experts':config['num_local_experts'],'top_k':config['num_experts_per_tok']},'upstream_code_executed':False,'vllm_PR_full_framework_verified':False}
(D/'release-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
