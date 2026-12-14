"""Compare stored notebook outputs, exact archived strings and rendered source pages, offline."""
import ast
from collections import Counter
import csv
from fractions import Fraction
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import unicodedata

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import pyarrow
import pyarrow.parquet as pq
import pypdf
import systems_detached_media as cache
import systems_media_evidence as media

COOK = 'datawhalechina/llm-cookbook'
REV = '92440ede735a6c450228cb924a5ee488a6ae6415'
MPL = 'e77c393d4ba48db26f681f69cae3b1eb8d1aac9d'
FOLDER = 'content/必修四-LangChain Chat with Your Data/'
RECORDS = {}


def sha(data):
    return sha256(data).hexdigest()


def track(path, blob, data):
    assert media.blob(data) == blob
    RECORDS[path] = dict(blob=blob, bytes=len(data), sha256=sha(data))
    return data


def book(path):
    version, files = media.tree(COOK)
    assert version['commit'] == REV
    r = dict(repository=COOK, commit=REV, **files[FOLDER+path])
    if not media.local(r).is_file():
        with cache.detached():
            data = media.verified(r)
    else:
        data = media.verified(r)
    return track(FOLDER+path, r['blob_sha'], data)


def txt(cell):
    out, = cell['outputs']
    if out['output_type'] == 'execute_result':
        return ''.join(out['data']['text/plain'])
    assert out['output_type'] == 'stream' and out['name'] == 'stdout'
    return ''.join(out['text'])


def src(cell):
    return ''.join(cell['source'])


def results():
    names = ['4.向量数据库与词向量 Vectorstores and Embeddings.ipynb', '5.检索 retrieval.ipynb']
    four, five = [json.loads(book(name))['cells'] for name in names]
    assert [RECORDS[FOLDER+n]['blob'] for n in names] == [
        '50957a828383af939c9ab3271d8be91fda41865d', '5aec2981b976a3d86654c9c46c73398deb028fcd']
    assert '中文版的长度也是30' in src(four[47])
    tables = {}
    report = {}
    for db, size, start, previews, before, after in (
            ('cs229_lectures', 209, 69, (33,34,42,45), 76, 55),
            ('matplotlib', 27, 71, (36,37,43,46), 80, 56)):
        zh = db == 'matplotlib'
        counts = [int(txt(c)) for c in (four[17 if zh else 15], four[46 if zh else 42], five[12 if zh else 10])]
        assert counts == [size]*3 and 'docs/chroma/'+db+'/' in src(five[6])
        path = 'docs/chroma/'+db+'/chroma-embeddings.parquet'
        data = book(path)
        frozen = media.read(media.MAN/'llm-cookbook-cs229-20261214.json')
        original, = [x for x in frozen['index_files'] if x['path'] == FOLDER+path]
        assert sha(data) == original['sha256']
        t = pq.read_table(BytesIO(data), columns=['metadata','document','id'], use_threads=False).to_pydict()
        metadata = list(map(json.loads,t['metadata']))
        docs = t['document']
        assert len(set(t['id'])) == len(docs) == len(metadata) == size
        tables[db] = list(zip(metadata, docs))
        # The upstream representation is a call. Parse only its two literal fields.
        assert txt(four[start]) == txt(four[start+1])
        call = ast.parse(txt(four[start]),mode='eval').body
        assert isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id == 'Document'
        assert not call.args and [k.arg for k in call.keywords] == ['page_content','metadata']
        text, meta = [ast.literal_eval(k.value) for k in call.keywords]
        full = [i for i,v in enumerate(tables[db]) if v == (meta,text)]
        assert full == ([0,3] if zh else [21,78])
        prefixes = {}
        for cell in previews:
            assert 'page_content[:100]' in src(five[cell])
            fragment = ast.literal_eval(txt(five[cell]))
            assert isinstance(fragment,str) and len(fragment) == 100
            prefixes[cell] = [i for i,body in enumerate(docs) if body.startswith(fragment)]
        assert list(prefixes.values()) == [full,full,full,([25] if zh else [37,94])]
        # Compare the actual question, sources and k, without running a search.
        def question(cell):
            return ast.literal_eval(ast.parse(src(cell)).body[0].value)
        assert question(four[before-2]) == question(five[50 if zh else 49])
        assert question(four[start-5]) == question(five[35 if zh else 32])
        assert 'k=5' in src(four[before-1])
        params = {k.arg:ast.literal_eval(k.value) for k in ast.parse(src(five[after-3])).body[0].value.keywords}
        assert params['k'] == 3
        target = params['filter']['source']
        unfiltered, filtered = [[ast.literal_eval(line) for line in txt(cell).splitlines()]
                                for cell in (four[before],five[after])]
        assert len(unfiltered) == 5 and len(filtered) == 3
        assert all(d['source'] == target for d in filtered)
        assert [d['page'] for d in filtered] == ([9,0,3] if zh else [0,14,6])
        candidates = [[[i for i,value in enumerate(metadata) if d == value] for d in group]
                      for group in (unfiltered, filtered)]
        assert all(ids for group in candidates for ids in group)
        pos = 2 if zh else 4
        assert f'[{pos}].page_content' in src(four[before+1])
        body_match = [i for i in candidates[0][pos] if docs[i]+'\n' == txt(four[before+1])]
        assert body_match == ([0,3] if zh else [168])
        eligible = [d['page'] for d in unfiltered if d['source'] == target]
        assert eligible == ([9,0] if zh else [0,14,6,2])
        report[db] = dict(counts=counts, full_duplicate_matches=full, prefix_matches=prefixes,
                          raw_question_cell=before-2, filtered_question_cell=50 if zh else 49,
                          metadata_candidates=candidates, filtered_source=target,
                          visible_text_candidates=body_match, filter_old_five=eligible,
                          filtered_three=[d['page'] for d in filtered])
    return tables['matplotlib'], report


