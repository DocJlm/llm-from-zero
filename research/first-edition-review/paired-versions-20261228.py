"""Resolve two more reviews against the immutable index. Page identity alone is not sign-off."""
from importlib import import_module
from pathlib import Path
import sys

previous=import_module('page-notes-followup-20261228')
HERE=Path(__file__).resolve().parent
END='b3be711c3a2be9f7feb7880771914dba13cdc197'
EXTRA=('three-comparisons-20261228','audio-boundaries-20261228','window-evidence-20261228')


def audit():
    seen,rest=previous.audit()
    for stem in EXTRA:
        record=previous.receipt(stem)
        for path,original in record['pages'].items():
            key=path.removeprefix('docs/zh-cn/').removesuffix('.md')
            assert key in rest and key not in seen
            assert previous.page_sha(previous.BASE,path)==original
            assert original==previous.page_sha(record.get('source',record.get('author')),path)
            revised=record.get('revised',record['pages'])[path]
            assert previous.page_sha(END,path)==revised
            seen[key]=(stem,'same' if original==revised else 'revised')
    for key,(review,version) in seen.items():
        if review not in EXTRA:
            path='docs/zh-cn/'+key+'.md'
            assert previous.page_sha(previous.END,path)==previous.page_sha(END,path)
    remaining=sorted(set(rest)-set(seen))
    assert len(remaining)==49 and len(seen)==37
    assert sum(v[1]=='same' for v in seen.values())==22
    for kind,hits,left in [('papers/',21,41),('labs/',16,8)]:
        assert sum(k.startswith(kind) for k in seen)==hits
        assert sum(k.startswith(kind) for k in remaining)==left
        print(kind,'reviewed',hits,'trace',left)
    return seen,remaining


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('expected --remaining or no arguments')
    checks,remaining=audit()
    if sys.argv[1:]:
        for name in remaining:print(name)
    else:
        for name,(review,version) in sorted(checks.items()):print(name,review,version)
