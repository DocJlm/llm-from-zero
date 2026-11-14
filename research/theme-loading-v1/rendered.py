"""Record the rendered Chinese content and meaningful element attributes for cross-build comparison."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from lxml import etree, html

dist, out = map(Path,sys.argv[1:3])
records = {}
for f in sorted((dist/'zh-cn').rglob('*.html')):
    doc=html.fromstring(f.read_bytes(),parser=html.HTMLParser(encoding='utf-8',huge_tree=True))
    content=doc.get_element_by_id('VPContent')
    for comment in content.xpath('.//comment()'):
        comment.drop_tree() if hasattr(comment,'drop_tree') else comment.getparent().remove(comment)
    # Keep text, links, controls, computed labels, initial values and mounted component markup.
    # Vue's generated scope selectors can change across equivalent builds.
    for node in content.iter():
        for k in list(node.attrib):
            if k.startswith('data-v-'):
                del node.attrib[k]
    parts = etree.tostring(content,method='html',encoding='utf-8',with_tail=False)
    records[f.relative_to(dist).as_posix()]=sha256(parts).hexdigest()
out.write_bytes((json.dumps(records,indent=2)+'\n').encode())
print(len(records),'Chinese HTML pages')
