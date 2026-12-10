"""Check the production directory against all source titles and its filtered browser views."""
from html.parser import HTMLParser
from importlib import import_module
from pathlib import Path
from urllib.parse import urlsplit
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

sources = import_module('paper-titles-sources')
anchors = import_module('reading-position-render')
review = anchors.review
exercise = import_module('kimi-sparse').exercise
STEM = 'paper-titles'


class Directory(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.inside = 0
        self.label = None
        self.links = []
        self.chapter = None

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag=='div' and (self.inside or 'content-directory' in attrs.get('class','').split()):
            self.inside += 1
        if not self.inside or tag!='a':
            return
        if 'directory-chapter' in attrs.get('class','').split():
            self.chapter = urlsplit(attrs['href']).path.rsplit('/',1)[1]
        elif self.chapter:
            assert self.label is None and attrs['target']=='_blank' and 'noopener' in attrs['rel'].split()
            self.label = []
            self.links.append([self.chapter,attrs['href']])

    def handle_data(self, data):
        if self.label is not None:
            self.label.append(data)

    def handle_endtag(self, tag):
        if self.inside and tag=='a' and self.label is not None:
            self.links[-1].append(''.join(self.label).strip())
            self.label = None
            self.chapter = None
        if self.inside and tag=='div':
            self.inside -= 1


def check(cli):
    inputs = [HERE/(STEM+s+'.json') for s in ('-build','-test','-index','-sources')]
    build, tests, index, titles = map(read,inputs)
    assert tests['commit']==build['commit'] and tests['exit']==build['exit']==tests['skipped']==tests['fail']==0
    assert tests['pass']==618
    assert sources.check()==titles and titles['paper_pages']==131 and titles['revised']==48
    assert index['checker']==digest(HERE/'split-ties-index.mjs')
    prev=read(HERE/'gemini-four-render.json')
    assert index['priorChecks']+len(index['hits'])==prev['queries']==463
    site = review.verify_site(anchors.dist)
    assert site['checks']['checked']['source_entries']==prev['site']['checks']['checked']['source_entries']
    assert index['asset']==read(review.SEARCH)['asset']
    assert all(index['asset'][k]==v for k,v in site['search'].items())
    math=read(review.MATH)
    assert {k:v for k,v in math.items() if k!='files'}==prev['math']
    targets=anchors.verify_index(index['asset'],math,prev['targets']['documents'])
    assert not targets['multiple'] and not targets['missing']
    assert digest(review.ARCHIVE)==prev['evidence'][review.ARCHIVE.relative_to(ROOT).as_posix()]
    paper_rows=[r for r in read(review.prod.CATALOG) if r['kind']=='paper']
    expected=[[r['slug'].rsplit('/',1)[1],r['originalUrl'],r['originalTitle']] for r in paper_rows]
    parser=Directory()
    parser.feed((anchors.dist/'zh-cn/papers/index.html').read_text('utf8'))
    assert parser.inside==0 and parser.label is None and sorted(parser.links)==sorted(expected)
    ui=exercise(cli,HERE/(STEM+'.js'))
    assert [r['width'] for r in ui['runs']]==[320,390,1280] and not ui['errors']
    actual=[[r['chapter'],r['href'],r['title']] for r in ui['runs'][0]['entries']]
    assert sorted(actual)==sorted(expected)
    ui['runs'][0].pop('entries')
    files=[*inputs,Path(__file__),HERE/(STEM+'.js'),Path(sources.__file__),HERE/'split-ties-index.mjs',
           HERE/'search-status-build.py',HERE/'kimi-sparse.py',review.SEARCH,review.MATH,review.ARCHIVE,review.prod.CATALOG,
           ROOT/'docs/.vitepress/theme/components/ContentDirectory.vue',ROOT/'docs/.vitepress/theme/data/reader-catalog.data.js',
           ROOT/'docs/.vitepress/theme/utils/reader-sources.mjs',ROOT/'scripts/build-catalog.mjs',
           ROOT/'research/manifests/arxiv-paper-card-titles-20261210.json',ROOT/'research/manifests/paper-publisher-titles-20261210.json']
    return dict(commit=build['commit'],baseline=prev['commit'],site=site,tests=tests['pass'],queries=prev['queries'],
                parts=index['parts'],targets=targets,math=prev['math'],downloads=read(review.ARCHIVE)['archives'],
                static_directory_links=len(parser.links),browser_directory_links=len(actual),browser=ui,
                evidence={f.relative_to(ROOT).as_posix():digest(f) for f in files})


if __name__=='__main__':
    assert __debug__
    result=check(sys.argv[1])
    write(HERE/(STEM+'-render.json'),result)
    print(result['static_directory_links'],result['browser_directory_links'],result['tests'],result['queries'])
