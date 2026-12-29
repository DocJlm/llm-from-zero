"""Verify the six operations, all ring contributions, split pairs, and the byte ledger."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from part11_proof import ROOT,digest,save
from part12_parallel import record

PAGE='docs/zh-cn/course/12-training-systems/distributed-collectives.md'
SELF=Path(__file__).resolve()


def verify(r):
    values=[[1,2,3,4],[10,20,30,40],[-1,-2,-3,-4],[5,6,7,8]]
    ranks=range(4)
    sums=list(map(sum,zip(*values)))
    direct=r['phases']
    row=lambda items:[o['value'] for o in items]
    assert [row(a) for a in direct['broadcast']['outputs']]==[values[2]]*4
    assert [row(a) if a else a for a in direct['reduce']['outputs']]==[None,None,sums,None]
    assert [row(a) for a in direct['all_gather']['outputs']]==[sum(values,[])]*4
    assert [row(a) for a in direct['all_to_all']['outputs']]==[list(c) for c in zip(*values)]
    assert [row(a) for a in direct['ring']['all_reduce']]==[sums]*4
    assert [row(a) for a in direct['ring']['reduce_scatter']]==[[x] for x in sums]
    group=direct['subgroup']
    assert group['global_members']==[1,3] and group['divisor']==2
    for local,member in enumerate((1,3)):
        assert group['local_to_global'][local]=={'local':local,'global':member}
        assert group['outputs'][str(member)]==[dict(value=v,origins=[[1,i],[3,i]]) for i,v in enumerate(sums)]
    phases=Counter(m['phase'] for m in r['messages'] if m['remote'])
    assert sum(phases.values())==61 and phases['ring']==24 and len(r['messages'])==72
    variable=direct['variable_all_to_all']
    send=[[1,0,2,0],[0,1,0,1],[1,1,0,0],[0,0,1,0]]
    assert [row(o) for o in variable['outputs']]==[[100,300],[210,310],[120,121,420],[230]]
    assert sorted((p['src'],p['dst'],p['send_rows'],p['receive_rows']) for p in variable['pairs'])==[
        (i,j,send[i][j],send[i][j]) for i in ranks for j in ranks]
    assert [send[i][2] for i in ranks]==[2,0,0,1]
    remote=[send[i][j] for i in ranks for j in ranks if i!=j and send[i][j]]
    assert len(remote)==5 and sum(remote)==6 and sum(remote)*12==72
    assert len(r['metadata_rejections'])==4 and all(x['rejected'] and x['new_messages']==0 for x in r['metadata_rejections'])
    assert F(8,4)==2 and F(2+4-2,3)==F(4,3) and F(2+4-2,4)==1
    assert F(64,1024)*250==F('15.625') and F(112,1024)*250==F('27.34375')
    return dict(remote=dict(phases),splits=send,world=sums)


def walk(r):
    states=r['ring_snapshots']
    assert len(states)==7
    cases={str(i):[] for i in range(4)}
    for t in range(6):
        rows=[m for m in r['messages'] if m['phase']=='ring' and m['round']==t]
        assert sorted(x['src'] for x in rows)==sorted(x['chunk'] for x in rows)==list(range(4))
        before=states[t]['ranks']
        after=states[t+1]['ranks']
        for packet in rows:
            src,dst,c=(packet[k] for k in ('src','dst','chunk'))
            assert dst==(src+1)%4 and c==(src-t-1)%4 and packet['payload_bytes']==8
            old,sent,got=before[dst][c],before[src][c],after[dst][c]
            assert [sent['value']]==packet['values'] and [sent['origins']]==packet['contributors']
            if t<3:
                assert not set(map(tuple,sent['origins'])).intersection(map(tuple,old['origins']))
                assert got['value']==sent['value']+old['value']
                assert got['origins']==sorted(sent['origins']+old['origins'])
                if t==2:assert dst==c
            else:assert sent==got
            assert len(got['origins'])==min(t+2,4)
            assert all(after[i][c]==before[i][c] for i in range(4) if i!=dst)
            slots=[]
            for i in range(4):
                item=after[i][c]
                assert sum(states[0]['ranks'][j][k]['value'] for j,k in item['origins'])==item['value']
                slots.append([item['value'],[j for j,k in item['origins']]])
            cases[str(c)].append([src,dst,sent['value'],old['value'],slots])
    return cases


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,ref=record(71)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},cases=walk(ref),outputs=verify(ref)))
