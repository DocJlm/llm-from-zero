"""Follow original figure references and separate table structure from local row evidence."""
from functools import lru_cache
import json
from pathlib import Path
import re

import systems_media_evidence as media
import systems_detached_media as cache

NAME=Path(__file__).stem
PRIOR=media.MAN/'hello-agents-workflows-20261226.json'
CHECK='0ed34fb5de128fccd4b5520d832d5c30767de1d5d8102904be9983a4dd216d88'
REPO='datawhalechina/hello-agents'
# Visible field names transcribed from two images, not database metadata or an OCR result.
VISIBLE={2275:['id','name','age','sex'],2518:['ID','subject','name','type','title','level','time','department']}


def local_example():
    # Authored input only. A record with one exercise count is not evidence for another record.
    def check(columns,rows,target,claim):
        if not {'label','count'}<=set(columns):
            return 'missing_field'
        found=[r for r in rows if r['label']==target]
        if len(found)!=1:
            return 'multiple_rows' if found else 'absent'
        value=found[0].get('count')
        if type(value)!=int:
            return 'unrecorded_or_wrong_type'
        return 'supported' if value==claim else 'conflict'
    cols=['id','label','count']
    row={'id':1,'label':'A','count':4}
    other={'id':2,'label':'A','count':7}
    probes=[
        (['id','label','title'],[],'missing_field'),
        (cols,[],'absent'),
        (cols,[dict(row,label='B')],'absent'),
        (cols,[row,other],'multiple_rows'),
        (cols,[other,row],'multiple_rows'),
        (cols,[dict(row,count=None)],'unrecorded_or_wrong_type'),
        (cols,[dict(row,count='4')],'unrecorded_or_wrong_type'),
        (cols,[other],'conflict'),
        (cols,[row],'supported')]
    output=[]
    for columns,rows,want in probes:
        result=check(columns,rows,'A',4)
        assert result==want
        output.append(dict(columns=columns,rows=rows,result=result))
    return dict(origin='authored',target='A',claim=4,examples=output)


class Corpus(media.Corpus):
    @lru_cache(None)
    def document(self,repo,path):
        return super().document(repo,path)


def run():
    assert media.digest(PRIOR.read_bytes())==CHECK
    before=media.read(PRIOR)
    assert before['inputs'][REPO]==media.tree(REPO)[0]
    ledger=NAME+'.jsonl'
    corpus=Corpus()
    old=list(before['progress']['notes'])
    assert media.progress(old,corpus.media)==before['progress']
    result=corpus.review(ledger,old)
    assert len(result['images'])==26 and result['progress']['outside']==136
    docs=corpus.media
    assert all(r['prior']=='full_text_read' for r in result['sources']) and len(result['sources'])==2
    chapter=docs[2275]['source_references'][0]['path']
    text=corpus.document(REPO,chapter).decode().splitlines()
    bound={r['row']:img for img in before['images'] for r in img['locations']}
    checked={n['row'] for n in media.rows(media.D/ledger)}
    pairs,steps=[],[]
    for i in range(2259,2285):
        row=docs[i]
        assert row['path'].startswith('Extra-Chapter/images/Extra03-figures/')
        media.original(row)
        hit,=list(media.anchors(corpus.document(REPO,chapter),chapter,row['path']))
        number=int(re.fullmatch(r'image(\d+)',Path(row['path']).stem)[1])
        assert text[hit['line']].strip().startswith('<p>图'+str(number)+' ')
        entry=dict(row=i,figure=number,line=hit['line'])
        if i in bound:
            prior=bound[i]
            assert row['blob_sha']==prior['blob'] and i not in checked
            peer,=[loc['row'] for loc in prior['locations'] if loc['row']!=i]
            assert docs[peer]['blob_sha']==row['blob_sha']
            entry.update(shared_with=peer)
            pairs.append([i,peer])
        else:
            assert i in checked
        steps.append(entry)
    assert len(pairs)==7 and sorted(s['figure'] for s in steps)==list(range(1,27))
    assert [2276,2503] in pairs and [2277,2504] in pairs
    assert docs[2275]['blob_sha']!=docs[2518]['blob_sha']
    for i in VISIBLE:
        obj=media.picture(media.verified(docs[i]))
        if i==2518:
            assert bound[i]['sha256']==obj['sha256']
        else:
            assert obj['sha256']==next(r['sha256'] for r in result['images'] if r['representative']==i)
    assert {i:'age' in names for i,names in VISIBLE.items()}=={2275:True,2518:False}
    assert docs[2266]['blob_sha']!=docs[2501]['blob_sha']
    intro=docs[2194]['source_references'][0]['path']
    guide=corpus.document(REPO,intro)
    alt=[]
    for i in range(2194,2201):
        raw=docs[i]
        ref,=list(media.anchors(guide,intro,raw['path']))
        label=re.search(r'!\[([^]]*)\]',guide.decode().splitlines()[ref['line']-1])[1]
        if label!=Path(raw['path']).stem:
            alt.append(i)
    result.update(previous=dict(file=PRIOR.name,sha256=CHECK),
                  script=media.digest(Path(__file__).read_bytes()),cache=media.digest(Path(cache.__file__).read_bytes()),
                  chapter=chapter,all_figures=sorted(steps,key=lambda r:r['figure']),
                  text_label_differs_from_stem=alt,visual_transcription=VISIBLE,
                  illustration=local_example())
    (media.MAN/(NAME+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result['progress']['paths'],result['progress']['by_repository'],len(pairs),alt,
          len(result['illustration']['examples']))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with cache.detached():
        run()
