"""Follow each route through both permutations and recompute fixed linear expert derivatives."""
from pathlib import Path
from part11_proof import ROOT,digest,save,listings
from part12_parallel import record

PAGE='docs/zh-cn/course/12-training-systems/expert-parallel-training.md'
SELF=Path(__file__).resolve()


def inspect(record,cfg,combine):
    original=record['config']['fixed_routes_linear_experts']
    assert all(original[k]==v for k,v in cfg.items())
    candidate=record['candidate']
    f,b=candidate['forward'],candidate['backward']
    assert f['Y']==record['reference']['forward']['Y']
    assert candidate['expert_route_ids']==[[0,4,6],[2,5],[1,3,7],[]]
    groups=candidate['layout']
    for i,source in enumerate(groups['source']):
        assert source['send_splits']==[[2,2],[3,1]][i]
        for j,dest in enumerate(groups['destination']):
            assert source['send_splits'][j]==dest['receive_splits'][i]
    for layout in [*groups['source'],*groups['destination']]:
        p=layout['permutation']
        assert [layout['inverse'][j] for j in p]==list(range(len(p)))
    flat=lambda rows:[r for rank in rows for r in rank]
    fields=['source_packed','destination_received','expert_ordered','destination_restored','source_returned_packed']
    for stage in [f,b]:
        for name in fields:
            assert sorted(k['route_id'] for k in flat(stage[name]))==list(range(8))
    data={}
    dx=[[0.,0.] for _ in range(4)]
    dw=[[[0.,0.],[0.,0.]] for _ in range(4)]
    for line in flat(f['expert_outputs']):
        i=line['route_id']
        t,slot=divmod(i,2)
        expert=cfg['expert_ids'][t][slot]
        src=cfg['token_owner'][t]
        dst=cfg['expert_owner'][expert]
        w=cfg['route_weights'][t][slot]
        assert [line[n] for n in ['token','slot','expert','source','destination','weight']]==[t,slot,expert,src,dst,w]
        assert cfg['independent_reference_P'][t][expert]==w
        x,g,W=cfg['X'][t],cfg['upstream_G'][t],cfg['W'][expert]
        z=[sum(a*v for a,v in zip(row,x)) for row in W]
        assert z==line['z'] and [w*v for v in z]==line['weighted_z']
        grad,=[r for r in flat(b['expert_outputs']) if r['route_id']==i]
        assert grad['g']==g and grad['cached_weight']==w
        for j in (0,1):
            delta=w*sum(g[k]*W[k][j] for k in (0,1))
            assert grad['dx_route'][j]==delta
            dx[t][j]+=delta
            for k in (0,1):
                update=w*g[k]*x[j]
                assert grad['dW_contribution'][k][j]==update
                dw[expert][k][j]+=update
        journey=[]
        for name,owner in zip(fields,[src,dst,dst,dst,src]):
            ids=[r['route_id'] for r in f[name][owner]]
            assert ids==[r['route_id'] for r in b[name][owner]] and i in ids
            journey.append(ids)
        assert journey[0]==journey[-1] and journey[1]==journey[-2]
        data[str(i)]=dict(token=t,expert=expert,weight=w,src=src,dst=dst,journey=journey,z=z,
                          weighted=line['weighted_z'],dx=grad['dx_route'],Y=f['Y'][t],dX=b['dX'][t])
    rows=[dict(token=r['token'],weighted_output=r['weighted_z']) for r in flat(f['source_returned_packed'])]
    assert combine(rows,4,2)==f['Y']==combine(rows[::-1],4,2)
    assert dw==b['dW'] and dx==b['dX'] and dw[-1]==[[0,0],[0,0]]
    assert sum(g*v for r,t in zip(cfg['upstream_G'],f['Y']) for g,v in zip(r,t))==f['loss']==2
    assert len(candidate['transfers'])==32
    for name,stats in record['logical_payload']['by_direction'].items():
        transfers=[r for r in candidate['transfers'] if r['direction']==name]
        assert sorted(r['route_id'] for r in transfers)==list(range(8))
        assert sorted(r['route_id'] for r in transfers if r['remote'])==[1,3,4,5,6]
        assert sum(r['total_send_bytes'] for r in transfers)==stats['total']==(120 if name=='forward_to_expert' else 80)
    assert record['logical_payload']['total_remote_send_bytes']==360
    return data


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,r=record(76)
    (a,x),(b,y)=listings(PAGE,2)
    cases=inspect(r,b['expert_input'],a['combine_weighted_routes'])
    groups=[]
    for rank in range(8):
        t,c,d=rank%2,rank//2%2,rank//4
        ep,dp=rank%2,rank//2
        assert t+2*c+4*d==ep+2*dp==rank
        groups.append([[t+2*c,t+2*c+4],[2*dp,2*dp+1],list(range(ep,8,2))])
    assert groups[2]==[[2,6],[2,3],[0,2,4,6]]
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},cases=cases,groups=groups,listings=[x,y]))
