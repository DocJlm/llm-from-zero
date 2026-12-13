"""Recompute evidence without calling a provider or running upstream notebook code."""
import ast
from fractions import Fraction
import json
import re
from cookbook_media import CACHE, D, ROOT, blob, match, progress, read, sha, source

NAME='cookbook-semantic-20261213'
FOLDER='content/选修-Large Language Models with Semantic Search'
NOTES=NAME+'.jsonl'
TREC='ba38899cbd4de0fb699b47f39b64ef1c107e4a5c'


def extracted(cells,j):
    (out,)=cells[j]['outputs']
    assert out['output_type']=='stream'
    return ''.join(out['text'])


def check_ranks(cells):
    results={}
    for j,limit in ((41,500),(43,500),(57,5),(60,5)):
        blocks=extracted(cells,j).strip().split('\n\ni:')
        ordered=[]
        scores=[]
        for expected, block in enumerate(blocks):
            if expected==0:
                block=block.removeprefix('i:')
            rank,rest=block.split('\n',1)
            text,index,score=re.fullmatch(
                r"RerankResult<document\['text'\]: (.*), index: (\d+), relevance_score: ([\d.]+)>",
                rest, re.S).groups()
            assert int(rank)==expected and 0<=int(index)<limit
            ordered.append(int(index))
            scores.append(float(score))
            if limit==5:
                before=extracted(cells,52 if j==57 else 54)
                pieces=re.split(r'(?m)^i:\d+\n',before)[1:]
                assert len(pieces)==5 and text==pieces[int(index)].split('\n',1)[1].strip()
        assert len(set(ordered))==len(blocks)==min(10,limit) and scores==sorted(scores,reverse=True)
        results[j]=dict(requested=limit,indices=ordered,scores=scores,compared_bodies=5 if limit==5 else 0)
    assert results[57]['indices']==[0,2,4,3,1] and results[60]['indices']==[1,0,2,4,3]
    # Manual labels from the saved five English excerpts, local to that pool.
    docs=re.split(r'(?m)^i:\d+\n',extracted(cells,52))[1:]
    assert 'tallest person in recorded history' in docs[0] and 'tallest man ever' in docs[3]
    assert docs[2].splitlines()[0]==docs[3].splitlines()[0]
    results['manual_english']={'relevant_indices':[0,3],'pool_size':5}
    for kind,ranking in [('input',list(range(5))),('reranked',results[57]['indices'])]:
        relevant=[ranking.index(x)+1 for x in (0,3)]
        assert relevant==[1,4]
        ap=[str(sum((Fraction(j,r) for j,r in enumerate(relevant,1) if r<=k),Fraction())/2)
            for k in range(1,6)]
        assert ap==['1/2','1/2','1/2','3/4','3/4']
        results['manual_english'][kind]=dict(positions=relevant,ap=ap)
    return results


def main():
    report=match(D/NOTES,[FOLDER])
    assert len(report['images'])==20 and sum(len(x['refs']) for x in report['images'])==19
    books={int(p.name[0]):read(p)['cells'] for p in (CACHE/FOLDER).glob('*.ipynb')}
    assert list(map(lambda k:len(books[k]),range(2,7)))==[34,38,62,65,61]
    assert all('6-5.png' not in (CACHE/item['path']).read_text('utf8') for item in report['previous'])
    helper=ast.parse((CACHE/FOLDER/'utils.py').read_text('utf8'))
    exports=[n.name for n in helper.body if isinstance(n,ast.FunctionDef)]
    assert set(exports)=={'dense_retrieval','keyword_search','print_result'}
    assert 'import umap_plot' in source(books[3][31]) and 'import umap_plot_big' in source(books[3][36])
    c=books[5]
    assert [j for j,cell in enumerate(c) if 'rerank_responses_zh' in source(cell)]==[42,59]
    assert 'results_zh = keyword_search' in source(c[36])
    assert 'enumerate(results_zh)' in source(c[54]) and 'results_zh = dense_retrieval' in source(c[58])
    assert [c[j]['execution_count'] for j in [54,58]]==[122,121]
    assert all('search_andrews_article_zh(question)' in source(books[6][j]) for j in (50,51))
    assert all('results[0]' in source(books[6][j]) for j in (50,51))
    report.update(script=sha(D/(NAME+'.py')),ledger_progress=progress([NOTES]),
                  notebook_execution=False,external_inference=False,helper_exports=exports,
                  execution={j:c[j]['execution_count'] for j in [36,42,43,52,54,57,58,59,60]},
                  reranking=check_ranks(c),source_checks=[])
    for file,oid in [('m_map.c','b3725f4d6cd7d4d7e2e78c033a9702b223ad1c07'),
                     ('m_map_cut.c','a247239a78ea513b9cc4e8091c441c9060005e87')]:
        p=ROOT/'.references/application-rag-eval-sources/trec_eval'/file
        assert blob(p)==oid
        report['source_checks'].append(dict(path=p.relative_to(ROOT).as_posix(),lines=len(p.read_bytes().splitlines()),
            url='https://github.com/usnistgov/trec_eval/blob/'+TREC+'/'+file,sha256=sha(p),
            blob=oid,scope='read full file; did not compile or run',
            license_notice='Chris Buckley 2008; research, non-commercial purposes'))
    print(report['execution'],report['ledger_progress'],report['reranking']['manual_english'])
    (D.parent/'manifests'/(NAME+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',
                                                        encoding='utf8',newline='\n')


if __name__=='__main__':
    main()
