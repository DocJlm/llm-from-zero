"""Identify the course's CSDN article and compare its displayed material to the instructor's archived post."""
from collections import Counter
from hashlib import sha1,sha256
from pathlib import Path
import json
import re
import struct
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
SNAP=ROOT/'.references'
EARLIER=SNAP/'p2s-writer-20261213'
BODY=SNAP/SELF.stem/'133146469.md'
LINK='https://blog.csdn.net/limafang/article/details/133146469'
OUT=ROOT/'research/manifests'/SELF.with_suffix('.json').name
FIXED='39f575e480da627be661ace4ec59830e348afd27fd28f84616b6c57635fcb4f9'


def digest(raw):
    return sha256(raw).hexdigest()


def blob(raw):
    return sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()


def blocks(text):
    lines=text.splitlines()
    opening=None
    result=[]
    for pos,line in enumerate(lines,1):
        if not line.strip().startswith(chr(96)*3):continue
        if opening is None:
            opening=pos
            language=line.strip()[3:]
            assert language in ('python','powershell','json')
        else:
            assert line.strip()==chr(96)*3 and pos>opening+1
            result.append((opening,pos,language,lines[opening:pos-1]))
            opening=None
    assert opening is None and len(result)==27
    return result


def inspect(record):
    course=SNAP/'datawhalechina/learn-python-the-smart-way-v2/docs/Schedule/schedule.md'
    base=json.loads(SELF.with_name('foundations-hydro-20261213.json').read_bytes())
    assert blob(course.read_bytes())==base['schedule_blob']=='5fdefdf2a669e4e254211430f04cdd663428de59'
    entry=course.read_text('utf8').splitlines()[29]
    assert LINK in entry and 'Talk 2' in entry and 'github.com/limafang' in entry
    previous=json.loads(OUT.with_name('p2s-talk2-20261213.json').read_bytes())
    row=previous['versions'][1]
    assert row['ref']=='91df1ac58b16ca19820e05927973da8bdb516a43'
    blog=(EARLIER/(row['sha']+'.md')).read_bytes()
    assert blob(blog)==row['sha'] and digest(blog)==row['sha256']
    newest=(EARLIER/'talk2.md').read_bytes()
    assert newest.split(b'\n',4)[4]==blog and digest(newest)==previous['versions'][0]['sha256']
    raw=BODY.read_bytes()
    assert digest(raw)==FIXED
    text=raw.decode()
    lines=text.splitlines()
    assert len(lines)==1025 and 'Talk2' in lines[943]
    # The reading ranges start at the first theoretical section and finish with the closing invitation.
    sections=[j for j,v in enumerate(lines,1) if re.match(r'^#{3,6} ',v)]
    assert len(sections)==25 and sections[0]==1 and sections[-1]==942
    assert all(phrase in lines[j-1] for j,phrase in ((1,'什么是调试'),(83,'调试方法'),(458,'调试进阶'),(940,'杂谈'),(1025,'贡献')))
    figures=[]
    pattern=r'!\[Image (\d+): (pP[A-Za-z0-9]+)\.png\]\((https://i-blog\.csdnimg\.cn/blog_migrate/[0-9a-f]{32}\.png)\)'
    illustration=[(i,m) for i,line in enumerate(lines,1) if (m:=re.search(pattern,line))]
    assert len(illustration)==len(previous['linked_png'])==16
    assert len(re.findall(r'!\[Image ',text))==26 and text.count('runCode/icon-arrowwhite.png')==10
    for (n,m),prior in zip(illustration,previous['linked_png'],strict=True):
        image,stem,url=m.groups()
        assert prior['url'].endswith('/'+stem+'.png')
        path=EARLIER/('figure-%03d.png'%prior['line'])
        data=path.read_bytes()
        assert len(data)==prior['bytes'] and digest(data)==prior['sha256']
        assert data.startswith(b'\x89PNG\r\n\x1a\n')
        w,h=struct.unpack('>II',data[16:24])
        assert (w,h)==(prior['width'],prior['height'])
        new=BODY.with_name(stem+'.png')
        # On the first pass require both actual downloads. Only after this pass may a repeat use the saved copy.
        if record or new.exists():assert new.read_bytes()==data
        figures.append(dict(line=n,name=stem,image=int(image),url=url,bytes=len(data),sha256=digest(data),
                            width=w,height=h,originalLine=prior['line']-4,retained=path.name))
    assert len({f['sha256'] for f in figures})==16
    matches=[]
    for num,(here,there) in enumerate(zip(blocks(text),blocks(blog.decode()),strict=True),1):
        i,j,lang,x=here
        a,b,tag,y=there
        assert lang==tag and x==[line.rstrip() for line in y]
        changed=[k+1 for k,(l,r) in enumerate(zip(x,y,strict=True)) if l!=r]
        matches.append(dict(number=num,label=lang,lines=[i,j],blogLines=[a,b],
                            displayed=digest('\n'.join(x).encode()),trimmedLines=changed))
    changed=[k['number'] for k in matches if k['trimmedLines']]
    assert changed==[11,24,25]
    assert Counter(x['label'] for x in matches)=={'python':13,'powershell':12,'json':2}
    return dict(date='2026-12-31',driver=digest(SELF.read_bytes()),course=base['schedule_ref'],scheduleLine=30,
                url=LINK,title='快速掌握如何用Python debug',source='CSDN, limafang',publishedAsShown='2023-09-21 20:05:20',
                noticeAsShown='CC 4.0 BY-SA',method='Tavily public URL text and Markdown, body only. LF and rstrip per line.',
                snapshot=dict(bytes=len(raw),sha256=FIXED,lines=len(lines),headings=sections),
                earlier=dict(commit=row['ref'],blob=row['sha'],sha256=row['sha256']),
                figures=figures,blocks=matches,matchedWithoutTrimming=27-len(changed),
                execution='none',readScope='教学正文、示例、终端片段和 16 幅教学配图。未读关联推荐和评论，未观看课程视频。')


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    recording=sys.argv[1:]==['--record']
    data=inspect(recording)
    if recording:
        with OUT.open('x',encoding='utf8',newline='\n') as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
            f.write('\n')
    assert data==json.loads(OUT.read_bytes())
    print(data['snapshot']['lines'],len(data['figures']),len(data['blocks']),data['matchedWithoutTrimming'])
