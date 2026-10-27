from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
import json

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
S = R/'.references/mistral-intake-v1'

class Visible(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.parts = []
        self.links = []
        self.images = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in {'img','meta','link','input','br','hr','source','wbr','area','base','embed','param','track','col'}:
            self.stack.append(tag)
        if any(t in self.stack for t in ['script','style','noscript']): return
        if tag == 'a' and 'href' in a: self.links.append(a['href'])
        if tag == 'img': self.images.append(a)
    def handle_endtag(self, tag):
        if tag in self.stack:
            self.stack = self.stack[:len(self.stack)-1-self.stack[::-1].index(tag)]
    def handle_data(self, data):
        if any(t in self.stack for t in ['script','style','noscript','nav','header','footer']): return
        s = ' '.join(data.split())
        if s: self.parts.append(s)

rows = [json.loads(s) for s in (D/'acquired.jsonl').read_text('utf8').splitlines()]
for row in rows:
    p = R/row['path']
    if p.suffix != '.html': continue
    parser = Visible()
    parser.feed(p.read_text('utf8'))
    target = S/(p.stem+'-visible.txt')
    with target.open('x', encoding='utf8', newline='\n') as f:
        f.write('\n'.join(parser.parts)+'\n')
    links = {'url': row['url'], 'links': sorted(set(urljoin(row['final_url'], u) for u in parser.links)),
             'images': parser.images, 'text_lines': len(parser.parts), 'read_credit': 0}
    with (S/(p.stem+'-links.json')).open('x', encoding='utf8', newline='\n') as f:
        json.dump(links, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'file': target.name, 'lines': len(parser.parts)}))
