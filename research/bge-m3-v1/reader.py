"""Build the interactive score breakdown and verify the self-contained Lab185 reader ZIP."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='reading-room-retrieval'
LAB=ROOT/'labs/185-reading-room-retrieval'
PUBLIC=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
CARD_DATA=ROOT/'docs/.vitepress/theme/data/bge-reading-room.json'
files={n:LAB/n for n in ('README.md','run.py','check.py','cards.json','representations.json')}
files.update({n:ROOT/n for n in ('LICENSE.md','THIRD_PARTY_NOTICES.md')})


def breakdown():
    data=json.loads((LAB/'representations.json').read_bytes())
    output=[]
    for pair in data['pairs']:
        q,d=pair['query'],pair['document']
        a,b=data['texts'][q],data['texts'][d]
        common=[]
        for key,value in a['lexical'].items():
            if key in b['lexical']:
                token=a['tokens'][a['ids'].index(int(key))]
                common.append([token,value,b['lexical'][key]])
        winners=[]
        for i,row in enumerate(pair['interactions']):
            j=max(range(len(row)),key=row.__getitem__)
            winners.append([a['tokens'][i+1],b['tokens'][j+1],j+1,row[j]])
        output.append(dict(q=q,d=d,dense=sum(x*y for x,y in zip(a['dense'],b['dense'],strict=True)),
                           common=common,winners=winners))
    CARD_DATA.write_bytes((json.dumps(output,separators=(',',':'),ensure_ascii=False)+'\n').encode())


def verify(path):
    with TemporaryDirectory() as tmp, ZipFile(path) as z:
        assert sorted(z.namelist())==sorted(NAME+'/'+n for n in files) and z.testzip() is None
        z.extractall(tmp)
        folder=Path(tmp)/NAME
        for name,src in files.items(): assert (folder/name).read_bytes()==src.read_bytes()
        args=[sys.executable,'-B','-X','utf8']
        actual=json.loads(subprocess.check_output(args+['check.py'],cwd=folder))
        assert len(actual)==84 and actual==json.loads((HERE/'rankings.json').read_bytes())
        for pool in ('all','sparse-1','sparse-2'):
            out=json.loads(subprocess.check_output(args+['run.py','--query','Q3','--pool',pool],cwd=folder))
            assert out['ranking'][0]['document']==('D4' if pool=='sparse-1' else 'D5')
    return dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest(),members=len(files),states=len(actual))


if __name__=='__main__':
    breakdown()
    PUBLIC.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(PUBLIC,'w') as z:
        for name,path in sorted(files.items()):
            entry=ZipInfo(NAME+'/'+name,(2026,11,14,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            z.writestr(entry,path.read_bytes(),compress_type=ZIP_DEFLATED)
    result=verify(PUBLIC)
    (HERE/'reader.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(result)
