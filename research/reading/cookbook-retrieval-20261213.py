"""Check supplied illustrations, question sets and saved results. No model inference."""
import base64
from decimal import Decimal
from fractions import Fraction
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import re
from bs4 import BeautifulSoup
from PIL import Image
from cookbook_media import CACHE, D, MAP, TABLE, REPO, COMMIT, blob, locate, progress, read, rows, sha, source

NAME='cookbook-retrieval-20261213'
FOLDERS=['content/选修-Advanced Retrieval for AI with Chroma',
         'content/选修-Building and Evaluating Advanced RAG Applications']
PLOTS={
    (3,12):'蓝色点云展示语料，图上没有原始距离和刻度。',
    (3,17):'生产总值题的红叉在下部，部分绿圈离开了这簇，另有一处接近左侧。',
    (3,21):'一般公共预算题的五个近邻集中在图的下部，数个标记重叠，不能据此判定每段都回答了问题。',
    (3,25):'城镇就业题的红叉在最下端，绿圈挤在一起，图中没有分数和原文。',
    (3,29):'篮球人物近况题的叉在左上，绿圈还出现在中部和下方。库里没有合适答案也可能返回近邻。',
    (4,22):'财政收入题的原问红叉在左下，联合提问的橙叉向上移动，左上附近有多处绿圈。',
    (4,39):'同题扩成多问，左侧上下两簇都有绿圈和查询标记。投影中无法区分多次命中的同一篇。',
    (6,53):'柱子以零为界向两边分布，约在横坐标 140 左右有超过 50 的正值。图显示全一输入的响应。',
    (6,58):'红叉分散在左侧，绿叉多在左下，还有明显一处在右上。图中没有给出检索命中率。'
}


def digest(b):
    return sha256(b).hexdigest()


def capture():
    audit=read(MAP)
    assert sha(TABLE)==audit['input_sha256']
    media=rows(TABLE)
    frozen=read(D.parent/'manifests/datawhalechina--llm-cookbook.json')
    assert frozen['repository']==REPO and frozen['commit']==COMMIT and frozen['tree_complete']
    records=[r for r in rows(D/'systems-corpus-coverage-audit.jsonl') if r['repository']==REPO and
             any(r['path'].startswith(prefix+'/') for prefix in FOLDERS)]
    tree={r['path']:r for r in frozen['files'] if any(r['path'].startswith(f+'/') for f in FOLDERS)}
    assert set(tree)=={r['path'] for r in records} and len(records)==len(tree)==50
    notes=rows(D/(NAME+'.jsonl'))
    assert len(notes)==len(set(n['path'] for n in notes))==21
    out=[]
    docs=[]
    books={}
    files={}
    for r in records:
        path=r['path']
        p=CACHE/path
        assert r['commit']==COMMIT and r['bytes']==tree[path]['bytes']
        if path.endswith('/.gitkeep'):
            assert r['bytes']==0 and r['blob_sha']==sha1(b'blob 0\x00').hexdigest()
            files[path]={'role':'empty','blob':r['blob_sha']}
            continue
        assert p.stat().st_size==r['bytes'] and blob(p)==r['blob_sha']
        if path.endswith(('.png','.jpg')):
            continue
        record=rows(D/r['ledger'])[r['ledger_line']-1]
        assert sha(p)==r['sha256'] and path==record['path'] and record['commit']==COMMIT
        files[path]=dict(role=r['record_kind'],ledger=r['ledger'],line=r['ledger_line'],
                         sha256=r['sha256'],status=r['reading_status'])
        if path.endswith(('.ipynb','.md','.py')):
            docs.append(r)
        if path.endswith('.ipynb'):
            cells=read(p)['cells']
            books[(int(path.startswith(FOLDERS[1])),int(p.name[0]))]=cells
            files[path]['cells']=len(cells)
    for n in notes:
        i=n['row']
        r=media[i-1]
        name=r['path']
        assert r['repository']==REPO and r['commit']==COMMIT and n['path']==name and n['note']
        assert name in tree and name not in files and r['reading_status']=='unrecorded'
        p=CACHE/name
        assert r['blob_sha']==blob(p)
        refs=locate(docs,name)
        for key,cells in books.items():
            for j,c in enumerate(cells):
                for k,line in enumerate(source(c).splitlines(),1):
                    if p.name in line and '<img ' in line:
                        assert f'src="./images/{p.name}"' in line
                        origin=next(s for s in files if s.startswith(FOLDERS[key[0]]+'/'+str(key[1])+'.'))
                        assert p.parent==(CACHE/origin).parent/'images'
                        refs.append(dict(path=origin,cell=j,line=k))
        assert {s['path'] for s in refs}=={s['path'] for s in r.get('source_references',[])},i
        with Image.open(p) as image:
            image.load()
            assert getattr(image,'n_frames',1)==1
            files[name]=dict(row=i,sha256=sha(p),blob=blob(p),refs=refs,
                             encoding=image.format,size=image.size,role=n['role'])
    assert len(files)==50 and sum(len(f.get('refs',[])) for f in files.values())==11
    attached=[]
    plots=[]
    for (folder,chapter),cells in books.items():
        for j,c in enumerate(cells):
            for filename,att in c.get('attachments',{}).items():
                assert not folder and list(att)==['image/png'] and 'attachment:'+filename in source(c)
                data=base64.b64decode(''.join(att['image/png']))
                matches=[v['row'] for path,v in files.items() if 'row' in v and data==(CACHE/path).read_bytes()]
                assert len(matches)==1
                attached.append(dict(chapter=chapter,cell=j,filename=filename,match=matches[0]))
            for k,o in enumerate(c.get('outputs',[])):
                for mime,data in o.get('data',{}).items():
                    if not mime.startswith('image/'):
                        continue
                    assert not folder and mime=='image/png'
                    b=base64.b64decode(''.join(data))
                    with Image.open(BytesIO(b)) as im:
                        im.load()
                        plots.append(dict(chapter=chapter,cell=j,output=k,size=im.size,sha256=digest(b),
                                          note=PLOTS[chapter,j]))
    assert sorted((a['chapter'],a['cell'],a['match']) for a in attached)==[(2,4,1574),(5,5,1577),(5,7,1575)]
    old=read(D/'systems-cookbook-chroma-evidence.json')
    assert sorted((int(Path(b['path']).name[0]),a['cell']) for b in old for a in b['unreviewed_images'])==sorted(
        (a['chapter'],a['cell']) for a in attached+plots)
    assert len(plots)==len(PLOTS)==len({t['sha256'] for t in plots})==9
    return books,dict(files=files,attachments=attached,outputs=plots,license_reported=frozen['license_reported'])


