"""Compare two explicit history formats on the same generated-result fixtures."""
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

FILE = Path(__file__)
FIXTURES = [
    {"dishName":"番茄豆腐","ingredients":["番茄","豆腐"],"steps":["切块","煮汤"]},
    {"dishName":"番茄豆腐","ingredients":["番茄","豆腐"],"steps":["切块","拌匀"]},
]


def check():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'history.db'
        db = sqlite3.connect(path)
        try:
            db.execute('CREATE TABLE records (id INTEGER PRIMARY KEY, title TEXT, payload TEXT)')
            for index, item in enumerate(FIXTURES,1):
                assert set(item)=={'dishName','ingredients','steps'}
                assert isinstance(item['dishName'],str) and item['dishName']
                assert all(isinstance(item[k],list) and item[k] and all(isinstance(v,str) for v in item[k])
                           for k in ('ingredients','steps'))
                db.execute('INSERT INTO records VALUES (?,?,?)',
                           (index,item['dishName'],json.dumps(item,ensure_ascii=False)))
            db.commit()
        finally:
            db.close()
        db = sqlite3.connect(path)
        try:
            records = db.execute('SELECT id,title,payload FROM records ORDER BY id DESC').fetchall()
        finally:
            db.close()
    titles = [title for _,title,_ in records]
    payloads = [json.loads(text) for _,_,text in records]
    assert [i for i,_,_ in records]==[2,1] and payloads==FIXTURES[::-1]
    assert len(set(titles))==1 and payloads[0]['steps']!=payloads[1]['steps']
    return dict(input=FIXTURES, order=[i for i,_,_ in records], titles=titles,
                steps_after_reopen=[obj['steps'] for obj in payloads],
                scope='自编两个 JSON 候选。用 SQLite 关库重开比较标题投影和整个列表，未运行 SwiftUI、Core Data 或模型。')


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--write'])
    result=check()
    out=FILE.with_name(FILE.stem+'-history.json')
    if sys.argv[1:]:
        out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert result==json.loads(out.read_bytes())
    print(result['order'],result['steps_after_reopen'])
