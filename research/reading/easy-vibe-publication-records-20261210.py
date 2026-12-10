"""Recheck localized passages, tutorial structure and metadata (without publishing)."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import sys

from easy_vibe_backend_map import INDEX, MANIFEST, ROOT

FILE = Path(__file__)
passages = import_module('easy-vibe-stage3-controls-20261210')
structure = import_module('easy-vibe-spec-variants-20261210').structure


def image_names(text):
    return [p.rsplit('/',1)[-1] for p in re.findall(r'!\[[^\]]*\]\(([^)]+)\)', '\n'.join(text))]


def check():
    notes = [json.loads(s) for s in FILE.with_suffix('.jsonl').read_text('utf8').splitlines()]
    assert len(notes)==len({n['path'] for n in notes})==18
    editions = []
    for n in notes:
        p, cn = n['path'], n['canonical_path']
        assert n['repository']==MANIFEST['repository'] and n['commit']==MANIFEST['commit']
        assert n['status']=='duplicate' and n['blob_sha']==INDEX[p]['blob_sha']
        assert n['canonical_blob_sha']==INDEX[cn]['blob_sha'] and n['bytes']==INDEX[p]['bytes']
        other, base = [passages.checked_text(name) for name in (p,cn)]
        assert passages.selected_digest(other,n['reviewed_nonempty'])==n['selected_sha256']
        assert passages.selected_digest(base,n['canonical_selected'])==n['canonical_selected_sha256']
        f,line=n['canonical_reading'].rsplit('#L',1)
        prior=json.loads((ROOT/f).read_text('utf-8-sig').splitlines()[int(line)-1])
        assert prior['status']=='full_text_read' and prior['path']==cn and prior['commit']==n['commit']
        layouts=[structure(text) for text in (base,other)]
        images=[image_names(text) for text in (base,other)]
        images_equal=images[0]==images[1]
        if 'personal-website-blog' in p:
            assert [level for _,level in layouts[0]['headings']]==[level for _,level in layouts[1]['headings']]
            assert len(layouts[0]['headings'])==36
            assert [[lang or 'text' for _,_,lang in s['fences']] for s in layouts].count(
                [lang or 'text' for _,_,lang in layouts[0]['fences']])==2
            assert len(layouts[0]['fences'])==21
        if n.get('covered_ranges'):
            assert [i for a,b in n['covered_ranges'] for i in range(a,b+1)]==list(range(1,len(other)+1))
        editions.append(dict(path=p,headings=[len(s['headings']) for s in layouts],images=[len(s) for s in images],
                             common_images=sum((Counter(images[0]) & Counter(images[1])).values()),
                             same_image_sequence=images_equal))
    meta=json.loads((ROOT/'research/manifests/academic-page-metadata-20261210.json').read_bytes())
    docs={}
    for r in meta['files']:
        data=(ROOT/r['cache']).read_bytes()
        assert len(data)==r['bytes'] and sha256(data).hexdigest()==r['sha256']
        docs[r['name']]=json.loads(data)
    mars=docs['mars']['message']
    jmir=docs['jmir']['message']
    pm=docs['europepmc']['resultList']['result'][0]
    assert mars['DOI'].lower()=='10.1089/space.2017.29009.emu' and mars['published-print']['date-parts']==[[2017,6]]
    assert pm['doi']==jmir['DOI']=='10.2196/16194'
    assert pm['title'].rstrip('.')==jmir['title'][0] and pm['firstPublicationDate']=='2019-10-31'
    assert jmir['published-online']['date-parts']==[[2019,10,31]]
    return dict(source=MANIFEST['commit'],editions=editions,registered=[
        dict(doi=mars['DOI'],title=mars['title'][0],published=mars['published-print']['date-parts'][0],field='published-print'),
        dict(doi=jmir['DOI'],title=jmir['title'][0],published=jmir['published-online']['date-parts'][0],field='published-online')])


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--write'])
    obj=check()
    out=FILE.with_suffix('.json')
    if sys.argv[1:]:
        out.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert json.loads(out.read_bytes())==obj
    print(len(obj['editions']),obj['registered'])
