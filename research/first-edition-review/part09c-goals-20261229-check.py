"""Recompute angular, cost and influence checks from the fixed Lab44 receipt."""
import json
from pathlib import Path
from part09_audit import sha,verify

REV='6caa6579daba9c79c83853e06cc4b0f6fb9690f0'


def check(lab,site,z,files):
    prefix='architecture-experiments/labs/44-latent-hybrid/'
    raw=z.read(prefix+'runs/2026-09-20-cpu-v1/report.json')
    assert sha(raw)==lab['report'] and lab['inMemory']
    ref=json.loads(raw)
    assert lab['sources']==ref['sources'] and len(lab['listings'])==7
    for file,h in lab['sources'].items():
        assert sha(z.read(prefix+file))==h
    assert sha(Path(__file__).with_name('part09a-goals-20261229-labs.py').read_bytes())==lab['meter']
    assert [row['flops'] for row in lab['paths']['rows']]==[5880,6408,6888,6664,5576,5320,6808,6152,6328]
    for row in lab['paths']['rows']:
        assert row['outputError']<2e-16 and row['gradientError']<2e-15 and row['cache']==560
        assert row['flops']-row['matmul']==sum(2*s['unitProducts'] for s in row['steps'])
    assert round(lab['paths']['wrongDenominator'],6)==.008029
    assert lab['checks']['evicted']==ref['early_eviction']['probes']['one_value_changed']['maximum_error']
    assert json.loads(files['docs/.vitepress/theme/data/hybrid-paths.json'])==dict(
        cases=lab['cases'],zeroGlobal=lab['checks']['zeroGlobal'])
    assert len(site['states'])==208 and len(lab['cases'])==7
    for w in (320,1280):
        for px in (17,22):
            expected=[[k,'exercise',px==17] for k in (905,906)]
            for i,r in enumerate(lab['cases']):
                entry=ref['hybrid'][r['group']]['patterns'][r['pattern']]
                assert r['bytes']==entry['outputs']['compact_chunks']['cache']['storage_bytes']
                for t,keys in enumerate(entry['reachability'][-1]):
                    assert r['gradient'][t]==[round(v,9) for v in entry['gradient_l1'][t]]
                    expected.append([906,i,t,''.join(map(str,keys)),format(r['gradient'][t][0],'.6f')])
                if r['group']=='single' and r['pattern']=='GL':
                    expected.append([906,'zero'])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[905,906],["tests/hybrid-paths.test.mjs","tests/math-rendering.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs"],check)
