"""Small configuration/protocol method probes, not full tokenizer/server calls."""
from pathlib import Path
from types import SimpleNamespace as NS
import ast,copy,hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
definitions=[]
def load(p,names,e,owner=None):
 tree=ast.parse(p.read_text('utf8'));body=tree.body if owner is None else next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==owner).body
 nodes=[]
 for name in names:
  n=copy.deepcopy(next(x for x in body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name==name));definitions.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'definition':name,'lines':[n.lineno,n.end_lineno]})
  if isinstance(n,ast.FunctionDef):n.decorator_list=[]
  nodes.append(n)
 mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),*nodes],type_ignores=[]);exec(compile(ast.fix_missing_locations(mod),str(p),'exec'),e)
class Config(NS):
 def to_dict(self):return vars(self)
e={'PreTrainedConfig':Config,'logger':NS(info=lambda *a:None)}
load(S/'vllm/vllm/transformers_utils/configs/eagle.py',['EAGLEConfig'],e)
mapped=[]
for arch in ['MistralForCausalLM','MistralLarge3ForCausalLM','EagleMistralLarge3ForCausalLM']:
 c=e['EAGLEConfig'](Config(architectures=[arch],hidden_size=8,vocab_size=16),method='eagle',model_type='eagle')
 mapped.append(c.architectures[0]);assert c.hidden_size==8 and c.truncated_vocab_size==16
assert mapped==['EagleMistralForCausalLM','EagleMistralLarge3ForCausalLM','EagleMistralLarge3ForCausalLM']
load(S/'vllm/vllm/config/speculative.py',['_maybe_override_draft_max_model_len','_maybe_override_draft_max_position_embeddings'],e,owner='SpeculativeConfig')
cap=e['_maybe_override_draft_max_model_len'];assert cap(65536,1048576,262144)==65536 and cap(None,1048576,262144)==262144
rejections=0
for args in [(300000,1048576,262144),(65536,32768,262144)]:
 try:cap(*args)
 except ValueError:rejections+=1
assert rejections==2
pos=NS(max_position_embeddings=2048);e['_maybe_override_draft_max_position_embeddings'](pos,8192);assert pos.max_position_embeddings==8192
p=S/'mistral-common/src/mistral_common/tokens/tokenizers/instruct.py'
load(p,['mm_encoder'],e,owner='InstructTokenizerBase');sentinel=object();assert e['mm_encoder'](NS(image_encoder=sentinel)) is sentinel
load(p,['encode_tool_message'],e,owner='InstructTokenizerV13')
fake=NS(BEGIN_TOOL_RESULTS=7,END_TOOL_RESULTS=8,tokenizer=NS(encode=lambda text,**kwargs:list(text.encode('utf8'))))
a=e['encode_tool_message'](fake,NS(tool_call_id='abc123xyz',content='OK'),False)
b=e['encode_tool_message'](fake,NS(tool_call_id='different',content='OK'),False)
assert a==b==([7,79,75,8],[],[])
try:e['encode_tool_message'](fake,NS(tool_call_id=None,content='OK'),False)
except AssertionError:rejections+=1
else:raise AssertionError('Missing application call id must reject')
out={'passed':True,'groups':4,'architecture_map':mapped,'explicit_cap':65536,'default_cap':262144,'position_cache_raised_to':8192,'expected_rejections':rejections,'mm_encoder_alias_identity':True,'different_application_tool_ids_same_serialized_text_tokens':True,'full_tokenizer_encode':False,'fake_text_encoding':'UTF-8 bytes used only to expose delimiters and omitted call ID; not Mistral token IDs','model_forwards':0,'training_steps':0,'GPU_calls':0,'definitions':definitions}
(D/'protocol-checks-v1.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({k:v for k,v in out.items() if k!='definitions'}))
