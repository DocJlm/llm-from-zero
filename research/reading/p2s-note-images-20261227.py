"""Check the slide/notes alignment and run independent boundary probes. No network or upstream code."""
from hashlib import sha1, sha256
from pathlib import Path
from string import printable, whitespace
import ast
import json
import re
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
MAN=ROOT/'research/manifests'
DIR=ROOT/'.references/datawhalechina/learn-python-the-smart-way-v2'
REV='9c683d7209e03a55fe6fba55a713c4cbfbd855f3'
CELLS={1:[37],3:[93,94,95,96,98,99,100,101],4:[4,22,30],
       5:[17,18,19,20,21,49,50],6:[43,44,45,104]}


def read(p):
    return json.loads(p.read_bytes())


def sha(b):
    return sha256(b).hexdigest()


def identify():
    table=read(MAN/(SELF.stem+'.json'))
    notes=read(ROOT/'.references/p2s-notes-20261227/chapters.json')
    index=read(MAN/'datawhalechina--learn-python-the-smart-way-v2.json')
    assert index['commit']==REV
    assert [row['chapter'] for row in table['chapters']]==list(CELLS)
    ids=set()
    captures=set()
    checked={}
    for row in table['chapters']:
        n=row['chapter']
        page=notes[n-1]
        assert row['asOfText']==page['asOf'] and row['source']==page['url']
        assert row['textSha256']==sha(page['body'].encode())
        lines=page['body'].splitlines()
        marks=[i for i,line in enumerate(lines,1) if '<image' in line or '![](' in line]
        assert [r['line'] for r in row['images']]==marks
        for r in row['images']:
            assert r['block'] not in ids and re.fullmatch(r'[a-f0-9-]{36}',r['block'])
            ids.add(r['block'])
            line=lines[r['line']-1]
            if r['rendered']:
                assert line.strip()=='<image source="" />' and r['source']=='placeholder'
                diff=[y-x for x,y in zip(r['display'],r['captureSize'],strict=True)]
                if n==5 and r['line']==297:
                    assert r['display']==[704,646] and r['captureSize']==[704,648]
                else:
                    assert all(t in (0,1) for t in diff)
                assert min(r['natural'])>1 and re.fullmatch('[0-9a-f]{64}',r['captureSha256'])
                captures.add(r['captureSha256'])
            else:
                assert n==4 and r['line'] in [123,177] and r['source']=='externalLink'
                assert 'nbviewer.org/' in line and 'captureSha256' not in r
        entry,=[r for r in index['files'] if r['path'].startswith('slides/chapter_'+str(n)+'-')]
        raw=(DIR/entry['path']).read_bytes()
        assert len(raw)==entry['bytes']
        assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==entry['blob_sha']
        cells=json.loads(raw)['cells']
        checked[n]={j:cells[j] for j in CELLS[n]}
        assert all(cell['source'] for cell in checked[n].values())
    assert len(ids)==15 and len(captures)==13
    return checked


def output(c):
    return ''.join(c['outputs'][0]['text'])


def check():
    cells=identify()
    assert 'あなた' in output(cells[1][37])
    first,second=cells[3][94]['outputs'][0],cells[3][99]['outputs'][0]
    assert first['output_type']=='stream' and first['text']==['8'+'\n']
    assert second['output_type']=='execute_result' and second['data']['text/plain']==['8']
    assert second['execution_count']==44
    # Script output and interactive expression display are distinct. Run an original one-line probe.
    for mode,result in [('exec',b''),('single',b'8')]:
        run=subprocess.run([sys.executable,'-I','-B','-c',f'exec(compile("2 ** 3","probe","{mode}"))'],
                           capture_output=True,check=True)
        assert not run.stderr and run.stdout.strip()==result
    for line,expected in [(17,'range(m, n + 1)'),(20,'range(n, m - 1, -1)')]:
        tree=ast.parse(''.join(cells[5][line]['source']))
        loop,=[s for s in ast.walk(tree) if isinstance(s,ast.For)]
        assert ast.unparse(loop.iter)==expected
        assert cells[5][line+1]['outputs'][0]['data']['text/plain']==['True']
    assert 'break' in ''.join(cells[5][49]['source'])
    assert output(cells[5][50]).count('你输入了:')==5
    left=list(range(10,0,-1))
    right=list(reversed(range(0,10,1)))
    assert len(left)==len(right)==10 and left[0]==10 and right[0]==9
    assert sum(i for i in left if i%2)==sum(i for i in right if i%2)==25
    assert set(left)^set(right)=={0,10}
    for m in range(-10,11):
        for n in range(-10,11):
            assert list(range(n,m-1,-1))==list(reversed(range(m,n+1)))
    assert len(printable)==100 and '汉' not in printable and '汉'.isprintable()
    assert list(whitespace.encode())==[32,9,10,13,11,12]
    assert output(cells[6][45]).strip()==repr(whitespace)
    ops=(str.isalnum,str.isalpha,str.isdigit,str.islower,str.isspace,str.isupper)
    values=['ABCD','ABcd','abcd','ab12','1234','    ','AB?!']
    observed=['110001','110000','110100','100100','101000','000010','000001']
    rows=output(cells[6][104]).splitlines()[1:]
    for word,visible,row in zip(values,observed,rows,strict=True):
        truth=[op(word) for op in ops]
        assert ''.join(str(int(t)) for t in truth)==visible
        assert row.split()[-6:]==list(map(str,truth))
        assert row.startswith(' '+word+'  ')
    print(sum(map(len,CELLS.values())),'slide positions, 13 recorded images, 441 range pairs, 42 table entries')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    check()
