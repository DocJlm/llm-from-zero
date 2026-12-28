"""Map review receipts onto the earlier path gaps and check every revised source identity."""
from importlib import import_module
import sys

earlier=import_module('paired-versions-20261228')
index=earlier.previous
END='cdb543c659a3873c0c9b27baf4449cd37a8b656b'
EXTRA=('selection-units-20261228','ticket-replay-20261228','branch-counts-20261228')


def audit():
    seen,rest=earlier.audit()
    old=index.receipt('seven-passages-20261228')
    assert old['source']==earlier.END
    changed=old['files']
    revisions={}
    for path,info in changed.items():
        assert index.page_sha(earlier.END,path)==info['before']
        assert index.page_sha(END,path)==info['source']!=info['before']
        revisions[path]=info['source']
    for key,(review,version) in list(seen.items()):
        path='docs/zh-cn/'+key+'.md'
        if path in changed:
            seen[key]=(review,'seven-passages-20261228')
        else:
            assert index.page_sha(earlier.END,path)==index.page_sha(END,path)
    for stem in EXTRA:
        record=index.receipt(stem)
        for path,original in record['pages'].items():
            key=path.removeprefix('docs/zh-cn/').removesuffix('.md')
            assert key in rest and key not in seen and path not in revisions
            assert index.page_sha(index.BASE,path)==index.page_sha(record['author'],path)==original
            revised=index.page_sha(END,path)
            assert revised!=original
            revisions[path]=revised
            seen[key]=(stem,'selection-site-20261228')
    assert len(revisions)==16
    remaining=sorted(set(rest)-set(seen))
    assert len(remaining)==40 and len(seen)==46
    for kind,hits,left in [('papers/',28,34),('labs/',18,6)]:
        assert sum(k.startswith(kind) for k in seen)==hits
        assert sum(k.startswith(kind) for k in remaining)==left
        print(kind,'reviewed',hits,'trace',left)
    return seen,remaining,revisions


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('expected --remaining or no arguments')
    checks,remaining,_=audit()
    if sys.argv[1:]:
        for name in remaining:print(name)
    else:
        for name,(review,version) in sorted(checks.items()):print(name,review,version)
