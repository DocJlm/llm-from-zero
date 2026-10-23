from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/146-mode-boundaries';P=R/'.references/hunyuan-dense-a13b-intake-v1';B=R/'research/hunyuan-dense-a13b-intake-v1'
def read(p):return json.loads(p.read_bytes())
def write(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
default={'architecture':'moe','vocab':267,'hidden':64,'layers':4,'q_heads':4,'kv_heads':2,'head_dim':16,'ffn':96,'experts':8,'top_k':2,'context':256,'rope_theta':10000.,'norm_eps':1e-5};(L/'configs').mkdir()
for name,c in [('moe',default),('dense-compute',dict(default,architecture='dense',experts=0,top_k=0,ffn=288)),('dense-parameter',dict(default,architecture='dense',experts=0,top_k=0,ffn=864))]:write(L/'configs'/(name+'.json'),c)
current={x['id'].split('/')[1]:x['revision'] for x in read(B/'hf-model-index.json')+read(B/'extra-hf-model-index.json')};historical={x['id'].split('/')[1]:x['revision'] for x in read(B/'historical-selection.json')};rows=[]
for p in sorted(P.glob('hf*/**/config.json')):
 c=read(p);name=p.parent.name;histor=p.parent.parent.name=='hf-historical';rev=(historical if histor else current)[name];head=c.get('head_dim') or c.get('attention_head_dim') or c['hidden_size']//c['num_attention_heads'];rows.append({'id':('historical:' if histor else 'current:')+name,'revision':rev,'source_url':f'https://huggingface.co/tencent/{name}/blob/{rev}/config.json','config_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'hidden':c['hidden_size'],'layers':c['num_hidden_layers'],'q_heads':c['num_attention_heads'],'kv_heads':c['num_key_value_heads'],'head_dim':head,'Q_projection_width':c['num_attention_heads']*head,'KV_BF16_256K_bytes':2*262144*c['num_hidden_layers']*c['num_key_value_heads']*head*2,'vocab_size_field':c['vocab_size'],'max_position_field':c['max_position_embeddings'],'model_type':c['model_type'],'use_cla':c['use_cla']})
assert len(rows)==14;write(L/'source-contracts.json',{'scope':'Book primary-source metadata frozen2026-10-24; data/shape checks only, not claims of tokenizer or full context capability','snapshots':rows});print({'configs':3,'source_identity_rows':14})
