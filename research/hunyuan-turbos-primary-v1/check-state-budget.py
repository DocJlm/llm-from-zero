from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,localcontext
import itertools,json,struct,math
D=Path(__file__).resolve().parent
def then(left,right):return (right[0]*left[0],right[0]*left[1]+right[1])
def reduce(items):
 pair=(F(1),F(0))
 for item in items:pair=then(pair,item)
 return pair
def apply(pair,h):return pair[0]*h+pair[1]
alphabet=[(F(1),F(1)),(F(1,2),F(-1)),(F(0),F(2)),(F(1),F(0))];sequences=0;chunk_checks=0;prefix_checks=0;cross_checks=0
for n in range(7):
 for seq in itertools.product(alphabet,repeat=n):
  sequences+=1
  for h0 in [F(-2),F(0),F(3)]:
   h=h0
   for i,pair in enumerate(seq):h=apply(pair,h);assert apply(reduce(seq[:i+1]),h0)==h;prefix_checks+=1
   for cut in range(n+1):assert apply(then(reduce(seq[:cut]),reduce(seq[cut:])),h0)==h;chunk_checks+=1
   chunks=[seq[i:i+2] for i in range(0,n,2)];affines=[reduce(c) for c in chunks]
   # Each zero-initialized local contribution is propagated through all later decays.
   propagated=sum((p[1]*math.prod(q[0] for q in affines[i+1:]) for i,p in enumerate(affines)),F(0));propagated+=math.prod(p[0] for p in affines)*h0;assert propagated==h;cross_checks+=1
for a,b,c in itertools.product(alphabet,repeat=3):assert then(then(a,b),c)==then(a,then(b,c))
assert then(alphabet[0],alphabet[1])!=then(alphabet[1],alphabet[0]);assert apply((F(0),F(2)),F(100))==apply((F(0),F(2)),F(-100))
def f32(x):return struct.unpack('f',struct.pack('f',x))[0]
def f16(x):return struct.unpack('e',struct.pack('e',x))[0]
def bf16(x):
 bits=struct.unpack('I',struct.pack('f',x))[0];rounded=(bits+0x7fff+((bits>>16)&1))&0xffff0000;return struct.unpack('f',struct.pack('I',rounded))[0]
assert bf16(1+2**-8)==1 and bf16(1+3*2**-8)==1+2**-6
precision=[]
for n in [128,1024,8192]:
 with localcontext() as ctx:ctx.prec=80;expected=1-Decimal('.999')**n
 values={}
 for name,cast in [('FP64',float),('FP32',f32),('FP16',f16),('BF16',bf16)]:
  state=0.
  for _ in range(n):state=cast(.999*state+.001)
  assert math.isfinite(state);values[name]={'final_state':state,'absolute_error_vs_80digit_closed_form':float(abs(Decimal.from_float(state)-expected))}
 precision.append({'steps':n,'reference':str(expected),'state_only_rounding':True,'values':values})
geometry=[]
for (la,lm),batch,tokens,ad,md,statebytes in itertools.product([(1,2),(7,57)],[1,2],[256,32768,262144],[80,128],[80,160],[2,4]):
 kv=2*batch*tokens*la*8*ad*2;ssm=batch*lm*64*md*128*statebytes
 geometry.append({'attention_layers':la,'SSM_layers':lm,'batch':batch,'tokens':tokens,'assumed_attention_head_dim':ad,'assumed_SSM_head_dim':md,'state_bytes_each':statebytes,'KV_BF16_bytes':kv,'SSM_state_bytes':ssm,'conv_state_and_other_buffers_excluded':True})
result={'passed':True,'scope':'Original exact affine arithmetic, scalar state-rounding demonstration and conditional memory formulas; not model execution or reported TurboS hardware','sequences':sequences,'prefix_checks':prefix_checks,'two_chunk_checks':chunk_checks,'local_contribution_checks':cross_checks,'associativity_checks':64,'reset_noninvertibility_checked':True,'identity_padding_checked_in_alphabet':True,'precision':precision,'geometry_count':len(geometry),'geometry':geometry,'unknown_original_dimensions':['attention_head_dim not explicitly stated; H/Q is a conditional assumption','SSM expanded projection/head_dim and convolution cache details missing'],'new_neural_forward_training_GPU':0}
with (D/'state-budget-reference.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k!='geometry'},ensure_ascii=False))
