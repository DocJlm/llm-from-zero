"""Compare the fixed Colab text, stream outputs and separately recorded UI observations."""
from pathlib import Path, PurePosixPath
from hashlib import sha256
import json
import re

ROOT=Path(__file__).resolve().parents[2]
MAN=ROOT/'research/manifests'


def read(p):
    return json.loads(p.read_bytes())


def check():
    page=read(MAN/'leedl-linked-figures-20261227.json')
    prior=read(MAN/'leedl-warmup-20261213.json')
    assert page['commit']==prior['commit']
    source=ROOT/'.references'/page['repository']/page['notebook']
    assert sha256(source.read_bytes()).hexdigest()==page['sha256']==prior['sources']['fixed_colab']
    cells=read(source)['cells']
    def text(i):return ''.join(cells[i]['source'])
    def stdout(i):
        entry,=cells[i]['outputs']
        assert entry['name']=='stdout'
        return ''.join(entry['text'])
    links=[(i,link) for i in range(len(cells)) for link in re.findall(r'https://i\.imgur\.com/\w+\.png',text(i))]
    assert [i for i,_ in links]==[5,9,10,12,14,21]
    for (i,url),row in zip(links,page['images'],strict=True):
        assert (i,url)==(row['n'],row['link'])
        name=PurePosixPath(url).stem
        assert row['tag']==name[:7] and row['url']=='https://imgur.com/'+name[:7]
        assert (row['landed']==row['url'])==(i==12)
        assert name[7:]=={5:'l',9:'m',10:'m',12:'',14:'m',21:'t'}[i]
        assert min(row['measure'])>1 and re.fullmatch('[0-9a-f]{64}',row['screenshot'])
    # The slide and two commands use an identifier one character longer than the comment.
    input_id=re.search(r'open\?id=([\w-]+)',text(5))[1]
    comment=re.search(r'file_id "([\w-]+)"',text(6))[1]
    assert '1'+comment==input_id
    for i in [6,20]:
        assert re.search(r"--id '([\w-]+)'",text(i))[1]==input_id
        assert 'id='+input_id in stdout(i)
    assert cells[13]['outputs'][0]['ename']=='MessageError'
    assert '[Errno 2]' in stdout(16)
    home=PurePosixPath(stdout(18).strip())
    assert home==PurePosixPath('/content/ML2022') and stdout(16).strip().endswith(str(home))
    file=stdout(7).strip()
    assert file=='pikachu.png'
    expected=PurePosixPath('/content/drive/MyDrive/ML2022')/file
    for i in [6,20]:
        target=PurePosixPath(re.search('^To: (.+)$',stdout(i),re.M)[1])
        assert target==home/file and expected.name==target.name and expected!=target
    print('6 links, 2 target paths checked, distinct locations with the same basename')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    check()
