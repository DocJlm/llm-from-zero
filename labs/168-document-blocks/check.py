"""Check the fixed controls, image identities and nonempty annotated regions."""
import json
from hashlib import sha256
from pathlib import Path
from PIL import Image
from run import CASES, evaluate

HERE=Path(__file__).resolve().parent
expected={'reference':set(),'missing_confidence':set(),'swapped_roles':{'role'},
          'wrong_page':{'location'},'column_order':{'order'},'lost_colspan':{'table'},
          'wrong_time':{'text'},'missing_title':{'coverage','order'}}
reports=[evaluate(k) for k in CASES]
for r in reports:
    assert {k for k,v in r['errors'].items() if v}==expected[r['case']], r
    assert r['missing_confidence']==(10 if r['case']=='missing_confidence' else 0)
assert reports[2]['errors']['role']==['0:header','0:title']
assert reports[3]['errors']['location']==['1:title']
assert reports[4]['errors']['order']==['0:day','0:time']
assert reports[5]['errors']['table']==['0:table']
assert reports[6]['errors']['text']==['1:time']
assert reports[7]['errors']['coverage']==['1:title']
pages=json.loads((HERE/'pages/annotations.json').read_bytes())
assert [p['index'] for p in pages]==[0,1]
for page in pages:
    with Image.open(HERE/'pages'/page['image']) as im:
        assert list(im.size)==page['dimensions']==[480,320]
        assert sha256(im.tobytes()).hexdigest()==page['pixels_sha256']
        for block in page['blocks']:
            x,y,right,bottom=block['box']
            assert 0<=x<right<=480 and 0<=y<bottom<=320
            assert im.crop((x+3,y+3,right-3,bottom-3)).convert('L').getextrema()==(0,255)
assert reports==json.loads((HERE/'reference.json').read_bytes())
print('2 page images, 10 nonempty regions and 8 control cases checked.')
