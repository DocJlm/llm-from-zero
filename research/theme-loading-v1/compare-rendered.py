"""Compare VPContent bytes after accounting for Vue ID boundaries introduced by async components."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from lxml import etree, html

here=Path(__file__).resolve().parent
dist=Path(sys.argv[1])
before=json.loads((here/'rendered-before.json').read_bytes())
after=json.loads((here/'rendered-after.json').read_bytes())
assert set(before)==set(after)
different=[f for f in before if before[f]!=after[f]]
matched=[]
other=[]
for f in different:
    doc=html.fromstring((dist/f).read_bytes(),parser=html.HTMLParser(encoding='utf-8',huge_tree=True))
    content=doc.get_element_by_id('VPContent')
    ids=Counter(content.xpath('.//*[@id]/@id'))
    for node in content.xpath('.//*[@for or @aria-labelledby or @aria-describedby or @aria-controls]'):
        for key in ('for','aria-labelledby','aria-describedby','aria-controls'):
            for ident in node.get(key,'').split():
                if re.search(r'(?:^|-)v-\d',ident):
                    assert ids[ident]==1,(f,key,ident)
    for comment in content.xpath('.//comment()'):
        comment.drop_tree() if hasattr(comment,'drop_tree') else comment.getparent().remove(comment)
    for node in content.iter():
        for k in list(node.attrib):
            if k.startswith('data-v-'):
                del node.attrib[k]
    raw=etree.tostring(content,method='html',encoding='utf-8',with_tail=False)
    # useId starts each async boundary at zero; siblings formerly shared the outer counter.
    restored=re.sub(rb'(?<!\w)v-(\d+)-0(?=[\s\-"\)])',rb'v-\1',raw)
    (matched if sha256(restored).hexdigest()==before[f] else other).append(f)
result=dict(pages=len(before),equal=len(before)-len(different),id_changes=matched,unexplained=other)
(here/'rendered-comparison.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print('equal',result['equal'],'ID-only',len(matched),'other',len(other),other[:10])
raise SystemExit(bool(other))
