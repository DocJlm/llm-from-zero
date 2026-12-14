"""Match an overlapping queue item to a vector slot without opening the store in a vector engine."""
from collections import Counter
import pickletools
import sqlite3
from struct import unpack,unpack_from

from systems_attachment_evidence import Attachments,cache,media

IDS = list(range(2389,2395))
PREVIOUS = media.MAN/"systems-record-identity-20261214.json"
PIN = "039a067c3fce92a9bad42ac6ff919dd67cc8e9300de37b006ad90d021c0b41d8"


def maps(data):
    # This is deliberately tied to the three dictionaries in this one fixed stream.
    ops = [(o.name,n) for o,n,_ in pickletools.genops(data)]
    assert len(ops)==7047 and ops[-1][0]=='STOP'
    assert [ops[k][1] for k in [14,16,17,19,20,3028,5036]]==[
        'dimensionality',2048,'total_elements_added',1000,'id_to_label','label_to_id','id_to_seq_id']
    refs,labels,seq = {},{},{}
    memo = 0
    for i,(op,arg) in enumerate(ops):
        if op=='MEMOIZE':
            if 25<i<3025:
                assert ops[i-1][0]=='SHORT_BINUNICODE' and len(ops[i-1][1])==36
                refs[memo]=ops[i-1][1]
            memo+=1
    assert len(refs)==1000
    def num(i):
        assert ops[i][0] in ['BININT1','BININT2']
        return ops[i][1]
    def lookup(i):
        assert ops[i][0] in ['BINGET','LONG_BINGET']
        return refs[ops[i][1]]
    for i in range(25,3025,3):
        labels[ops[i][1]]=num(i+2)
    reverse = {num(i):lookup(i+1) for i in range(3033,5033,2)}
    seq = {lookup(i):num(i+1) for i in range(5041,7041,2)}
    assert len(labels)==len(reverse)==len(seq)==1000
    assert labels.keys()==seq.keys() and reverse=={v:k for k,v in labels.items()}
    assert set(reverse)==set(seq.values())==set(range(1,1001))
    assert sum(labels[x]==seq[x] for x in seq)==11
    return labels,seq


def database(raw):
    db = sqlite3.connect(':memory:')
    try:
        db.deserialize(raw)
        db.execute('PRAGMA query_only=ON')
        db.execute('PRAGMA trusted_schema=OFF')
        assert db.execute('SELECT dimension FROM collections').fetchall()==[(2048,)]
        def rows(table):
            return db.execute(table).fetchall()
        progress = {s:int.from_bytes(n,'big') for s,n in rows(
            'SELECT scope,seq_id FROM segments JOIN max_seq_id ON segments.id=max_seq_id.segment_id')}
        assert progress==dict(METADATA=1004,VECTOR=1000)
        main = rows('SELECT embedding_id,seq_id FROM embeddings')
        order = {k:int.from_bytes(s,'big') for k,s in main}
        assert len(main)==len(order)==1004 and set(order.values())==set(range(1,1005))
        tail = rows('SELECT id,seq_id,encoding,vector FROM embeddings_queue ORDER BY seq_id')
        assert all(enc=='FLOAT32' and len(v)==8192 and order[k]==n for k,n,enc,v in tail)
        assert [n for k,n,enc,v in tail]==[1000,1001,1002,1003,1004]
        return progress,order,{k:v for k,_,_,v in tail}
    finally:
        db.close()


def check(b):
    assert '向量数据库' in b.raw(2398).decode()
    info = unpack('<IQQQQQQiIQQQdQ',b.raw(2390))
    assert info[:7]==(1,0,1924,1000,8332,8324,132)
    count,stride,label_offset,vec_offset = info[3:7]
    assert label_offset-vec_offset==2048*4 and label_offset+8==stride
    assert len(b.raw(2392))==4*count
    base = b.raw(2389)
    assert len(base)==count*stride
    slots = {}
    degrees = []
    for offset in range(0,len(base),stride):
        degree, = unpack_from('<I',base,offset)
        assert degree<=32 and 4+degree*4<=vec_offset
        degrees.append(degree)
        assert all(x<count for x in unpack_from('<'+str(degree)+'I',base,offset+4))
        label, = unpack_from('<Q',base,offset+label_offset)
        slots[label]=offset
    assert sorted(slots)==list(range(1,1001))
    upper = b.raw(2393)
    cursor = 0
    sizes = Counter()
    for _ in range(count):
        size, = unpack_from('<I',upper,cursor)
        sizes[size]+=1
        cursor+=4+size
    assert cursor==len(upper)==8148 and sizes=={0:944,68:51,136:5}
    labels,seq = maps(b.raw(2391))
    progress,order,queue = database(b.raw(2394))
    assert all(order[k]==v for k,v in seq.items())
    assert set(seq)|set(queue)==set(order)
    shared, = seq.keys()&queue.keys()
    assert seq[shared]==1000 and labels[shared]==951
    start = slots[labels[shared]]+vec_offset
    assert start==950*stride+vec_offset==7915532
    assert base[start:start+8192]==queue[shared]
    wrong = 999*stride+vec_offset
    assert base[wrong:wrong+8192]!=queue[shared]
    return dict(sqlite=sqlite3.sqlite_version,progress=progress,rows=len(order),index=len(seq),
                intersection=[seq[shared]],queue=len(queue),same_label_and_seq=11,
                matched_slot_one_based=951,vector_offset=start,match_bytes=8192,
                candidate_max_degree=max(degrees),upper=dict(sorted(sizes.items())),
                reconstructed_objects=False,queried_vector_engine=False)


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
