"""Check tensor slices and attention ownership against the frozen arithmetic experiment."""
from pathlib import Path
from itertools import product
from collections import Counter
import math
from part11_proof import ROOT,digest,save,listings
from part12_parallel import record

PAGE='docs/zh-cn/course/12-training-systems/tensor-sequence-context-parallel.md'
SELF=Path(__file__).resolve()


def near(a,b):
    assert math.isfinite(a) and math.isfinite(b)
    assert abs(a-b)<=1e-12+1e-10*abs(b),(a,b)


def groups(spec):
    assert [spec[k] for k in ('tp','cp','dp','pp','ep')]==[2,2,2,1,1]
    world={t+2*c+4*d:[t,c,d] for t,c,d in product(range(2),repeat=3)}
    assert sorted(world)==list(range(8))
    cases={}
    for name,change in {'TP':[0],'CP':[1],'DP':[2],'DP+CP':[1,2]}.items():
        entries=[]
        for r in range(8):
            local=world[r]
            members=sorted(n for n,coords in world.items() if all(a==b or i in change
                           for i,(a,b) in enumerate(zip(local,coords))))
            entries.append([local,members,change])
        cases[name]=entries
    assert [items[5][1] for items in cases.values()]==[[4,5],[5,7],[1,5],[1,3,5,7]]
    return cases


def mlp(x,t):
    f,b=t['forward'],t['backward']
    grad=b['gradients']
    R=x['upstream_numerator']
    assert sum(len(r) for r in x['A']+x['B'])+len(x['a'])+len(x['c'])==22
    for i in range(4):
        for col in range(2):
            near(sum(o['Z_partial'][i][col] for o in f['owners'])+x['c'][col],f['Z'][i][col])
            near(sum(o['dX_partial'][i][col] for o in b['owners']),grad['X'][i][col])
            for rank in range(2):
                entry=f['owners'][rank]
                assert entry['feature_indices']==[2*rank,2*rank+1]
                j=2*rank+col
                assert entry['A'][i%2][col]==x['A'][i%2][j]
                assert entry['B'][col]==x['B'][j]
                near(f['H'][i][j],entry['H'][i][col])
    near(sum(R[i][k]*f['Z'][i][k] for i,k in product(range(4),range(2)))/4,f['L'])
    local=[[sum(R[i][k] for i in block)/4 for k in range(2)] for block in ((0,1),(2,3))]
    assert local==[[.3125,.125],[-.125,.0625]]
    if t['id']=='mlp_tp_sp':
        assert [item['dc'] for item in b['c_partials']]==local
    else:assert f['logical_loss_copies_counted']==1
    assert grad['c']==[sum(z) for z in zip(*local)]==[.1875,.1875]


def attention(x,t):
    f,b=t['forward'],t['backward']
    G=[[v/4 for v in row] for row in x['upstream_numerator']]
    P=f['P']
    for i,row in enumerate(P):
        assert f['mask'][i]==[j<=i for j in range(4)]
        assert all(v==0. for v in row[i+1:]) and all(v>0. for v in row[:i+1])
        near(sum(row),1.)
        for c in range(2):
            near(sum(row[j]*x['V'][j][c] for j in range(4)),f['O'][i][c])
    for rank,o in enumerate(b['owners']):
        assert o['global_positions']==[rank*2,rank*2+1]
        for j,c in product(range(4),range(2)):
            dv=sum(P[i][j]*G[i][c] for i in o['global_positions'])
            near(dv,o['dV_partial'][j][c])
            dk=0.
            for i in o['global_positions']:
                ds=P[i][j]*sum(G[i][a]*(x['V'][j][a]-f['O'][i][a]) for a in range(2))
                dk+=ds*x['Q'][i][c]/math.sqrt(2)
            near(dk,o['dK_partial'][j][c])
    for j,c in product(range(4),range(2)):
        target=b['kv_gradient_shards'][j//2]
        assert target['global_positions'][j%2]==j and target['rank']==j//2
        for tag in ['K','V']:
            value=sum(o['d'+tag+'_partial'][j][c] for o in b['owners'])
            near(value,target['d'+tag][j%2][c])
            near(value,b['gradients'][tag][j][c])
    masses=[sum(P[i][:2]) for i in [2,3]]
    assert [round(x,6) for x in masses]==[.802224,.526078]
    return masses


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,r=record(74)
    fixed=r['fixture']
    (s,a),(t,b)=listings(PAGE,2)
    values=s['mlp_input'],t['context_input']
    for src,label in zip(values,['mlp','context_attention']):
        for k,v in src.items():assert v==fixed[label][k]
    paths={item['id']:item for item in r['paths']}
    for label in ('mlp_tp','mlp_tp_sp'):mlp(values[0],paths[label])
    masses=attention(values[1],paths['attention_cp'])
    groups_checked=Counter()
    for row in r['comparisons']:
        near(row['candidate'],row['reference'])
        groups_checked[row['field'].split('/')[0]]+=1
    assert groups_checked==dict(mlp_tp=71,mlp_tp_sp=71,attention_cp=65)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},cases=groups(fixed['group_table_only']),
                   listings=[a,b],remote=masses,pairs=groups_checked))
