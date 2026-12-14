"""Check the limited page/figure scope and separate the displayed result from the missing givens."""
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
import tempfile
import fitz

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1]/'.references'
EXTRA = CACHE/'fig19-3-20261214'
PAPER = EXTRA/'paddle-v1.pdf'
EXAM = EXTRA/'sina.html'
SOURCE = CACHE/'datawhalechina/base-llm/docs/chapter19'
FIG = SOURCE/'images/19_1_3.png'
VIEWS = {
    'figure35':(127,),
    'notes35':(762,1182,1284,1086,1320),
    'read35':(762,3972,1188,1188,1596),
    'box35':(1524,3090,3870,912,318),
    'boxmiddle':(1524,5930,3870,870,318)
}


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def render(folder, name, args):
    dpi, *rect = args
    cmd = ['pdftoppm','-f','35','-l','35','-r',str(dpi),'-png','-singlefile']
    for key,value in zip(['-x','-y','-W','-H'] if rect else [],rect,strict=True):
        cmd.extend([key,str(value)])
    subprocess.run(cmd+[PAPER,folder/name],check=True)
    return sha(folder/(name+'.png'))


def check(case):
    a,b,c = case
    k2 = Fraction(3*a,c-3*b)
    values = {k:[a+k*k*(b+c),4*(a+k*k*b)] for k in (2,3,4,5)}
    ok, = [k for k,(left,right) in values.items() if left == right]
    assert ok**2 == k2
    return dict(resistances=case, square=str(k2), candidates=values, positive_ratio=ok)


def run():
    assert sha(FIG) == '8a6736f0b15d82200d4b413752bcb92192b02a79575cfa4b1cf19fd0aabcd356'
    chapter = SOURCE/'01_multimodal_definition.md'
    assert 'images/19_1_3.png' in chapter.read_text(encoding='utf-8')
    assert sha(PAPER) == '4cbd438312b47c8a0561ae8c86c02679addf891450a28b71f208348d6979178b'
    assert sha(EXAM) == '12919ed8100f57ce178641550deeaa8f11c89e4de2a4e63a33ed568e10974b33'
    with fitz.open(PAPER) as pdf:
        assert len(pdf) == 71
        page = pdf[34]
        assert re.search(r'Figure\s+A7\b',page.get_text())
        img, = page.get_images()
        assert img[0] == 1059 and img[2:4] == (4967,7022)
        image_sha = sha256(pdf.xref_stream_raw(1059)).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        views = {name:render(Path(tmp),name,args) for name,args in VIEWS.items()}
    page = EXAM.read_text(encoding='utf8')
    part, = re.findall(r'16。一含有理想变压器.+?</p>',page)
    values, = re.findall(r'分别为(\d+)Ω\s*，(\d+)Ω\s*，(\d+)Ω',part)
    assert '恒定' in part and '示数为I' in part and '示数为4I' in part
    actual = check(list(map(int,values)))
    alternative = check([4,1,6])
    assert actual['positive_ratio'] == 3 and alternative['positive_ratio'] == 2
    assert actual['candidates'][3] == [48,48] and alternative['candidates'][2] == [32,32]
    return dict(script=sha(Path(__file__)),base_commit='b46efecd456cde9b3b0a572d289996dd106a1425',
                chapter=sha(chapter),figure=sha(FIG),
                paper=dict(url='https://arxiv.org/pdf/2510.14528v1',sha256=sha(PAPER),page=35,
                           xref=1059,encoded_image=image_sha,rendered=views,full_read=False),
                exam_commentary=dict(url='https://edu.sina.cn/gaokao/gkrx/2016-06-09/detail-ifxszmaa1775855.d.html?vt=4',
                                     sha256=sha(EXAM),question=16,full_read=False),
                with_external_conditions=actual,constructed_counterexample=alternative,
                new_full_readings=0,ocr_run=False)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    evidence=run()
    Path(__file__).with_suffix('.json').write_bytes((json.dumps(evidence,indent=2)+'\n').encode())
    print(evidence['with_external_conditions'],flush=True)
