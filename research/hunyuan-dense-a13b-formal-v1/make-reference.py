from pathlib import Path
import sys,json,itertools,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'labs/146-mode-boundaries'))
from codec import Parser,encode
def parsed(tokens,mode,trusted):
 p=Parser(mode,trusted).feed(tokens);s=p.state();s.pop('mode');return {**s,'result':p.finish()}
rows=[];examples=[]
for mode,prefill,scenario in itertools.product(['fast','trace'],['none','fast-empty'],['valid','wrong','cut','noeos','nested','trailing','empty']):
 trusted=[7,8] if mode=='fast' and prefill=='fast-empty' else [];answer='8' if scenario=='wrong' else '9'
 target=[7]+(encode('x=2;y=7;answer=9') if mode=='trace' else [])+[8,9]+encode(answer)+[10,2]
 if scenario=='cut':target=target[:-2]
 if scenario=='noeos':target=target[:-1]
 if scenario=='nested':target=target[:-2]+[9]+target[-2:]
 if scenario=='trailing':target+=encode('!')
 generated=[] if scenario=='empty' else target[len(trusted):]
 inp={'mode':mode,'prefill':prefill,'scenario':scenario}
 examples.append({'input':inp,'trusted':trusted,'generated':generated})
 for count in range(len(generated)+1):rows.append({'input':inp,'count':count,'expected':parsed(generated[:count],mode,trusted)})
extra=[]
for label,mode,trusted,tokens in [
 ('utf8-bom-answer','fast',[],[7,8,9]+encode('\ufeff9')+[10,2]),
 ('newline-answer','fast',[],[7,8,9]+encode('9\n')+[10,2]),
 ('invalid-utf8','fast',[],[7,8,9,266,10,2]),
 ('unicode-certificate','trace',[],[7]+encode('计算：九🙂')+[8,9]+encode('9')+[10,2]),
 ('empty-trace','trace',[],[7,8,9]+encode('9')+[10,2]),
 ('nonempty-fast','fast',[],[7]+encode('x')+[8,9]+encode('9')+[10,2]),
 ('negative-zero','fast',[],[7,8,9]+encode('-0')+[10,2]),
 ('too-large','fast',[],[7,8,9]+encode('10001')+[10,2]),
 ('unknown-answer','fast',[],[7,8,9]+encode('NA')+[10,2]),
 ('invalid-id','fast',[],[7,8,9,267,10,2])]:extra.append({'label':label,'mode':mode,'trusted':trusted,'tokens':tokens,'expected':parsed(tokens,mode,trusted)})
shapes={'lab':(4,64,4,2,16),'d05':(24,1024,16,8,128),'d18':(32,2048,16,4,128),'d4':(36,3072,32,8,128),'d7':(32,4096,32,8,128),'a13':(32,4096,32,8,128)}
geometry=[]
for name,(layers,h,q,kv,d) in shapes.items():
 for tokens,batch,size in itertools.product([256,32768,262144],[1,2],[2,4]):
  explicit=sum(2*tokens*d*size for _ in range(batch) for _ in range(layers) for _ in range(kv))
  naive=sum(2*tokens*(h//q)*size for _ in range(batch) for _ in range(layers) for _ in range(kv))
  geometry.append({'input':{'preset':name,'tokens':tokens,'batch':batch,'bytes':size},'expected':{'qWidth':q*d,'kvWidth':kv*d,'naiveD':h//q,'naiveQWidth':h,'cacheBytes':explicit,'naiveBytes':naive,'ratio':d/(h/q)}})
out={'scope':'Original controlled examples, not model outputs','parser_reference':'Existing Lab146 Python codec; browser port independently compared at every token prefix','codec_sha256':hashlib.sha256((R/'labs/146-mode-boundaries/codec.py').read_bytes()).hexdigest(),'examples':examples,'protocol':rows,'extra':extra,'geometry':geometry}
with (D/'interactive-reference.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({'protocol_states':len(rows),'extra_boundaries':len(extra),'geometry':len(geometry)})