def ranks(cells):
    def printed(j):
        (out,)=cells[j]['outputs']
        return ''.join(out['text'])
    def pairs(text):
        return [(Decimal(score),digest(''.join(body.split()).encode()))
                for score,body in re.findall(r'分数: ([\d.eE+-]+)\n文本:\n(.*?)\n\n',text,re.S)]
    result=[]
    for j,size in [(17,10),(25,17)]:
        original=pairs(printed(j))
        moved=pairs(printed(j+1))
        positions=[int(x) for x in re.findall(r'(?m)^(\d+)$',printed(j+1))]
        assert sorted(positions)==list(range(1,size+1)) and len(moved)==len(original)==size
        assert [original[i-1] for i in positions]==moved
        assert sorted(t for t,b in original)==[t for t,b in moved][::-1]
        assert len(set(original))==size-int(j==17)
        result.append(dict(source=j,ordered=j+1,permutation=positions,unique_pairs=len(set(original)),
                           scores=[str(t) for t,b in original],texts=[b for t,b in original]))
    assert result[0]['permutation'][:3]==[3,4,1]
    assert result[0]['texts'][4]==result[0]['texts'][5]
    return result


def table(cells,j):
    (output,)=cells[j]['outputs']
    soup=BeautifulSoup(''.join(output['data']['text/html']),'html.parser')
    (html,)=soup.select('table')
    return [[c.get_text(' ',strip=True) for c in row.select('th,td')] for row in html.select('tr')]


def means(values):
    present=[Fraction(v) for v in values if v!='NaN']
    total=sum(present,Fraction())
    return dict(n=len(present),missing=len(values)-len(present),sum=str(total),
                displayed=f'{float(total/len(present)):.6f}' if present else 'NaN')


