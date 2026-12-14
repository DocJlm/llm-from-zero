"""Reconcile the scope of upstream HIP profiling and timing tables without running a GPU."""
import csv
from decimal import Decimal
from io import StringIO
import json

from systems_attachment_evidence import Attachments,cache,media

IDS = [70,71,78,103,113,124,132,156]
PREVIOUS = media.MAN/"systems-score-sheets-20261214.json"
PIN = "7f987c1c6bac83543cd0c03d12a56d08478bd87cc3ee28d325361ac38c03628f"


def table(b,i):
    rows = list(csv.reader(StringIO(b.raw(i).decode('utf-8-sig'))))
    keys = rows[0]
    assert len(set(keys))==len(keys)
    return [dict(zip(keys,r,strict=True)) for r in rows[1:]]


def timing(b):
    timing_rows = table(b,71)
    assert timing_rows==json.loads(b.raw(72))
    src = b.raw(68).decode()
    assert '2.0 * static_cast<double>(args.size) * sizeof(float)' in src
    assert '(8.0 * static_cast<double>(args.size))' in src
    assert '--warmup 1 --repeat 1' in b.raw(74).decode()
    assert 'summary[metric] = _format_number(median(values))' in b.raw(75).decode()
    n = 16777216
    half = Decimal('0.0000005')
    checks = []
    for r in timing_rows:
        assert r['shape']==f'N={n}' and r['dtype']=='fp32' and r['run_count']=='3'
        assert (r['warmup'],r['repeat'])==('10','50') and r['timed']=='1'
        assert all(r[k]=='OK' for k in ['correct','precheck','postcheck'])
        for metric in ('median_ms','min_ms','mean_ms','logical_bandwidth_gbs','tflops'):
            assert Decimal(r[metric+'_process_min'])<=Decimal(r[metric])<=Decimal(r[metric+'_process_max'])
        for key,inv in [('', ''),('_process_min','_process_max'),('_process_max','_process_min')]:
            t = Decimal(r['median_ms'+key])
            # Joint feasibility: all three rounded quantities must admit a common latent time.
            lo,hi = t-half,t+half
            for field,scale in [('logical_bandwidth_gbs',10**6),('tflops',10**9)]:
                rate = Decimal(r[field+inv])
                k = Decimal(8*n)/scale
                lo,hi = max(lo,k/(rate+half)),min(hi,k/(rate-half))
            assert lo<hi
            checks.append([r['implementation'],'median_ms'+key,str(t),r['logical_bandwidth_gbs'+inv],r['tflops'+inv]])
    return checks


def check(b):
    assert 'by-nc-sa/4.0' in b.raw(62).decode()
    data = {}
    for i in [70,78,103,113,124,132,156]:
        p,t = table(b,i),table(b,i+1)
        def key(r):
            return (r.get('experiment',str(i)),r['implementation'])
        pkeys,tkeys = [{key(r) for r in rows} for rows in [p,t]]
        assert len(pkeys)==len(p) and len(tkeys)==len(t) and pkeys<=tkeys
        assert tkeys-pkeys==({('113','torch-mm')} if i==113 else set())
        compact = []
        for r in p:
            if i<=78:
                names = r['unique_kernel_names'].split(';')
                count = int(r['dispatch_count'])
            else:
                assert r['source']==r['implementation']+'_kernel_trace.csv'
                assert all(v.isdecimal() or v=='unavailable' for v in list(r.values())[4:])
                names = r['kernel_names'].split(';')
                count = int(r['trace_dispatches'])
            assert count>=len(names)==len(set(names))
            kinds = [s for s in ('copyBuffer','fillBuffer','reduce_kernel','vectorized_elementwise')
                     if any(s in name for name in names)]
            compact.append(dict(key=key(r),events=count,names=len(names),other=kinds,
                                unavailable=[k for k,v in r.items() if v=='unavailable']))
        data[i] = compact
    assert [[x['events'] for x in v] for v in data.values()]==[
        [5,5],[3,3,3,5,5,5,6,6],[18,6,6,6],[7,7,62,62],[18,6,25,25],[7,7,24,24],[14,14,20,15,15]]
    assert [v['key'][0] for v in data[78] if v['key'][1]=='stride-1']==['global-memory','lds-banks']
    assert all(x['names']==18 and len(x['other'])==4 for x in data[113][2:])
    launch = b.raw(107).decode()
    assert 'PROFILE_WARMUP:-0' in launch and 'PROFILE_REPEAT:-5' in launch
    softmax = b.raw(109).decode()
    assert all(x in softmax for x in ('extern __shared__ float shared[]',
               'static_cast<std::size_t>(args.block) * sizeof(float)',
               'softmax_fused_lds, row_grid, block, lds_bytes'))
    fused = table(b,103)[1]
    assert fused['lds_block_size']=='0' and fused['workgroup_size_x']=='256'
    red = b.raw(160).decode()
    assert red.count('hipLaunchKernelGGL(local_wave_partial_kernel,')==2
    assert data[156][2]['names']==3 and data[156][2]['other']==['copyBuffer','fillBuffer']
    return dict(profiles=data,timing=timing(b),profile_rows=sum(map(len,data.values())),
                timed_without_trace=['torch-mm'],dynamic_request_if_256_threads_fp32=256*4,
                ran_gpu=False)


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
