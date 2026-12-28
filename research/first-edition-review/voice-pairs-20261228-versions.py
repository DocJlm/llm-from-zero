"""Add the Lab143 check without changing the frozen site baseline."""
from importlib import import_module
import sys

from part17_reader_zip import HERE,read,digest

site=import_module('selection-versions-20261228')
name='voice-pairs-20261228'


def audit():
    seen,remaining,revisions=site.audit()
    page='docs/zh-cn/labs/reference-voice.md'
    slug='labs/reference-voice'
    data=read(HERE/(name+'.json'))
    rendered=read(HERE/(name+'-render.json'))
    assert slug in remaining and slug not in seen and page not in revisions
    assert site.END==data['author']==rendered['author']
    assert digest(HERE/(name+'.py'))==data['program']
    assert digest(HERE/(name+'-render.mjs'))==rendered['program']
    entry=rendered['pages'][page]
    assert site.index.page_sha(site.index.BASE,page)==site.index.page_sha(site.END,page)==data['pages'][page]==entry['before']
    assert entry['after']!=entry['before']
    remaining.remove(slug)
    seen[slug]=(name,'voice-pairs-20261228-render')
    revisions[page]=entry['after']
    assert sum(k.startswith('labs/') for k in seen)==19 and len(seen)==47
    assert sum(k.startswith('labs/') for k in remaining)==5 and len(remaining)==39
    print('including Lab143: 34 papers and 5 labs to trace')
    return seen,remaining,revisions


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('unexpected argument')
    seen,remaining,_=audit()
    if sys.argv[1:]:
        for key in remaining:print(key)
    else:
        for key,(review,version) in sorted(seen.items()):print(key,review,version)