def questions(cells):
    folder=CACHE/FOLDERS[1]/'data'
    def items(f):
        return [v.strip() for v in (folder/(f+'.txt')).read_text('utf-8-sig').splitlines()]
    zh,en,gzh,gen=[items(k) for k in ('eval_questions','eval_questions_en','generated_questions','generated_questions_en')]
    assert list(map(len,[zh,en,gzh,gen]))==[5,10,15,24]
    assert gzh[:5]==zh and not set(gen).intersection(en)
    quotes=[i for i,s in enumerate(en,1) if s.endswith("'")]
    assert quotes==list(range(2,10))
    (extra,)=re.findall(r'eval_questions.append\("(.+)"\)',source(cells[47]))
    answer=table(cells,54)
    board=table(cells,55)
    columns=answer[0][-3:]
    assert columns==board[0][1:4]==['Groundedness','Answer Relevance','Context Relevance']
    assert len(answer)==17 and [int(row[0]) for row in answer[1:]]==list(range(16))
    assert [json.loads(row[1]) for row in answer[1:]]==zh+[extra]+en
    report={}
    for i,part in enumerate([answer[1:7],answer[7:]],1):
        stats={name:means([row[j+3] for row in part]) for j,name in enumerate(columns)}
        assert board[i+1][0]=='App_'+str(i)
        assert [s['displayed'] for s in stats.values()]==board[i+1][1:4]
        report[board[i+1][0]]=dict(n=len(part),details=stats,
              complete_rows=sum('NaN' not in r[-3:] for r in part))
    valid=sum(s['n'] for a in report.values() for s in a['details'].values())
    assert valid==15
    # Manual transcription of the six lines of media 1595; its column order differs.
    values=['.8 .5 .925','.8 .75 .75','.9 .75 .5','.9 .55 1','1 .5 1','.7 .85 1']
    columns2=[columns[1],columns[2],columns[0]]
    screenshot={name:means(col) for name,col in zip(columns2,zip(*(s.split() for s in values)))}
    assert [format(float(screenshot[name]['displayed']),'.2f') for name in columns]==['0.86','0.85','0.65']
    assert all(report['App_1']['details'][name]['displayed']!=screenshot[name]['displayed'] for name in columns)
    assert answer[11][3:]==['NaN']*3
    return dict(question_counts=[len(zh),len(en),len(gzh),len(gen)],zh_overlap=5,en_exact_overlap=0,
                trailing_apostrophe=quotes,table=report,valid=valid,missing=48-valid,
                saved_rows=[r[-3:] for r in answer[1:]],columns=columns,figure_columns=columns2,
                figure_transcription=values,figure_means=screenshot)


def probe():
    # Matrix-vector multiplication, using the same orientation as chapter 6, cells 39, 51 and 56.
    def project(matrix,q):
        return [sum(a*b for a,b in zip(row,q,strict=True)) for row in matrix]
    matrices=[[[1,0],[0,1]],[[0,1],[1,0]]]
    ones=[project(m,[1,1]) for m in matrices]
    query=[project(m,[1,0]) for m in matrices]
    assert ones==[[1,1],[1,1]] and query==[[1,0],[0,1]]
    return dict(matrices=matrices,ones=ones,first_axis=query)


def followup(books):
    windows=books[1,4]
    merge=books[1,5]
    assert 'tru_recorder_1 =' in source(windows[81]) and 'tru_recorder_1_en =' in source(windows[82])
    assert 'eval_questions_en, tru_recorder_1, sentence_window_engine_1_en' in source(windows[84])
    assert 'eval_questions_en, tru_recorder_3_en, sentence_window_engine_3_en' in source(windows[94])
    assert 'eval_questions_en, tru_recorder_en, auto_merging_engine_1_en' in source(merge[93])
    assert merge[93]['execution_count'] is None and not merge[93]['outputs']
    labels=[[row[0] for row in table(merge,j)[2:]] for j in (80,95)]
    assert labels==[['app_0_en'],['app_0','app_1']]
    return dict(window_counts={j:windows[j]['execution_count'] for j in (81,82,84,94)},
                merge_counts={j:merge[j]['execution_count'] for j in (77,78,80,90,92,93,95)},
                merge_labels=labels)


if __name__=='__main__':
    books,data=capture()
    data.update(script=sha(Path(__file__)),helper=sha(D/'cookbook_media.py'),notes=sha(D/(NAME+'.jsonl')),
                ledger=sha(TABLE),repository=REPO,commit=COMMIT,
                progress=progress(['cookbook-semantic-20261213.jsonl',NAME+'.jsonl']),
                reranking=ranks(books[0,5]),evaluation=questions(books[1,3]),
                matrices=probe(),followup=followup(books),ran_notebooks=False,ran_models=False)
    print(data['progress'],data['evaluation']['table'])
    (D.parent/'manifests'/(NAME+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',
                                                      encoding='utf8',newline='\n')