def pages(rows, tmp):
    def norm(text):
        return re.sub(r'\s+','',unicodedata.normalize('NFKC',text))
    pages = []
    for j, name in enumerate(dict.fromkeys(r['source'] for r,_ in rows),1):
        data = book(name)
        doc = pypdf.PdfReader(BytesIO(data))
        result = subprocess.run(['pdftoppm','-scale-to','1380','-png','-',str(tmp/str(j))],
                                input=data,capture_output=True,check=True)
        images = sorted(tmp.glob(f'{j}-*.png'))
        assert len(doc.pages) == len(images) and not result.stderr
        for i, (page, image) in enumerate(zip(doc.pages,images)):
            indices = [k for k,(m,s) in enumerate(rows) if m == {'page':i,'source':name}]
            blocks = list(dict.fromkeys(norm(rows[k][1]) for k in indices))
            assert 1 <= len(blocks) <= 2
            s = norm(page.extract_text())
            assert s.startswith(blocks[0]) and s.endswith(blocks[-1])
            overlap = sum(map(len,blocks))-len(s)
            if len(blocks) == 2:
                assert overlap >= 0 and blocks[0]+blocks[1][overlap:] == s
            else:
                assert overlap == 0 and blocks[0] == s
            pages.append(dict(source=name, page0=i, rows0=indices, normalized_overlap=overlap,
                              rendered=sha(image.read_bytes())))
    assert len(pages) == 21 and sorted(k for p in pages for k in p['rows0']) == list(range(27))
    assert sorted(p['normalized_overlap'] for p in pages if p['normalized_overlap']) == [90,93,124]
    assert 'Figure.delaxes' in rows[16][1]
    assert not any('Figure.delaxes' in rows[k][1] for k in [6,9])
    assert 'yerr' in rows[9][1]
    assert '150' in rows[25][1] and 'Copyright' in rows[26][1] and len(rows[26][1]) == 52
    return pages



