"""Independently reconstruct all pixel hashes and compare all-frame split overlap."""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import hashlib,json,traceback
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'results/b-data-independent-audit-v1.json'


def sha(b):return hashlib.sha256(b).hexdigest()
def identity(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=sha(b))


def main():
    assert not OUT.exists()
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),versions=[],passed=False,failure=None,
                method='independent numpy raster masks, no builder import or frame_bytes call',script=identity(Path(__file__)))
    try:
        yy,xx=np.mgrid[0:64,0:64];cache={}
        for version,directory in [('v1','b-data-first-v1'),('v2','b-data-family-v2')]:
            cfg=json.loads((HERE/f'b-data-inputs-{version}.json').read_bytes())
            path=HERE/'results'/directory/'clips.jsonl'
            rows=[json.loads(s) for s in path.read_text(encoding='utf8').splitlines()]
            for r in rows:
                assert r['shape']==[9,64,64,3] and r['timestamps']==[i*.25 for i in range(9)]
                x0,y0=r['positions'][0];d,s=r['condition'];assert r['positions']==[[x0+d*s*i,y0] for i in range(9)]
                frames=[]
                for x,y in r['positions']:
                    key=(x,y,r['color'])
                    if key not in cache:
                        assert 0<=x<=56 and 0<=y<=56
                        a=np.full((64,64,3),16,dtype=np.uint8)
                        mask=(xx>=x)&(xx<x+8)&(yy>=y)&(yy<y+8)
                        a[mask]=cfg['colors'][r['color']]
                        a[(xx>=x)&(xx<x+2)&(yy>=y)&(yy<y+2)]=0
                        assert np.count_nonzero(np.any(a!=16,axis=2))==64
                        cache[key]=a.tobytes(order='C')
                    frames.append(cache[key])
                assert [sha(b) for b in frames]==r['frame_sha256']
                assert sha(frames[0])==r['first_frame_sha256'] and sha(b''.join(frames))==r['clip_rgb_sha256']
            assert dict(Counter(r['split'] for r in rows))==cfg['expected_clip_counts']
            sets={s:set(h for r in rows if r['split']==s for h in r['frame_sha256']) for s in ['train','validation','test','test_speed_ood']}
            pairs=[('train','validation'),('train','test'),('validation','test'),('train','test_speed_ood'),('validation','test_speed_ood')]
            overlap={a+'__'+b:len(sets[a]&sets[b]) for a,b in pairs}
            if version=='v1':assert [overlap[a+'__'+b] for a,b in pairs[:3]]==[215,173,113]
            else:assert all(v==0 for v in overlap.values())
            report['versions'].append(dict(version=version,index=identity(path),clips=len(rows),frame_occurrences_verified=len(rows)*9,
                all_frame_overlap=overlap,all_frame_split_gate_passed=version=='v2',all_pixel_hashes_verified=True))
        report['passed']=True
    except Exception:report['failure']=traceback.format_exc()
    finally:
        report['completed_at']=datetime.now(timezone.utc).isoformat()
        OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False))
    if not report['passed']:raise SystemExit(1)


if __name__=='__main__':main()
