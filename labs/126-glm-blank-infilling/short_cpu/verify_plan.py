"""Reconstruct this plan in the full repository from the root with Python 3.13.7."""
from pathlib import Path
from hashlib import sha256
import json,random,math
texts=["Red cap.","Put a blue key in box B.", "Two pale cups stand on the shelf.","小雨把红球放进箱子里，关好盖子。", "Pick A.", "The last bus leaves at six.", "She put the blue key beside the lamp.", "窗边有两杯水，桌上放了一本书和三个信封。"]
r=random.Random(20261021)
stream=random.Random(20261022)
order=random.Random(20261023)
rows=[]
for _ in range(4):
 keys=list(range(8))
 stream.shuffle(keys)
 for k in keys:
  n=len(texts[k].encode())
  left=(15*n+99)//100
  mask=[]
  while left:
   length=r.choices(range(1,33),[3**k/math.factorial(k) for k in range(1,33)])[0]
   length=min(left,length)
   def starts(w):return [i for i in range(n-w+1) if all(i+w<a or i>b for a,b in mask)]
   while not starts(length):
    length-=1
    assert length>0
   a=r.choice(starts(length));mask.append([a,a+length]);left-=length
  mask.sort()
  p=list(range(len(mask)));order.shuffle(p)
  rows.append(dict(text=k,spans=mask,shuffle=p,D=sum(b-a+1 for a,b in mask)))
def sha(f):return sha256(Path(f).read_bytes()).hexdigest()
d=dict(scope='Original short UTF-8 fixtures. Zero-based byte spans [a,b), before ENC. Not TinyStories or a benchmark.',texts=texts,rows=rows,
windows=[sum(t['D'] for t in rows[j:j+4]) for j in range(0,32,4)],seeds=[17,29,43],tracks=['left','shuffle','baseline','egs','input-lr'],resume_after=4,
check='FP32 CPU, all eight windows of four examples each. Restart in a separate process after four, require identical steps, state and RNG within each environment. Incorrect prefix only for leakage test. FP64 CPU DDP and grouped attention use atol=1e-10. No model weights or GPU.',
cache=dict(prompt=[8,32],new=3,query_heads=8,groups=[2,4],dim=4,layers=2,seed=17),design_sha256={p.name:sha(p/'RESEARCH-DESIGN-V1.md') for p in sorted(Path('labs').glob('12[678]-*'))})
output=Path(__file__).with_name("plan.json")
assert output.read_bytes()==(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
print(sha(output), d["windows"], sum(d["windows"]))
