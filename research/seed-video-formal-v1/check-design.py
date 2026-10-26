"""Finite geometry and accounting checks for the written design; no training entry point."""
from pathlib import Path
import itertools,json
D=Path(__file__).resolve().parent
paths=0
for s,hA,vA,kA,hB,vB,kB,actor in itertools.product(range(4),[-1,1],[-1,1],[4,8],[-1,1],[-1,1],[4,8],['A','B']):
    xy=[]
    for name,x0,y0,h,v,k in [('A',7,12+s,hA,vA,kA),('B',24,16+s,hB,vB,kB)]:
        effective=-v if name==actor else v
        trajectory=[(x0+h*(min(f,k)//2),y0+effective*(max(0,f-k)//2)) for f in range(13)]
        assert all(3<=x<=28 and 2<=y<=29 for x,y in trajectory)
        assert len(set(trajectory))>1
        xy.append(trajectory)
    assert all(b[0]-a[0]>=7 for a,b in zip(*xy))
    paths+=1
assert paths==512
vocab='PAD EDIT A B H+ H- V+ V- K4 K8 KEEP SWAP LEFT RIGHT RED GREEN BLUE YELLOW BG0 BG1 BG2 BG3 MASK EOS'.split()
assert len(vocab)==len(set(vocab))==24
assert 74256+(24-12)*48+9*48==75264
assert 192*128+32*128+32*128==32768
assert 32*128*9==36864 and 768*9==6912
assert 8*4*217**2*4==6027392 and 8*4*455**2*4==26499200
assert 75264*16==1204224 and 79524*16==1272384
assert 13*32*32*3==39936 and 32000*2==64000
configs=[(1,2,4),(2,2,2),(4,2,1),(8,1,1)]
assert all(world*micro*accum==8 for world,micro,accum in configs)
result={'passed':True,'original_geometry_configurations':paths,'frames_checked_per_configuration':26,
 'vocabulary':24,'B1_parameters_formula':75264,'B1_requests':32768,'B1_primary_test_outputs_design':36864,
 'B2_primary_test_outputs_design':6912,'B1_raw_test_pixel_bytes_design':36864*39936,
 'B2_raw_test_PCM_bytes_design':6912*64000,'global_batch_in_all_four_topologies':8,
 'model_instantiated':False,'training_runs':0,'resource_estimates_not_measurements':True}
with (D/'design-check.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2);f.write('\n')
print(json.dumps(result))