def exercises():
    store = cache.cache_root()/'.references'/'mpl-1510-20261215'
    assert media.read(store/'latest.json')['sha'] == MPL
    trees = media.read(store/'root.json')
    assert not trees['truncated']
    assert media.read(store/'latest.json')['commit']['tree']['sha'] == trees['sha']
    files = {r['path']:r for r in trees['tree'] if r['type']=='blob'}
    def get(name):
        h = files[name]['sha']
        return track(name, h, (store/h).read_bytes()).decode('utf-8-sig')
    assert 'NonCommercial-ShareAlike 4.0' in get('LICENSE.txt')
    sources = [get(next(n for n in files if n.startswith('source/第'+k+'回') and n.endswith('/index.md')))
               for k in '一二三']
    assert [len(re.findall(r'^- ',s.split('思考题')[-1],re.M)) for s in sources] == [2,3,2]
    links = re.findall(r'https://img-blog\.csdnimg\.cn/[0-9]+\.(?:jpeg|png)',sources[1])
    diagrams = []
    for url in links:
        f = store/url.split('/')[-1]
        with Image.open(f) as im:
            im.load()
            diagrams.append(dict(url=url,sha256=sha(f.read_bytes()),size=list(im.size)))
    assert [d['size'] for d in diagrams] == [[670,636],[599,581],[378,252],[378,252]]
    # Compare two ways of addressing a line, and check what a one-coordinate error changes.
    first, axis = plt.subplots()
    axis.plot([1,2,3],[1,4,9],label='square')
    other = plt.figure()
    plt.plot([1,2,3],[1,4,9],label='square')
    assert np.array_equal(first.axes[0].lines[0].get_xydata(),other.axes[0].lines[0].get_xydata())
    assert len(axis.lines)==1
    axis.plot([2,5,7,8,10])
    assert list(axis.lines[-1].get_xdata()) == list(range(5))
    dy = axis.errorbar([3],[5],yerr=2,fmt='none')
    segment, = dy.lines[2][0].get_segments()
    assert segment.tolist() == [[3,3],[3,7]]
    assert type(axis.scatter([0],[0])).__name__ == 'PathCollection'
    inset = first.add_axes([.1,.15,.1,.2])
    assert first.axes == [axis,inset]
    first.delaxes(inset)
    assert first.axes == [axis]
    state_rows = list(csv.DictReader(StringIO(get('data/Drugs.csv'))))
    sums = Counter()
    for row in state_rows:
        sums[row['State'],int(row['YYYY'])] += int(row['DrugReports'])
    assert len(state_rows) == 24062 and len(sums) == 40
    years = list(range(2010,2018))
    states = sorted({key[0] for key in sums})
    assert len(states) == 5
    fig, ax = plt.subplots()
    for state in states:
        assert all((state,y) in sums for y in years)
        selected = state == 'PA'
        ax.plot(years,[sums[state,y] for y in years],color='gold' if selected else 'grey',
                linewidth=3 if selected else 1,label=state)
    line, = [v for v in ax.lines if v.get_color() == 'gold']
    totals = [int(y) for y in line.get_ydata()]
    assert line.get_label() == 'PA' and totals[0] == 19814 and totals[-1] == 27894
    def area(x):
        return -x**3/3+5*x**2-6*x
    exact = area(Fraction(9))-area(Fraction(2))
    assert exact == Fraction(308,3)
    width = Fraction(7,70)
    mid = [2+width*(i+Fraction(1,2)) for i in range(70)]
    approx = sum((19-(x-5)**2)*width for x in mid)
    assert approx-exact == Fraction(7,1200)

    months = list(csv.DictReader(StringIO(get('data/layout_ex1.csv'))))
    assert [d['Time'] for d in months] == [f'{y}-{m:02d}' for y in range(1981,1991) for m in range(1,13)]
    temp = np.array([float(d['Temperature']) for d in months])
    fig, axes = plt.subplots(2,5,sharex=True,sharey=True)
    for ax, year in zip(axes.flat,temp.reshape(10,12),strict=True):
        ax.plot(range(1,13),year)
    assert len(fig.axes) == 10 and all(len(ax.lines[0].get_ydata()) == 12 for ax in fig.axes)
    # Two layouts, the same observations and bin boundaries in both.
    x,y = np.random.default_rng(1510).standard_normal((2,150))
    for method in ('grid','position'):
        fig = plt.figure()
        if method == 'grid':
            grid = fig.add_gridspec(2,2,height_ratios=[1,4],width_ratios=[4,1])
            center,top,right = [fig.add_subplot(grid[idx]) for idx in ((1,0),(0,0),(1,1))]
        else:
            center,top,right = [fig.add_axes(rect) for rect in (
                [.1,.1,.65,.65],[.1,.77,.65,.15],[.77,.1,.15,.65])]
        point_count = len(center.scatter(x,y).get_offsets())
        assert point_count == top.hist(x,bins=10)[0].sum() == right.hist(y,bins=10,orientation='horizontal')[0].sum() == 150
    # Equal angles, area proportional to the chosen example values with a nonzero inner radius.
    values = np.array([1,4,9])
    outer = np.sqrt(1+values)
    ax = plt.figure().add_subplot(projection='polar')
    wedges = ax.bar(np.arange(3)*2*np.pi/3,outer-1,width=2*np.pi/3,bottom=1)
    assert np.allclose([(p.get_height()+1)**2-1 for p in wedges], values)
    plt.close('all')
    return dict(external_images=diagrams, state_rows=len(state_rows), groups=len(sums), PA=totals,
                area=str(exact), midpoint_70=str(approx), yerr_segment=segment.tolist(),
                months=len(months), min_month=months[int(temp.argmin())]['Time'],
                max_month=months[int(temp.argmax())]['Time'], layouts=['grid','position'],
                points_per_layout=point_count, polar_values=values.tolist())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    rows, report = results()
    with TemporaryDirectory() as scratch:
        observed = pages(rows,Path(scratch))
    checks = exercises()
    out = dict(repository=COOK,commit=REV,linked_repository='datawhalechina/fantastic-matplotlib',
               linked_commit=MPL,script=sha(Path(__file__).read_bytes()),files=RECORDS,
               observed_outputs=report,rendered_pages=observed,checks=checks,executed_upstream_cells=0,
               versions=dict(pypdf=pypdf.__version__,pyarrow=pyarrow.__version__,numpy=np.__version__,
                             matplotlib=matplotlib.__version__,poppler=subprocess.run(
                             ['pdftoppm','-v'],capture_output=True,check=True).stderr.decode().splitlines()[0]))
    (media.MAN/(Path(__file__).stem+'.json')).write_text(
        json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
    print(len(RECORDS),len(observed),out['versions'],checks['midpoint_70'])
