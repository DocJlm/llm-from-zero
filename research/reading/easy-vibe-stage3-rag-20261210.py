"""Verify nine translation mappings from selected passages; no external requests or model calls."""
import sys
import json
import re
import posixpath
from fractions import Fraction
from pathlib import Path
from hashlib import sha1, sha256
from easy_vibe_backend_map import HERE, ROOT, INDEX, MANIFEST, LANGS
langs = LANGS + ['zh-tw']
tail = 'stage-3/ai-advanced/rag-introduction/index.md'
def get(l):
 path = f'docs/{l}/{tail}'
 item=INDEX[path]
 data=(ROOT/'.references/datawhalechina/easy-vibe'/path).read_bytes()
 assert len(data)==item['bytes'] and sha256(data).hexdigest()==item['sha256'] and sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==item['blob_sha']
 return item, {i:t.strip() for i,t in enumerate(data.decode().splitlines(),1) if t.strip()}

SELECT = [180,194,195,218,230,231,254,268,269,290,551,553,554,555,587]
CHINESE = [184,198,199,218,230,231,252,264,265,284,574,576,577,578,610]
BASE = Path(__file__)
REF = HERE/'easy-vibe-root-54.jsonl'


def images(path, rows):
    found = []
    for n,t in rows.items():
        for url in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',t):
            target = posixpath.normpath('docs'+url if url.startswith('/') else posixpath.join(posixpath.dirname(path),url))
            assert target in INDEX
            found.append([n,url,target,INDEX[target]['blob_sha']])
    assert len(set(r[2] for r in found))==len(found)==15
    return found


def metrics():
    # Original integer IDs, no model-generated scores, each list has 10 distinct items.
    relevant = {1,2,3,4,5}
    runs = {}
    for label, ranking in [('early',[1,2,3,6,7,8,9,10,11,12]),('late',[6,7,8,9,10,11,12,3,2,1])]:
        hits = [i for i,r in enumerate(ranking,1) if r in relevant]
        p,r = Fraction(len(hits),len(ranking)),Fraction(len(hits),len(relevant))
        row = dict(ids=ranking,hit_ranks=hits,precision=str(p),recall=str(r),f1=str(2*p*r/(p+r)),
                   reciprocal_rank=str(Fraction(1,hits[0])))
        assert (row['precision'],row['recall'],row['f1'])==('3/10','3/5','2/5')
        runs[label]=row
    assert runs['early']['reciprocal_rank']=='1' and runs['late']['reciprocal_rank']=='1/8'
    return dict(relevant=sorted(relevant),runs=runs)


def main():
    assert __debug__
    original, cn = get('zh-cn')
    canonical=json.loads(REF.read_text('utf-8-sig').splitlines()[0])
    assert canonical['path']==original['path'] and canonical['commit']==MANIFEST['commit']
    assert canonical['status']=='full_text_read' and canonical['knowledge_points']
    reference = images(original['path'],cn)
    notes = BASE.with_suffix('.jsonl')
    def hash_lines(rows, ids):
        return sha256('\n'.join(rows[n] for n in ids).encode()).hexdigest()
    report = dict(commit=MANIFEST['commit'],canonical_reading=REF.relative_to(ROOT).as_posix()+'#L1',
                  source=original['sha256'],canonical_selected=CHINESE,canonical_selected_sha256=hash_lines(cn,CHINESE),
                  canonical_images=reference,notes_sha256=sha256(notes.read_bytes()).hexdigest(),
                  arithmetic=metrics(),editions={})
    for l,line in zip(langs,notes.read_text('utf8').splitlines(),strict=True):
        item,rows = get(l)
        n = json.loads(line)
        assert n['repository']==MANIFEST['repository'] and n['commit']==report['commit']
        assert n['path']==item['path'] and n['blob_sha']==item['blob_sha'] and n['bytes']==item['bytes']
        assert n['canonical_blob_sha']==original['blob_sha'] and n['canonical_path']==original['path']
        assert n['canonical_reading']==report['canonical_reading']
        assert n['status']=='duplicate' and n['type']=='localized_translation'
        assert n['reviewed_nonempty']==SELECT and n['observation'] and set(n['observation_lines'])<=set(SELECT)
        assert n['verification']==BASE.with_suffix('.json').relative_to(ROOT).as_posix()
        refs = images(item['path'],rows)
        assert [r[2:] for r in refs]==[r[2:] for r in reference]
        scores = ['0.97','0.88','0.95','0.18','0.18','0.10']
        for ci,ti,score in zip([198,199,230,231,264,265],[194,195,230,231,268,269],scores,strict=True):
            assert score in cn[ci] and score in rows[ti]
        def levels(r):
            return [(i,len(t.split(' ')[0])) for i,t in r.items() if t.startswith(('# ','## '))]
        heads = levels(rows)
        assert [lv for _,lv in heads]==[lv for _,lv in levels(cn)]
        report['editions'][l]=dict(sha256=item['sha256'],selected_sha256=hash_lines(rows,SELECT),
                                   headings=heads,images=refs,nonempty=len(rows))
    out=BASE.with_suffix('.json')
    data=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
    if '--write' in sys.argv:
        out.write_bytes(data)
    else:
        assert out.read_bytes()==data
    print(len(report['editions']),len(SELECT),len(reference),report['arithmetic']['runs'])


if __name__=='__main__':
    main()
