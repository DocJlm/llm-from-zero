"""Connect the enumerated batches and original two listings with the new exercise."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import digest,read,write,ROOT

src=import_module('part11-start-20261229')
SELF=Path(__file__).resolve()


def evidence():
    file=src.SELF.with_suffix('.json')
    data=read(file)
    assert data['pin']==src.PIN and data['driver']==digest(src.SELF)
    assert data['lesson']==src.sha(src.original(src.LESSON))
    assert data['released'] and data['lab']['steps']==6 and data['lab']['replayed']==3
    assert data['lab']['identicalExceptPython'] and len(data['lab']['generated'])==7
    page=ROOT/src.LESSON
    assert src.snippets(page.read_bytes())==data['listings']
    markdown=page.read_text('utf8')
    assert markdown.count('<ScoreBatch />')==markdown.count('{#four-draws}')==1
    for text in ('31.64%', '24.53%', '108/256', '81/256', '27/256'):
        assert text in markdown
    blobs=src.original(src.ZIP)
    assert src.sha(blobs)==data['lab']['archive']
    assert data['batches']==src.batches()
    return dict(driver=digest(SELF),evidence=digest(file),pages={src.LESSON:digest(page)},
                archive=dict(path=src.ZIP,bytes=len(blobs),sha256=src.sha(blobs)),cases=data['batches'])


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    out=SELF.with_suffix('.json')
    result=evidence()
    if out.exists():
        assert read(out)==result
    else:
        write(out,result)
    print(len(result['cases']),result['archive'])
