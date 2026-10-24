"""Independent semantic/pixel oracle. Never imports generator, renderer or codec."""
import json,re,hashlib
from glyphs import ROWS

def visible(world,operation):
    out=[list(pair) for pair in world];kind=operation['kind'];i=operation['index']
    if not (type(i) is int and 0<=i<6):raise ValueError('index')
    if kind in ['word-edit','digit-edit']:
        field=0 if kind=='word-edit' else 1;j=operation['position'];new=operation['replacement'];old=out[i][field]
        assert len(new)==1 and 0<=j<len(old) and new!=old[j]
        assert new in ('ABCDEFGHIJKLMNOPQRSTUVWXYZ' if field==0 else '0123456789')
        out[i][field]=''.join(new if k==j else c for k,c in enumerate(old))
    elif kind=='repeat':
        k=operation['source'];assert type(k) is int and 0<=k<6 and k!=i;out[i]=list(world[k])
    elif kind=='blank':out[i]=[None,None]
    elif kind=='occluded':out[i]=['?',None]
    else:assert kind=='normal'
    return out

def expected_text(cells,mode):
    if mode=='READ':
        parts=[]
        for a,b in cells:parts.append('_' if a is None else '?' if a=='?' else '{} {}'.format(a,b))
        return '|'.join(parts)
    assert mode=='CELLS'
    # Manual tuple serialization, independent of generator's json.dumps call.
    chunks=[]
    for i,(a,b) in enumerate(cells):
        left='null' if a is None else '"'+a+'"';right='null' if b is None else '"'+b+'"'
        chunks.append('[%d,%d,%s,%s]'%(i//3,i%3,left,right))
    return '['+','.join(chunks)+']'

def expected_pixels(cells,style,control=None):
    buf=bytearray([255])*(160*48)
    for y in range(48):
        for x in range(160):
            if (8<=y<=40 and x in (8,56,104,152)) or (8<=x<=152 and y in (8,24,40)):buf[y*160+x]=128
    gap={'A':1,'B':2}[style]
    offsets=[j*(5+gap) for j in range(4)]+[4*5+3*gap+3,4*5+3*gap+3+5+gap]
    for i,(a,b) in enumerate(cells):
        row,col=divmod(i,3)
        if a=='?':
            for dy in range(3,12):
                base=(8+16*row+dy)*160+8+48*col
                buf[base+2:base+45]=bytes([192])*43
        elif a is not None:
            for j,ch in enumerate(a+b):
                for k,bit in enumerate(''.join(ROWS[ch])):
                    if bit=='1':
                        y=12+16*row+k//5;x=11+48*col+offsets[j]+k%5;buf[y*160+x]=0
    if control is not None:
        for y in [2,3]:
            for x in [4+9*control,5+9*control]:buf[y*160+x]=224
    return bytes(buf)

def canonical_hash(obj):return hashlib.sha256(json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()).hexdigest()
