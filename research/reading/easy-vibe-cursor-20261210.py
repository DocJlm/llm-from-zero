"""Small in-memory checks on invented retrieval events, with no upstream SQL or data."""
from contextlib import closing
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import sqlite3

# Time is a non-null integer second. More than one event can share that second.
ROWS = [(12,4,'索引'),(27,3,'重建索引'),(31,3,'索引就绪'),(49,1,'回答')]
ORDER = ' ORDER BY second DESC, seq DESC'


def scan(db, size, both):
    pages, last = [], None
    while True:
        params, condition = [], ''
        if last is not None:
            if both:
                condition = ' WHERE (second, seq) < (?,?)'
                params.extend(last)
            else:
                condition = ' WHERE second < ?'
                params.append(last[0])
        rows = db.execute('SELECT second,seq FROM events'+condition+ORDER+' LIMIT ?',params+[size]).fetchall()
        if not rows:
            break
        assert last is None or rows[0]<last
        pages.append([seq for second,seq in rows])
        last = rows[-1]
    return pages


def ids(db,query,values=()):
    return [r[0] for r in db.execute('SELECT seq FROM events '+query,values)]


def check():
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY, second INTEGER NOT NULL, label TEXT NOT NULL)')
        reference=[seq for seq,second,label in sorted(ROWS,key=lambda row:(row[1],row[0]),reverse=True)]
        cases=missing=0
        for order in permutations(ROWS):
            db.execute('DELETE FROM events')
            db.executemany('INSERT INTO events VALUES (?,?,?)',order)
            assert ids(db,ORDER)==reference
            for size in range(1,len(ROWS)+1):
                cases+=1
                full=[n for page in scan(db,size,True) for n in page]
                partial=[n for page in scan(db,size,False) for n in page]
                assert full==reference
                if partial!=full:
                    missing+=1
                    assert size in (1,2) and partial==[12,31,49]
        assert (cases,missing)==(96,48)
        contains,prefix=[ids(db,'WHERE label LIKE ? ORDER BY seq',(v,)) for v in ('%索引%','索引%')]
        assert contains==[12,27,31] and prefix==[12,31]
        by_position=ids(db,'ORDER BY seq LIMIT 2 OFFSET 2')
        by_key=ids(db,'WHERE seq>2 ORDER BY seq LIMIT 2')
        assert by_position==[31,49] and by_key==[12,27]
        return dict(runner=sha256(Path(__file__).read_bytes()).hexdigest(),sqlite=sqlite3.sqlite_version,
                    rows=ROWS,reference=reference,size_two=dict(time_only=scan(db,2,False),compound=scan(db,2,True)),
                    cases=cases,time_only_missing=missing,compound_missing=0,contains=contains,prefix=prefix,
                    by_position=by_position,by_key=by_key,
                    scope='自编四行表，按秒和唯一序号同时降序，静态数据，穷举插入顺序和页长一至四。未测并发变更、速度、查询计划或其他数据库。')


if __name__=='__main__':
    assert __debug__
    result=check()
    print(result)
    Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
